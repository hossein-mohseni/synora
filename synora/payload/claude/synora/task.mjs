#!/usr/bin/env node
// Agent-facing CLI for the Synora workflow. Compact output on purpose (token budget).
// Usage: node .claude/synora/task.mjs [--task <id>] <status|advance|ask|reclassify|gate|gates|waive|override|premortem|manual-test|report|schedule|route|list|adopt|archive|doctor|model> ...
// Without --task: SYNORA_TASK, else the single active task (several active tasks => pass --task).
import fs from "node:fs";
import path from "node:path";
import {
  resolveTask, loadTaskById, saveTask, setPhase, addLog, updateTask, listTasks, isActive, bindSession, loadSession, archiveCompleted,
  loadPremortem, updatePremortem, missingPreviewSections, projectDir, stateDir, taskFile, StateError, now, validTaskId,
} from "./lib/state.mjs";
import { raise } from "./lib/classify.mjs";
import {
  configuredGates, requiredGates, runGate, verifyCompletion, report, settleChanges, loadConfig,
  writeManualTest, writePremortemRecord, openBlockers, writeIncompleteRecord, findAgentBrowserStatus,
} from "./lib/quality.mjs";
import { changedPaths } from "./lib/changes.mjs";
import { parseModel, describeModel } from "./lib/models.mjs";
import { schedule, routeModel } from "./lib/schedule.mjs";

const root = projectDir();
const raw = process.argv.slice(2);
const sep = raw.indexOf("--");
const head = sep >= 0 ? raw.slice(0, sep) : raw;
const tailArgs = sep >= 0 ? raw.slice(sep + 1) : [];
// --task <id> may appear anywhere before `--` (the injected `T` alias puts it first)
let taskId = null;
const argv = [];
for (let i = 0; i < head.length; i++) {
  if (head[i] === "--task" && head[i + 1]) {
    taskId = head[++i];
    continue;
  }
  argv.push(head[i]);
}
if (taskId && !validTaskId(taskId)) {
  console.error(`ERROR: invalid task id '${taskId}'`);
  process.exit(1);
}
const cmd = argv[0];
const args = argv.slice(1);
// One arg = a shell string, used as-is. Several args = an argv: quote each so `python -c "print('ok')"` survives the shell.
const quoteArg = (a) => /^[\w@%+=:,./\\-]+$/.test(a) ? a
  : process.platform === "win32" ? `"${a.replace(/"/g, '\\"')}"` : `'${a.replace(/'/g, `'\\''`)}'`;
const tailCmd = tailArgs.length === 1 ? tailArgs[0] : tailArgs.map(quoteArg).join(" ");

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
const TASKCMD = (t) => `node "${path.join(root, ".claude", "synora", "task.mjs")}" --task ${t.id}`;

function needTask() {
  const t = resolveTask(root, { taskId });
  if (!t) fail("no active task (no prompt has been classified yet)");
  return t;
}
const needTaskOrNull = () => resolveTask(root, { taskId }); // throws StateError on ambiguity/corruption (reported by main's catch)
const maybeTask = () => {
  try {
    return resolveTask(root, { taskId });
  } catch {
    return null;
  }
};

function advance(to) {
  let t = needTask();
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
    const dest = taskFile(root, t.id, "preview.md");
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    if (path.resolve(p) !== dest) fs.copyFileSync(p, dest);
    setPhase(root, t, "previewed", "preview validated");
    return out("phase=previewed. NOW show the preview to the user in chat (verbatim), then either:", `  ask:      ${TASKCMD(t)} ask "<blocking question>"  (then STOP)`, "  proceed:  advance executing   (only if no blocking ambiguity and no destructive/high-impact action pending)");
  }
  if (to === "executing" && t.phase === "previewed" && t.awaiting === "user") fail("blocked: waiting for the user's answer to an open question");

  if (to === "completed") {
    t = settleChanges(root, t);
    const problems = verifyCompletion(root, t);
    if (problems.length) fail(`cannot complete:\n- ${problems.join("\n- ")}`);
    setPhase(root, t, "completed", "all gates verified");
    const inc = path.join(root, loadConfig(root).qualityDir, `incomplete-${t.id}.md`);
    if (fs.existsSync(inc)) writeIncompleteRecord(root, t, ["resolved: all completion conditions now verified"], "RESOLVED");
    return out("phase=completed", report(root, t));
  }
  setPhase(root, t, to, opt.light ? "light" : "");
  out(`phase=${to}`);
}

function runGateCmd(t, kind, command, screenshot, require) {
  const e = runGate(root, t, kind, command, { screenshot, require });
  out(`gate ${kind}: ${e.exit === 0 && !e.problems ? "PASS" : e.status === "unavailable" ? "UNRESOLVED" : "FAIL"} (exit ${e.exit}, ${e.ms}ms) \`${command}\`${e.ui ? `  agent-browser x${e.ui.invocations} [${e.ui.commands.join(",")}] shots=${e.ui.screenshots.length}` : ""}`);
  if (e.problems) out(...e.problems.map((p) => `  ! ${p}`));
  if (e.manualTest) out(`  manual test doc: ${e.manualTest}  Status: PENDING (the gate stays unresolved until a human approves it or the user waives it)`);
  if (e.exit !== 0 || e.problems) out(e.tail);
  return e.exit === 0 && !e.problems;
}

function premortem() {
  const t = needTask();
  const sub = pos[0];
  // Validate first, then mutate under the task lock: fail() exits the process and must not run inside a read-modify-write.
  if (sub === "add") {
    const sev = String(opt.severity || "").toLowerCase();
    if (!["critical", "high", "medium", "info"].includes(sev)) fail("--severity critical|high|medium|info");
    if (typeof opt.title !== "string") fail("--title required");
    const f = updatePremortem(root, t.id, (pm) => {
      const f = { id: Math.max(0, ...pm.findings.map((x) => x.id)) + 1, severity: sev, title: opt.title, status: sev === "info" || sev === "medium" ? "recorded" : "open", note: typeof opt.note === "string" ? opt.note : "" };
      pm.findings.push(f);
      pm.finalized = false;
      return f;
    });
    return out(`finding #${f.id} ${f.severity} ${f.status}`);
  }
  if (sub === "resolve" || sub === "disposition") {
    if (typeof opt.note !== "string") fail("--note required (what was fixed / what the user decided)");
    if (sub === "disposition" && opt.by !== "user") fail("disposition requires --by user and the user's decision in --note");
    const f = updatePremortem(root, t.id, (pm) => {
      const f = pm.findings.find((x) => String(x.id) === String(pos[1]));
      if (!f) return null;
      f.status = sub === "resolve" ? "resolved" : "dispositioned";
      f.note = opt.note;
      if (sub === "disposition") f.by = "user";
      pm.finalized = false;
      return { ...f };
    });
    if (!f) fail(`no finding #${pos[1]}`);
    return out(`finding #${f.id} ${f.status}`);
  }
  if (sub === "finalize") {
    if (t.phase !== "validating") fail(`finalize only after validation (phase=${t.phase})`);
    const pm = updatePremortem(root, t.id, (pm) => {
      if (!pm.findings.length) return null;
      pm.finalized = true;
      return JSON.parse(JSON.stringify(pm));
    });
    if (!pm) fail("record at least one finding (informational 'reviewed X, no blocking risk' counts)");
    const rec = writePremortemRecord(root, t, pm);
    const blockers = openBlockers(pm);
    out(`record: ${rec}  (commit it: merge-guard reads it)`);
    return blockers.length ? out(`BLOCKED: ${blockers.length} open Critical/High — resolve safely in scope or ask the user for a disposition.`, ...blockers.map((f) => `  #${f.id} ${f.severity} ${f.title}`)) : out("no open Critical/High");
  }
  const pm = loadPremortem(root, t.id);
  out(pm.findings.map((f) => `#${f.id} ${f.severity} ${f.status} ${f.title}`).join("\n") || "(no findings)", `finalized=${pm.finalized}`);
}

function main() {
  switch (cmd) {
    case "status": {
      const t = needTaskOrNull();
      if (!t) return out("no active task");
      const s = loadSession(root, t.session || "default");
      const d = describeModel(parseModel(s.model), s.permissionMode);
      out(`task ${t.id} phase=${t.phase} awaiting=${t.awaiting || "-"}${t.superseded ? ` SUPERSEDED by ${t.superseded.by}` : ""}`, `class ${JSON.stringify(t.cls)}`, `model: ${d.text}`, `changes: ${t.changes ? `${t.changes.mode}, ${changedPaths(t).length} file(s)` : "not detected yet"}`, `required gates: ${requiredGates(root, t).join(",") || "none"}  configured: ${Object.keys(configuredGates(root)).join(",") || "none"}`);
      break;
    }
    case "advance":
      if (!pos[0]) fail("advance <phase>");
      advance(pos[0]);
      break;
    case "ask": {
      const t = needTask();
      if (!pos.length) fail('ask "<question>"');
      updateTask(root, t.id, (x) => {
        x.awaiting = "user";
        x.questions = [...(x.questions || []), ...pos];
      });
      out("awaiting=user. STOP now: ask the user these question(s) (targeted, with your recommended answer), do not edit anything.");
      break;
    }
    case "reclassify": {
      const t = needTask();
      const n = updateTask(root, t.id, (x) => {
        x.cls = raise(x.cls, { complexity: opt.complexity, risk: opt.risk, ui: !!opt.ui, grill: !!opt.grill });
      });
      out(`class ${JSON.stringify(n.cls)} (raise-only)`);
      break;
    }
    case "gate": {
      if (!pos[0] || !tailCmd) fail("gate <test|lint|typecheck|build|ui> [--screenshot f] [--require click,fill] -- <command...>");
      const t = settleChanges(root, needTask());
      const extra = typeof opt.require === "string" ? opt.require.split(",").filter(Boolean) : [];
      process.exit(runGateCmd(t, pos[0], tailCmd, typeof opt.screenshot === "string" ? opt.screenshot : undefined, extra) ? 0 : 1);
      break;
    }
    case "gates": {
      let t = settleChanges(root, needTask());
      const have = configuredGates(root);
      const kinds = requiredGates(root, t);
      if (!kinds.length) return out(`no gates required (${changedPaths(t).length ? "docs-only change" : "no changes detected"})`);
      let ok = true;
      for (const k of kinds) {
        if (!have[k]) {
          out(`gate ${k}: NOT CONFIGURED — run \`task.mjs gate ${k} -- <cmd>\` yourself or ask the user to waive`);
          ok = false;
        } else ok = runGateCmd(t, k, have[k], undefined, []) && ok;
        t = loadTaskById(root, t.id);
      }
      if (ok && t.phase === "executing") setPhase(root, t, "validating", "gates passed");
      out(ok ? "ALL REQUIRED GATES PASS" : "GATES INCOMPLETE");
      process.exit(ok ? 0 : 1);
      break;
    }
    case "waive": {
      const t = needTask();
      if (!pos[0] || typeof opt.reason !== "string") fail("waive <kind> --reason \"<user-authorised reason>\"");
      updateTask(root, t.id, (x) => {
        x.waived = [...(x.waived || []), { kind: pos[0], reason: opt.reason, ts: now(), by: "user-authorised" }];
      });
      out(`gate ${pos[0]} waived (recorded in report)`);
      break;
    }
    case "override": {
      // Explicit, auditable, task-scoped, user-authorised (the hook asks the user before this runs). Lets a BROKEN hook fail open for this task only.
      const t = needTask();
      if (typeof opt.reason !== "string") fail('override --reason "<why enforcement may fail open for this task>"');
      updateTask(root, t.id, (x) => {
        x.overrides = [...(x.overrides || []), { kind: "hook-failure", reason: opt.reason, ts: now(), by: "user-authorised" }];
        addLog(x, `override hook-failure: ${opt.reason}`);
      });
      out(`override recorded for task ${t.id} (scope: this task only; shown in every report)`);
      break;
    }
    case "premortem":
      premortem();
      break;
    case "manual-test": {
      const t = maybeTask();
      if (typeof opt.title !== "string") fail('manual-test --title "..." [--env ..] [--prereq ..]... [--step ..]... [--expect ..]... [--evidence ..] [--optional]');
      const p = writeManualTest(root, t, { title: opt.title, env: opt.env, prereq: many(opt.prereq), steps: many(opt.step), expect: many(opt.expect), evidence: opt.evidence, optional: !!opt.optional });
      out(`manual test doc: ${p}  Status: PENDING (not a pass; include path in final report; human must approve before merge)`);
      break;
    }
    case "report": {
      const t = settleChanges(root, needTask());
      out(report(root, t));
      break;
    }
    case "list": {
      const ts = listTasks(root);
      out(ts.map((t) => `${t.id} ${t.phase}${t.superseded ? " superseded" : ""} session=${t.session || "-"} ${String(t.prompt).replace(/\s+/g, " ").slice(0, 60)}`).join("\n") || "(no tasks)");
      break;
    }
    case "adopt": {
      // Resume an earlier task in a session (explicit + logged). `--session` is shown in the SessionStart note.
      const id = pos[0];
      if (!id || typeof opt.session !== "string") fail("adopt <taskId> --session <sid>");
      const t = loadTaskById(root, id);
      if (!t) fail(`no such task '${id}'`);
      if (t.phase === "completed") fail("task is completed; start a new task instead");
      const prevId = loadSession(root, opt.session).taskId;
      if (prevId && prevId !== id && validTaskId(prevId)) {
        const prev = loadTaskById(root, prevId);
        if (isActive(prev)) updateTask(root, prevId, (x) => { x.superseded = { by: id, ts: now() }; });
      }
      updateTask(root, id, (x) => {
        delete x.superseded;
        x.session = opt.session;
        addLog(x, `adopted by session ${opt.session}`);
      });
      bindSession(root, opt.session, id);
      out(`session ${opt.session} now continues task ${id} (phase=${t.phase})`);
      break;
    }
    case "archive": {
      const moved = archiveCompleted(root, Number(opt.keep ?? 20));
      out(moved.length ? `archived (moved, not deleted) to ${path.join(stateDir(root), "archive")}: ${moved.join(", ")}` : "nothing to archive");
      break;
    }
    case "model": {
      const s = loadSession(root, typeof opt.session === "string" ? opt.session : "default");
      const info = parseModel(s.model);
      out(`model: ${describeModel(info, s.permissionMode).text}`, `history: ${(s.modelHistory || []).map((h) => h.model || "(none)").join(" -> ") || "(none)"}`);
      break;
    }
    case "doctor": {
      const problems = [];
      try {
        fs.mkdirSync(stateDir(root), { recursive: true });
        fs.accessSync(stateDir(root), fs.constants.W_OK);
      } catch (e) {
        problems.push(`state dir not writable: ${e.message}`);
      }
      try {
        listTasks(root); // throws StateError on a corrupt task file
      } catch (e) {
        problems.push(e.message);
      }
      const log = path.join(stateDir(root), "hook-errors.log");
      if (fs.existsSync(log)) problems.push(`hook errors logged: ${log} (last: ${fs.readFileSync(log, "utf8").trim().split("\n").slice(-1)[0].slice(0, 160)})`);
      out(...(problems.length ? problems.map((p) => `! ${p}`) : ["ok: state readable, writable, no hook errors logged"]), `agent-browser: ${findAgentBrowserStatus()}`);
      process.exit(problems.length ? 1 : 0);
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
      out("task.mjs [--task id] <status|advance <phase>|ask|reclassify|gate|gates|waive|override|premortem|manual-test|report|schedule|route|list|adopt|archive|doctor|model>");
      process.exit(cmd ? 1 : 0);
  }
}
try {
  main();
} catch (e) {
  if (e instanceof StateError) fail(e.message);
  throw e;
}
