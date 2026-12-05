// Quality gates, evidence-based completion check, pre-mortem record, manual-test documents.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { spawnSync } from "node:child_process";
import { appendEvidence, loadPremortem, readEvidence, now, taskFile, writeJson, updateTask } from "./state.mjs";
import { refresh, snapshot, changedPaths, isUnverifiable, UI_FILE, DOC_FILE } from "./changes.mjs";
import { startRun, verifyRun, verifyUiEvidence, findRealAgentBrowser } from "./uigate.mjs";

export const findAgentBrowserStatus = () => findRealAgentBrowser(null) || "NOT FOUND (the ui gate will stay unresolved and generate a Manual Test Document)";

const CONFIG_REL = path.join(".claude", "synora.config.json");
export const GATE_KINDS = ["test", "lint", "typecheck", "build", "ui"];
export const LEGACY_BROWSER = /\b(playwright|puppeteer|cypress|selenium(-webdriver)?|webdriverio|chromedriver)\b/i;

export function loadConfig(root) {
  let cfg = {};
  try {
    cfg = JSON.parse(fs.readFileSync(path.join(root, CONFIG_REL), "utf8"));
  } catch {}
  return {
    gates: {},
    uiScreenshot: "screenshots/ui-check.png",
    qualityDir: ".synora/quality",
    manualTestDir: ".synora/manual-tests",
    changeIgnore: ["screenshots"],
    requiredGithubAccount: null,
    legacyBrowserFrameworks: false,
    ...cfg,
  };
}
export const ignoreList = (cfg) => (Array.isArray(cfg.changeIgnore) ? cfg.changeIgnore.map((s) => String(s).replace(/\\/g, "/").replace(/\/$/, "")) : ["screenshots"]);

// Auto-detect only the unambiguous cases; anything else must be set in synora.config.json.
export function detectGates(root) {
  const found = {};
  try {
    const pkg = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
    const s = pkg.scripts || {};
    const run = fs.existsSync(path.join(root, "pnpm-lock.yaml")) ? "pnpm run" : fs.existsSync(path.join(root, "yarn.lock")) ? "yarn" : "npm run";
    if (s.test && !/no test specified/.test(s.test)) found.test = `${run} test`;
    if (s.lint) found.lint = `${run} lint`;
    if (s.typecheck || s.tsc) found.typecheck = `${run} ${s.typecheck ? "typecheck" : "tsc"}`;
    if (s.build) found.build = `${run} build`;
  } catch {}
  if (!found.test && fs.existsSync(path.join(root, "tests"))) found.test = "python -m unittest discover -s tests";
  return found;
}

export function configuredGates(root) {
  const cfg = loadConfig(root);
  const merged = { ...detectGates(root), ...cfg.gates };
  return Object.fromEntries(Object.entries(merged).filter(([k, v]) => GATE_KINDS.includes(k) && v));
}

// Re-detect what the task changed (any tool) and persist it. Call before every decision that depends on changes.
export function settleChanges(root, task) {
  const cfg = loadConfig(root);
  const ch = refresh(root, task, { ignore: ignoreList(cfg) });
  return updateTask(root, task.id, (t) => {
    t.changes = ch;
    t.lastMutationTs = task.lastMutationTs;
    t.files = [...new Set([...(t.files || []), ...(task.files || [])])].slice(-300);
  });
}

export function docsOnly(task) {
  const p = changedPaths(task);
  return p.length > 0 && p.every((f) => DOC_FILE.test(f));
}

// Which gate kinds must have fresh passing evidence before the task can complete. Decided from what
// ACTUALLY changed, not from the request category: a UI file change always owes the ui gate.
export function requiredGates(root, task) {
  const paths = changedPaths(task);
  const unknown = isUnverifiable(task) && !!task.cls.mutating;
  if (!paths.length && !unknown) return [];
  if (docsOnly(task) && !unknown) return [];
  const have = configuredGates(root);
  const kinds = new Set(["test"]);
  for (const k of ["lint", "typecheck", "build"]) if (have[k]) kinds.add(k);
  if (task.cls.uiChange || paths.some((p) => UI_FILE.test(p))) kinds.add("ui");
  const waived = new Set((task.waived || []).map((w) => w.kind));
  return [...kinds].filter((k) => !waived.has(k));
}

const tail = (text, lines) => text.split(/\r?\n/).slice(-lines).join("\n").slice(-3000);

// Run one gate command and record evidence. The tree is re-detected before and after so evidence is
// bound to the exact change-set it validated. Returns the evidence entry.
export function runGate(root, task, kind, cmd, { screenshot, require: extra = [] } = {}) {
  if (!GATE_KINDS.includes(kind)) throw new Error(`unknown gate '${kind}' (use ${GATE_KINDS.join("|")})`);
  const cfg = loadConfig(root);
  const ignore = ignoreList(cfg);
  const pre = snapshot(root, { ignore });
  const started = Date.now();
  const runId = crypto.randomBytes(8).toString("hex");
  const entry = { kind, cmd, source: "gate-runner", runId };
  let env = process.env;
  let run = null;

  if (kind === "ui") {
    run = startRun(root, task);
    entry.runId = run.runId;
    if (!run.real) {
      // Agent Browser cannot run: stay UNRESOLVED and hand the work to a human. Never fall back to another framework.
      const doc = writeUiManualTest(root, task, "agent-browser is not installed or not on PATH");
      Object.assign(entry, { exit: 127, ms: 0, status: "unavailable", tail: "agent-browser unavailable", problems: [`agent-browser unavailable: install it (npm i -g agent-browser && agent-browser install) or have a human run ${doc}`], manualTest: doc });
      return finish(root, task, entry, pre, ignore);
    }
    env = { ...process.env, ...run.env };
  }

  const r = spawnSync(cmd, { shell: true, cwd: root, env, encoding: "utf8", timeout: 900_000, maxBuffer: 32 * 1024 * 1024 });
  const out = `${r.stdout || ""}${r.stderr || ""}`;
  let exit = r.status === null ? 124 : r.status;
  Object.assign(entry, { exit, ms: Date.now() - started, tail: tail(out, exit === 0 ? 12 : 60) });

  if (kind === "ui") {
    const v = verifyRun(root, task, run, cfg, { gateExit: exit, expectShot: screenshot, extraRequired: extra });
    entry.ui = v.summary;
    entry.requireScreenshot = v.summary.screenshots.length > 0 || cfg.ui?.requireScreenshot !== false;
    if (v.problems.length) {
      entry.exit = exit = exit || 1;
      entry.problems = v.problems;
      entry.status = "failed";
    } else entry.status = "passed";
  }
  return finish(root, task, entry, pre, ignore);
}

function finish(root, task, entry, pre, ignore) {
  // New untracked files produced by the gate itself must not make earlier gates look stale.
  const post = snapshot(root, { ignore });
  const created = Object.keys(post.entries).filter((p) => !pre.entries[p] && ["A", "F"].includes(post.entries[p].s));
  const t = updateTask(root, task.id, (x) => {
    x.gateOutputs = [...new Set([...(x.gateOutputs || []), ...created])].slice(-500);
    task.gateOutputs = x.gateOutputs;
  });
  const settled = settleChanges(root, { ...t, lastMutationTs: t.lastMutationTs });
  entry.fingerprint = settled.changes.fingerprint;
  entry.changeMode = settled.changes.mode;
  writeJson(taskFile(root, task.id, path.join("runs", `${entry.runId}.json`)), { kind: entry.kind, cmd: entry.cmd, exit: entry.exit, fingerprint: entry.fingerprint, at: now() });
  appendEvidence(root, task.id, entry);
  return entry;
}

export function lastEvidence(root, taskId, kind) {
  return readEvidence(root, taskId).filter((e) => e.kind === kind).pop();
}

export function openBlockers(pm) {
  return pm.findings.filter((f) => ["critical", "high"].includes(f.severity) && f.status === "open");
}

function runRecordOk(root, task, e) {
  if (e.source !== "gate-runner" || !e.runId) return "not produced by the gate runner";
  try {
    const rec = JSON.parse(fs.readFileSync(taskFile(root, task.id, path.join("runs", `${e.runId}.json`)), "utf8"));
    if (rec.kind !== e.kind || rec.exit !== e.exit || rec.fingerprint !== e.fingerprint) return "does not match its run record";
  } catch {
    return "has no run record";
  }
  return null;
}

// Everything that must hold before phase=completed. Returns human-readable problems. Assumes settleChanges ran.
export function verifyCompletion(root, task) {
  const problems = [];
  if (task.phase !== "validating") problems.push(`phase is '${task.phase}', must be 'validating' (run gates first)`);
  const since = task.lastMutationTs ? Date.parse(task.lastMutationTs) : 0;
  const fp = task.changes && task.changes.fingerprint;
  for (const kind of requiredGates(root, task)) {
    const e = lastEvidence(root, task.id, kind);
    if (!e) {
      problems.push(`gate '${kind}': no evidence (run: task.mjs gate ${kind} -- <cmd>)`);
      continue;
    }
    if (e.status === "unavailable") {
      problems.push(`gate '${kind}': UNRESOLVED — agent-browser unavailable; a human must run ${e.manualTest || "the manual test"} (or the user waives the gate)`);
      continue;
    }
    const bad = runRecordOk(root, task, e);
    if (bad) problems.push(`gate '${kind}': evidence ${bad}`);
    else if (e.exit !== 0) problems.push(`gate '${kind}': last run FAILED (exit ${e.exit})`);
    else if ((fp && e.fingerprint !== fp) || Date.parse(e.ts) < since) problems.push(`gate '${kind}': evidence is stale (files changed after it ran)`);
    else if (kind === "ui") for (const p of verifyUiEvidence(root, task, e)) problems.push(`gate 'ui': ${p}`);
  }
  for (const w of task.waived || []) if (w.kind === "ui" && !manualTestsFor(root, task.id).length) problems.push("gate 'ui' waived but no Manual Test Document exists for this task (task.mjs manual-test)");
  const pm = loadPremortem(root, task.id);
  if (!pm.finalized) problems.push("pre-mortem not finalized (add findings, then: task.mjs premortem finalize)");
  for (const f of openBlockers(pm)) problems.push(`pre-mortem ${f.severity.toUpperCase()} open: #${f.id} ${f.title}`);
  return problems;
}

function manualDocs(root) {
  const dir = path.join(root, loadConfig(root).manualTestDir);
  try {
    return fs.readdirSync(dir).filter((f) => f.endsWith(".md")).map((f) => [f, fs.readFileSync(path.join(dir, f), "utf8")]);
  } catch {
    return [];
  }
}
export const manualTestsFor = (root, taskId) => manualDocs(root).filter(([, t]) => new RegExp(`^Task:\\s*${taskId}\\b`, "im").test(t)).map(([f]) => f);
export const pendingManualTests = (root) => manualDocs(root).filter(([, t]) => /^Status:\s*PENDING/im.test(t)).map(([f]) => f);

export function report(root, task) {
  const ev = readEvidence(root, task.id);
  const pm = loadPremortem(root, task.id);
  const c = task.changes;
  const lines = [`task ${task.id} phase=${task.phase} class=${task.cls.category}/${task.cls.complexity}/risk:${task.cls.risk}${task.cls.ui ? "/ui" : ""}${task.cls.uiChange ? "(change)" : ""}`];
  lines.push(`changes: ${changedPaths(task).length} file(s), detection=${c ? c.mode : "not run"}${c && c.reason ? ` (${c.reason})` : ""}${docsOnly(task) ? " (docs only: gates not required)" : ""}`);
  if (c && ["unverifiable", "no-baseline"].includes(c.mode)) lines.push("WARNING: changes cannot be verified in this project; gates are required for mutating tasks");
  const since = task.lastMutationTs ? Date.parse(task.lastMutationTs) : 0;
  const required = requiredGates(root, task);
  for (const kind of new Set([...required, ...ev.map((e) => e.kind)])) {
    const e = lastEvidence(root, task.id, kind);
    const stale = e && ((c && e.fingerprint !== c.fingerprint) || Date.parse(e.ts) < since);
    const state = !e ? "NO EVIDENCE" : e.status === "unavailable" ? "UNRESOLVED(agent-browser unavailable)" : e.exit !== 0 ? `FAIL(exit ${e.exit})` : stale ? "STALE" : "PASS";
    lines.push(`gate ${kind}${required.includes(kind) ? "*" : ""}: ${state}${e ? `  \`${e.cmd}\`` : ""}${e?.ui ? `  agent-browser x${e.ui.invocations}` : ""}${e?.ui?.screenshots?.[0] ? `  shot=${e.ui.screenshots[0].artifact}` : ""}`);
  }
  for (const w of task.waived || []) lines.push(`gate ${w.kind}: WAIVED (${w.reason})`);
  for (const o of task.overrides || []) lines.push(`override: ${o.kind} (${o.reason}) at ${o.ts}`);
  const by = (s) => pm.findings.filter((f) => f.severity === s);
  lines.push(`pre-mortem: ${pm.finalized ? "finalized" : "NOT finalized"}; critical=${by("critical").length} high=${by("high").length} medium=${by("medium").length} info=${by("info").length}; open blockers=${openBlockers(pm).length}`);
  const manual = pendingManualTests(root);
  lines.push(`manual tests pending: ${manual.length}${manual.length ? " -> " + manual.map((m) => path.join(loadConfig(root).manualTestDir, m)).join(", ") : ""} (a documented test is NOT a completed test)`);
  return lines.join("\n");
}

const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) || "manual-test";

export function writeManualTest(root, task, o) {
  const dir = path.join(root, loadConfig(root).manualTestDir);
  fs.mkdirSync(dir, { recursive: true });
  const p = path.join(dir, `${slug(o.title)}.md`);
  const list = (a) => (a.length ? a.map((x, i) => `${i + 1}. ${x}`).join("\n") : "1. (none given — fill in)");
  fs.writeFileSync(
    p,
    `# Manual Test: ${o.title}
Status: PENDING
Required for merge: ${o.optional ? "no" : "yes"}
Task: ${task ? task.id : "n/a"}
Created: ${now()}

## Environment / device
${o.env || "(specify device, OS, browser/app version)"}

## Prerequisites
${list(o.prereq)}

## Steps
${list(o.steps)}

## Expected results
${list(o.expect)}

## Evidence required
${o.evidence || "Screenshots or recording attached to the PR; note build/commit tested."}

## Approval
Result: (PASS / FAIL)
Tested by:
Date:
Approved by:
<!-- Set the Status line to APPROVED only after a human ran this test. Agents must not edit Status.
     Merge additionally requires an approving PR review by a configured approver on the head commit. -->
`,
  );
  return path.relative(root, p).replace(/\\/g, "/");
}

// Generated when the ui gate cannot run: exact steps derived from the task and the UI files that changed.
export function writeUiManualTest(root, task, reason) {
  const files = changedPaths(task).filter((f) => UI_FILE.test(f));
  return writeManualTest(root, task, {
    title: `UI verification ${task.id}`,
    env: "Browser + OS used for the check (name and version), viewport sizes tested",
    prereq: [`Check out the PR head commit (record the sha under Evidence)`, "Install dependencies and start the app locally", `Automated check was impossible: ${reason}`],
    steps: [
      `Open the affected page(s)${files.length ? ` (changed UI files: ${files.slice(0, 8).join(", ")})` : ""}`,
      "Exercise every interaction the change touches (click, type, submit, navigate); note anything unexpected",
      "Repeat at a phone-sized viewport (about 375x812) and a desktop viewport",
      "Open the browser console: there must be no errors",
    ],
    expect: [`The request is satisfied: ${String(task.prompt).replace(/\s+/g, " ").slice(0, 160)}`, "No visual regression or broken interaction on the touched screens", "Console is clean"],
    evidence: "Screenshot per tested viewport attached to the PR + the commit sha tested. A pass is only valid once a human sets Status: APPROVED and an approver reviews the head commit.",
  });
}

export function writePremortemRecord(root, task, pm) {
  const dir = path.join(root, loadConfig(root).qualityDir);
  fs.mkdirSync(dir, { recursive: true });
  const base = path.join(dir, `premortem-${task.id}`);
  writeJson(`${base}.json`, { schema: 1, taskId: task.id, prompt: task.prompt.replace(/\s+/g, " ").slice(0, 160), createdAt: now(), findings: pm.findings.map((f) => ({ id: f.id, severity: f.severity, status: f.status, title: f.title, note: f.note || "", ...(f.by ? { by: f.by } : {}) })) });
  const rows = pm.findings.map((f) => `| ${f.id} | ${f.severity} | ${f.status} | ${f.title.replace(/\|/g, "/")} | ${(f.note || "").replace(/\|/g, "/")} |`);
  fs.writeFileSync(
    `${base}.md`,
    `# Pre-mortem ${task.id}
Task: ${task.prompt.replace(/\s+/g, " ").slice(0, 160)}
Date: ${now()}
Open Critical/High: ${openBlockers(pm).length}
<!-- human-readable copy; merge-guard reads ${path.basename(base)}.json -->

| id | severity | status | finding | note |
|---|---|---|---|---|
${rows.join("\n")}
`,
  );
  return `${path.relative(root, base).replace(/\\/g, "/")}.json`;
}

// Left behind when the Stop loop-breaker gives up: a committed marker so the merge guard cannot miss it.
export function writeIncompleteRecord(root, task, problems, status = "INCOMPLETE") {
  const dir = path.join(root, loadConfig(root).qualityDir);
  fs.mkdirSync(dir, { recursive: true });
  const p = path.join(dir, `incomplete-${task.id}.md`);
  fs.writeFileSync(p, `# Incomplete task ${task.id}\nStatus: ${status}\nTask: ${task.prompt.replace(/\s+/g, " ").slice(0, 160)}\nDate: ${now()}\n\n${problems.map((x) => `- ${x}`).join("\n")}\n`);
  return p;
}
