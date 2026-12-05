// Quality gates, evidence-based completion check, pre-mortem record, manual-test documents.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { appendEvidence, loadPremortem, readEvidence, now } from "./state.mjs";

const CONFIG_REL = path.join(".claude", "synora.config.json");
const GATE_KINDS = ["test", "lint", "typecheck", "build", "ui"];
export const LEGACY_BROWSER = /\b(playwright|puppeteer|cypress|selenium(-webdriver)?|webdriverio|chromedriver)\b/i;
const DOC_ONLY = /\.(md|mdx|txt|rst)$/i;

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
    requiredGithubAccount: null,
    legacyBrowserFrameworks: false,
    ...cfg,
  };
}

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

export function docsOnly(task) {
  return (task.files || []).length > 0 && task.files.every((f) => DOC_ONLY.test(f));
}

// Which gate kinds must have fresh passing evidence before the task can complete.
export function requiredGates(root, task) {
  if (!task.cls.mutating || docsOnly(task)) return [];
  const have = configuredGates(root);
  const kinds = new Set(["test"]);
  for (const k of ["lint", "typecheck", "build"]) if (have[k]) kinds.add(k);
  if (task.cls.ui) kinds.add("ui");
  const waived = new Set((task.waived || []).map((w) => w.kind));
  return [...kinds].filter((k) => !waived.has(k));
}

function referencedText(cmd, root) {
  let text = cmd;
  for (const tok of cmd.split(/\s+/)) {
    const p = path.resolve(root, tok.replace(/^["']|["']$/g, ""));
    try {
      if (fs.statSync(p).isFile() && fs.statSync(p).size < 400_000) text += "\n" + fs.readFileSync(p, "utf8");
    } catch {}
  }
  return text;
}

function tail(text, lines) {
  const all = text.split(/\r?\n/);
  return all.slice(-lines).join("\n").slice(-3000);
}

// Run one gate command and record evidence. Returns the evidence entry.
export function runGate(root, kind, cmd, { screenshot } = {}) {
  if (!GATE_KINDS.includes(kind)) throw new Error(`unknown gate '${kind}' (use ${GATE_KINDS.join("|")})`);
  const cfg = loadConfig(root);
  const started = Date.now();
  const r = spawnSync(cmd, { shell: true, cwd: root, encoding: "utf8", timeout: 900_000, maxBuffer: 32 * 1024 * 1024 });
  const out = `${r.stdout || ""}${r.stderr || ""}`;
  let exit = r.status === null ? 124 : r.status;
  const entry = { kind, cmd, exit, ms: Date.now() - started, tail: tail(out, exit === 0 ? 12 : 60) };

  if (kind === "ui") {
    // Agent Browser is the only sanctioned UI test tool; a passing exit alone is not UI evidence.
    const src = referencedText(cmd, root);
    const problems = [];
    if (!/agent-browser/i.test(src)) problems.push("ui gate must drive Vercel agent-browser (command/script does not reference it)");
    if (LEGACY_BROWSER.test(src) && !cfg.legacyBrowserFrameworks) problems.push("legacy browser framework referenced; migrate to agent-browser");
    const shot = path.resolve(root, screenshot || cfg.uiScreenshot);
    try {
      const st = fs.statSync(shot);
      if (!st.size || st.mtimeMs < started - 1000) problems.push(`screenshot not (re)written by this run: ${shot}`);
      else entry.screenshot = path.relative(root, shot);
    } catch {
      problems.push(`screenshot missing: ${shot}`);
    }
    if (problems.length) {
      entry.exit = exit = exit || 1;
      entry.problems = problems;
    }
  }
  appendEvidence(root, entry);
  return entry;
}

export function lastEvidence(root, kind) {
  return readEvidence(root).filter((e) => e.kind === kind).pop();
}

export function openBlockers(pm) {
  return pm.findings.filter((f) => ["critical", "high"].includes(f.severity) && f.status === "open");
}

// Everything that must hold before phase=completed. Returns a list of human-readable problems.
export function verifyCompletion(root, task) {
  const problems = [];
  if (task.phase !== "validating") problems.push(`phase is '${task.phase}', must be 'validating' (run gates first)`);
  const since = task.lastMutationTs ? Date.parse(task.lastMutationTs) : 0;
  for (const kind of requiredGates(root, task)) {
    const e = lastEvidence(root, kind);
    if (!e) problems.push(`gate '${kind}': no evidence (run: task.mjs gate ${kind} -- <cmd>)`);
    else if (e.exit !== 0) problems.push(`gate '${kind}': last run FAILED (exit ${e.exit})`);
    else if (Date.parse(e.ts) < since) problems.push(`gate '${kind}': evidence is stale (files changed after it ran)`);
  }
  const pm = loadPremortem(root);
  if (!pm.finalized) problems.push("pre-mortem not finalized (add findings, then: task.mjs premortem finalize)");
  for (const f of openBlockers(pm)) problems.push(`pre-mortem ${f.severity.toUpperCase()} open: #${f.id} ${f.title}`);
  return problems;
}

export function pendingManualTests(root) {
  const dir = path.join(root, loadConfig(root).manualTestDir);
  try {
    return fs.readdirSync(dir).filter((f) => f.endsWith(".md") && /^Status:\s*PENDING/im.test(fs.readFileSync(path.join(dir, f), "utf8")));
  } catch {
    return [];
  }
}

export function report(root, task) {
  const ev = readEvidence(root);
  const pm = loadPremortem(root);
  const lines = [`task ${task.id} phase=${task.phase} class=${task.cls.category}/${task.cls.complexity}/risk:${task.cls.risk}${task.cls.ui ? "/ui" : ""}`];
  lines.push(`files changed: ${(task.files || []).length}${docsOnly(task) ? " (docs only: gates not required)" : ""}`);
  const since = task.lastMutationTs ? Date.parse(task.lastMutationTs) : 0;
  const required = requiredGates(root, task);
  for (const kind of new Set([...required, ...ev.map((e) => e.kind)])) {
    const e = lastEvidence(root, kind);
    const state = !e ? "NO EVIDENCE" : e.exit !== 0 ? `FAIL(exit ${e.exit})` : Date.parse(e.ts) < since ? "STALE" : "PASS";
    lines.push(`gate ${kind}${required.includes(kind) ? "*" : ""}: ${state}${e ? `  \`${e.cmd}\`` : ""}${e?.screenshot ? `  shot=${e.screenshot}` : ""}`);
  }
  for (const w of task.waived || []) lines.push(`gate ${w.kind}: WAIVED (${w.reason})`);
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
<!-- Set the Status line to APPROVED only after a human ran this test. Agents must not edit Status. -->
`,
  );
  return p;
}

export function writePremortemRecord(root, task, pm) {
  const dir = path.join(root, loadConfig(root).qualityDir);
  fs.mkdirSync(dir, { recursive: true });
  const p = path.join(dir, `premortem-${task.id}.md`);
  const rows = pm.findings.map((f) => `| ${f.id} | ${f.severity} | ${f.status} | ${f.title.replace(/\|/g, "/")} | ${(f.note || "").replace(/\|/g, "/")} |`);
  fs.writeFileSync(
    p,
    `# Pre-mortem ${task.id}
Task: ${task.prompt.replace(/\s+/g, " ").slice(0, 160)}
Date: ${now()}
Open Critical/High: ${openBlockers(pm).length}

| id | severity | status | finding | note |
|---|---|---|---|---|
${rows.join("\n")}
`,
  );
  return p;
}
