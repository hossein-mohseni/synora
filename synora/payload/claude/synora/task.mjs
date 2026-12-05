#!/usr/bin/env node
// Agent-facing CLI for the Synora workflow. Compact output on purpose (token budget).
// Usage: node .claude/synora/task.mjs <status|advance|ask|reclassify|gate|gates|waive|premortem|manual-test|report|schedule|route> ...
import fs from "node:fs";
import path from "node:path";
import { loadTask, saveTask, setPhase, loadPremortem, savePremortem, missingPreviewSections, projectDir, stateDir } from "./lib/state.mjs";
import { raise } from "./lib/classify.mjs";
import {
  configuredGates, requiredGates, runGate, verifyCompletion, report,
  writeManualTest, writePremortemRecord, openBlockers,
} from "./lib/quality.mjs";
import { schedule, routeModel } from "./lib/schedule.mjs";

const root = projectDir();
const argv = process.argv.slice(2);
const cmd = argv[0];
const sep = argv.indexOf("--");
// One arg = a shell string, used as-is. Several args = an argv: quote each so `python -c "print('ok')"` survives the shell.
const quoteArg = (a) => /^[\w@%+=:,./\\-]+$/.test(a) ? a
  : process.platform === "win32" ? `"${a.replace(/"/g, '\\"')}"` : `'${a.replace(/'/g, `'\\''`)}'`;
const tailArgs = sep >= 0 ? argv.slice(sep + 1) : [];
const tailCmd = tailArgs.length === 1 ? tailArgs[0] : tailArgs.map(quoteArg).join(" ");
const args = sep >= 0 ? argv.slice(1, sep) : argv.slice(1);

function parse(list) {
  const pos = [];
  const opt = {};
  for (let i = 0; i < list.length; i++) {
    const a = list[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const next = list[i + 1];
      if (next === undefined || next.startsWith("--")) opt[k] = true;
      else {
        opt[k] = k in opt && opt[k] !== true ? [].concat(opt[k], next) : next;
        i++;
      }
    } else pos.push(a);
  }
  return { pos, opt };
}
const { pos, opt } = parse(args);
const many = (v) => (v === undefined || v === true ? [] : [].concat(v));
const out = (...l) => console.log(l.join("\n"));
const fail = (msg) => {
  console.error(`ERROR: ${msg}`);
  process.exit(1);
};

const TRANSITIONS = {
  classified: ["investigating", "refined", "executing"],
  investigating: ["refined"],
  refined: ["previewed"],
  previewed: ["executing"],
  executing: ["validating"],
  validating: ["completed", "executing"],
};

function needTask() {
  const t = loadTask(root);
  if (!t) fail("no active task (no prompt has been classified yet)");
  return t;
}

function advance(to) {
  const t = needTask();
  if (!(TRANSITIONS[t.phase] || []).includes(to)) fail(`illegal transition ${t.phase} -> ${to}. allowed: ${(TRANSITIONS[t.phase] || []).join(", ") || "none"}`);

  if (to === "executing" && t.phase === "classified") {
    if (!opt.light) fail("full Prompt Master flow required: investigate/refine/preview first (--light is for trivial tasks only)");
    if (t.cls.complexity !== "trivial") fail(`--light not allowed: complexity=${t.cls.complexity}. Do investigate -> refine -> preview.`);
  }
  if (to === "refined" && t.phase === "classified" && t.cls.investigate && t.cls.complexity !== "simple")
    fail(`complexity=${t.cls.complexity}: investigate first (advance investigating), then refine`);

  if (to === "previewed") {
    const p = typeof opt.preview === "string" ? path.resolve(root, opt.preview) : "";
    if (!p || !fs.existsSync(p)) fail("--preview <file> required (markdown with the 8 mandatory sections)");
    const text = fs.readFileSync(p, "utf8");
    const missing = missingPreviewSections(text);
    if (missing.length) fail(`preview missing sections: ${missing.join(", ")}`);
    if (t.cls.grill && !/^#{1,4}\s*grill/im.test(text))
      fail("complex/ambiguous task: preview needs a '## Grill' section (targeted questions asked, or 'none needed: <repo evidence>')");
    fs.mkdirSync(stateDir(root), { recursive: true });
    if (p !== path.join(stateDir(root), "preview.md")) fs.copyFileSync(p, path.join(stateDir(root), "preview.md"));
    setPhase(root, t, "previewed", "preview validated");
    return out("phase=previewed. NOW show the preview to the user in chat (verbatim), then either:", "  ask:      task.mjs ask \"<blocking question>\"  (then STOP)", "  proceed:  task.mjs advance executing   (only if no blocking ambiguity and no destructive/high-impact action pending)");
  }
  if (to === "executing" && t.phase === "previewed" && t.awaiting === "user") fail("blocked: waiting for the user's answer to an open question");

  if (to === "completed") {
    const problems = verifyCompletion(root, t);
    if (problems.length) fail(`cannot complete:\n- ${problems.join("\n- ")}`);
    setPhase(root, t, "completed", "all gates verified");
    return out("phase=completed", report(root, t));
  }
  setPhase(root, t, to, opt.light ? "light" : "");
  out(`phase=${to}`);
}

function runGateCmd(kind, command, screenshot) {
  needTask();
  const e = runGate(root, kind, command, { screenshot });
  out(`gate ${kind}: ${e.exit === 0 ? "PASS" : "FAIL"} (exit ${e.exit}, ${e.ms}ms) \`${command}\``);
  if (e.problems) out(...e.problems.map((p) => `  ! ${p}`));
  if (e.exit !== 0 || e.problems) out(e.tail);
  return e.exit === 0 && !e.problems;
}

function premortem() {
  const t = needTask();
  const pm = loadPremortem(root);
  const sub = pos[0];
  const find = () => pm.findings.find((f) => String(f.id) === String(pos[1])) || fail(`no finding #${pos[1]}`);
  if (sub === "add") {
    const sev = String(opt.severity || "").toLowerCase();
    if (!["critical", "high", "medium", "info"].includes(sev)) fail("--severity critical|high|medium|info");
    if (typeof opt.title !== "string") fail("--title required");
    const f = { id: pm.findings.length + 1, severity: sev, title: opt.title, status: sev === "info" || sev === "medium" ? "recorded" : "open", note: typeof opt.note === "string" ? opt.note : "" };
    pm.findings.push(f);
    pm.finalized = false;
    savePremortem(root, pm);
    return out(`finding #${f.id} ${f.severity} ${f.status}`);
  }
  if (sub === "resolve" || sub === "disposition") {
    const f = find();
    if (typeof opt.note !== "string") fail("--note required (what was fixed / what the user decided)");
    if (sub === "disposition" && opt.by !== "user") fail("disposition requires --by user and the user's decision in --note");
    f.status = sub === "resolve" ? "resolved" : "dispositioned";
    f.note = opt.note;
    pm.finalized = false;
    savePremortem(root, pm);
    return out(`finding #${f.id} ${f.status}`);
  }
  if (sub === "finalize") {
    if (t.phase !== "validating") fail(`finalize only after validation (phase=${t.phase})`);
    if (!pm.findings.length) fail("record at least one finding (informational 'reviewed X, no blocking risk' counts)");
    pm.finalized = true;
    savePremortem(root, pm);
    const rec = writePremortemRecord(root, t, pm);
    const blockers = openBlockers(pm);
    out(`record: ${path.relative(root, rec)}  (commit it: merge-guard reads it)`);
    return blockers.length ? out(`BLOCKED: ${blockers.length} open Critical/High — resolve safely in scope or ask the user for a disposition.`, ...blockers.map((f) => `  #${f.id} ${f.severity} ${f.title}`)) : out("no open Critical/High");
  }
  out(pm.findings.map((f) => `#${f.id} ${f.severity} ${f.status} ${f.title}`).join("\n") || "(no findings)", `finalized=${pm.finalized}`);
}

function main() {
switch (cmd) {
  case "status": {
    const t = loadTask(root);
    if (!t) out("no active task");
    else out(`task ${t.id} phase=${t.phase} awaiting=${t.awaiting || "-"}`, `class ${JSON.stringify(t.cls)}`, `required gates: ${requiredGates(root, t).join(",") || "none"}  configured: ${Object.keys(configuredGates(root)).join(",") || "none"}`);
    break;
  }
  case "advance":
    if (!pos[0]) fail("advance <phase>");
    advance(pos[0]);
    break;
  case "ask": {
    const t = needTask();
    if (!pos.length) fail('ask "<question>"');
    t.awaiting = "user";
    t.questions = [...(t.questions || []), ...pos];
    saveTask(root, t);
    out("awaiting=user. STOP now: ask the user these question(s) (targeted, with your recommended answer), do not edit anything.");
    break;
  }
  case "reclassify": {
    const t = needTask();
    t.cls = raise(t.cls, { complexity: opt.complexity, risk: opt.risk, ui: !!opt.ui, grill: !!opt.grill });
    saveTask(root, t);
    out(`class ${JSON.stringify(t.cls)} (raise-only)`);
    break;
  }
  case "gate":
    if (!pos[0] || !tailCmd) fail("gate <test|lint|typecheck|build|ui> [--screenshot f] -- <command...>");
    process.exit(runGateCmd(pos[0], tailCmd, typeof opt.screenshot === "string" ? opt.screenshot : undefined) ? 0 : 1);
    break;
  case "gates": {
    const t = needTask();
    const have = configuredGates(root);
    const kinds = requiredGates(root, t);
    if (!kinds.length) return out("no gates required (read-only or docs-only change)");
    let ok = true;
    for (const k of kinds) {
      if (!have[k]) {
        out(`gate ${k}: NOT CONFIGURED — run \`task.mjs gate ${k} -- <cmd>\` yourself or ask the user to waive`);
        ok = false;
      } else ok = runGateCmd(k, have[k], undefined) && ok;
    }
    if (ok && t.phase === "executing") setPhase(root, t, "validating", "gates passed");
    out(ok ? "ALL REQUIRED GATES PASS" : "GATES INCOMPLETE");
    process.exit(ok ? 0 : 1);
    break;
  }
  case "waive": {
    const t = needTask();
    if (!pos[0] || typeof opt.reason !== "string") fail("waive <kind> --reason \"<user-authorised reason>\"");
    t.waived = [...(t.waived || []), { kind: pos[0], reason: opt.reason, ts: new Date().toISOString() }];
    saveTask(root, t);
    out(`gate ${pos[0]} waived (recorded in report)`);
    break;
  }
  case "premortem":
    premortem();
    break;
  case "manual-test": {
    const t = loadTask(root);
    if (typeof opt.title !== "string") fail('manual-test --title "..." [--env ..] [--prereq ..]... [--step ..]... [--expect ..]... [--evidence ..] [--optional]');
    const p = writeManualTest(root, t, { title: opt.title, env: opt.env, prereq: many(opt.prereq), steps: many(opt.step), expect: many(opt.expect), evidence: opt.evidence, optional: !!opt.optional });
    out(`manual test doc: ${path.relative(root, p)}  Status: PENDING (not a pass; include path in final report; human must approve before merge)`);
    break;
  }
  case "report": {
    const t = needTask();
    out(report(root, t));
    break;
  }
  case "schedule": {
    if (!pos[0]) fail("schedule <workstreams.json>");
    const res = schedule(JSON.parse(fs.readFileSync(path.resolve(root, pos[0]), "utf8")));
    res.waves.forEach((w, i) => out(`wave ${i + 1} (parallel x${w.length}): ${w.map((s) => `${s.id}[${s.model}${s.mode === "inline" ? ",inline" : ""}]`).join("  ")}`));
    res.notes.forEach((n) => out(`note: ${n}`));
    break;
  }
  case "route":
    out(routeModel(pos[0]));
    break;
  default:
    out("task.mjs <status|advance <phase>|ask|reclassify|gate|gates|waive|premortem|manual-test|report|schedule|route>");
    process.exit(cmd ? 1 : 0);
}
}
main();
