// Claude Code hook engine, loaded by the hook.mjs launcher: <SessionStart|UserPromptSubmit|PreToolUse|PostToolUse|SubagentStart|SubagentStop|Stop>
// Reads the event JSON (stdin, pre-read by the launcher), prints a decision JSON on stdout.
// Failure policy (see failClosed): CRITICAL enforcement events (UserPromptSubmit, PreToolUse, Stop) fail CLOSED
// when enforcement cannot be evaluated; diagnostics/convenience events (SessionStart, PostToolUse,
// SubagentStart/Stop) fail open. Every internal error is logged to .claude/state/hook-errors.log.
import fs from "node:fs";
import path from "node:path";
import { classify, isContinuation, isSlashCommand } from "./lib/classify.mjs";
import {
  resolveTask, newTask, projectDir, stateDir, logError, now, sidOf, loadSession, saveSessionInfo, updateTask, listTasks, isActive,
  setDegraded, getDegraded, clearDegraded, hasOverride, hookFailureAllowed,
} from "./lib/state.mjs";
import { loadConfig, verifyCompletion, settleChanges, LEGACY_BROWSER, writeIncompleteRecord, ignoreList } from "./lib/quality.mjs";
import { captureBaseline, changedPaths, isUnverifiable } from "./lib/changes.mjs";
import { analyzeCommand, protectedTouch, protectedPath } from "./lib/shellpolicy.mjs";
import { parseModel, describeModel, observe, inheritsOpus } from "./lib/models.mjs";
import {
  WORKER_AGENTS, OPUS_AGENTS, MUTATING_TOOLS, MAX_STOP_BLOCKS, POLICY_DIGEST, DESTRUCTIVE, DENY_ALWAYS, BROWSER_EXEC, BROWSER_CODE, MANIFESTS,
  matchesCommand, ghIdentity, rtkRewrite,
} from "./lib/policy.mjs";

const EVENT = process.argv[2];
const CRITICAL = new Set(["UserPromptSubmit", "PreToolUse", "Stop"]);
const RECOVERY = "Recovery (needs the user): inspect .claude/state/hook-errors.log, then `node .claude/synora/task.mjs doctor`. To proceed past a broken hook the USER can run `! node .claude/synora/task.mjs override --reason \"<why>\"` (task-scoped, audited) or export SYNORA_HOOK_FAILURE=allow in their shell. The agent must not do either.";

const readStdin = () => {
  try {
    return JSON.parse(globalThis.__SYNORA_STDIN ?? (fs.readFileSync(0, "utf8") || "{}"));
  } catch {
    return {};
  }
};
const emit = (o) => process.stdout.write(JSON.stringify(o));
const ctx = (name, text) => emit({ hookSpecificOutput: { hookEventName: name, additionalContext: text } });
const pre = (decision, reason) => emit({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: decision, permissionDecisionReason: reason } });
const deny = (reason) => pre("deny", reason);
const ask = (reason) => pre("ask", reason);

const TASK = (root, id) => `node "${path.join(root, ".claude", "synora", "task.mjs")}"${id ? ` --task ${id}` : ""}`;
const rel = (root, p) => path.relative(root, path.resolve(root, p)).replace(/\\/g, "/");
const inside = (root, p) => {
  const r = path.relative(root, path.resolve(root, p));
  return !r.startsWith("..") && !path.isAbsolute(r);
};
const dialectOf = (tool) => (tool === "PowerShell" ? "powershell" : "posix");

function modelLine(root, sid, permissionMode) {
  const s = loadSession(root, sid);
  const info = parseModel(s.model);
  return { info, d: describeModel(info, permissionMode || s.permissionMode) };
}

function protocol(root, task, sid, permissionMode) {
  const c = task.cls;
  const t = "T"; // alias defined once in the header: saves ~600 chars of injected context per task
  const { d } = modelLine(root, sid, permissionMode);
  const head = `[synora/prompt-master] task ${task.id} phase=${task.phase} | ${c.category} complexity=${c.complexity} risk=${c.risk}${c.ui ? " ui" : ""}${c.uiChange ? " ui-change" : ""}${c.grill ? " grill" : ""}\nT = ${TASK(root, task.id)}\nmodel: ${d.text}`;
  const escalate =
    c.complexity === "complex" && d.mainIsOpus !== true
      ? `Main session is ${d.mainIsOpus === "plan-only" ? "NOT executing with Opus (opusplan)" : "not verified as Opus"}: delegate architecture/decomposition/review decisions to the synora-architect subagent (model: opus) via the Agent tool; do not present them as Opus reasoning.`
      : "";
  if (c.complexity === "trivial")
    return `${head}\nTRIVIAL: state your 1-line interpretation in chat, then \`${t} advance executing --light\` before any edit. (Edits/mutating shell are blocked until phase=executing.)`;
  return [
    head,
    "Mandatory lifecycle; edits and mutating shell are BLOCKED until phase=executing:",
    c.investigate ? `1 investigate (only what the task needs; cheapest tool first): \`${t} advance investigating\`` : "1 (no investigation needed)",
    `2 refine -> write .claude/state/preview-draft.md with H2 sections: Interpretation, Refined prompt, Investigation findings, Plan, Acceptance criteria, Definition of Done, Verification, Assumptions & open questions${c.grill ? ", Grill" : ""}.`,
    `   \`${t} advance refined\`  then show the preview to the user in chat and \`${t} advance previewed --preview .claude/state/preview-draft.md\``,
    `3 material ambiguity OR destructive/irreversible/high-impact action -> \`${t} ask "<q>"\` then STOP and ask (targeted, with your recommended answer). Never assume silently.`,
    `4 otherwise continue automatically: \`${t} advance executing\`. After the work: \`${t} gates\` (validating) -> final pre-mortem -> \`${t} advance completed\`.`,
    c.grill ? "Grill Me applies (complex/ambiguous): targeted questions only; skip anything the repo or earlier decisions already answer." : "Grill Me does NOT apply: do not interrogate a clear task.",
    c.uiChange || c.ui ? "UI change: the `ui` gate is required — verify with Vercel agent-browser only (skill synora-ui-test); the gate checks real agent-browser executions, not script text." : "",
    c.risk === "high" ? "HIGH risk wording detected: name the risky action in the preview and get explicit approval before doing it." : "",
    escalate,
  ].filter(Boolean).join("\n");
}

// ---- non-critical -------------------------------------------------------------------------
function sessionStart(input, root, sid) {
  fs.mkdirSync(stateDir(root), { recursive: true });
  const obs = observe(loadSession(root, sid), input.model, input.source || "");
  saveSessionInfo(root, sid, { model: obs.session.model, modelHistory: obs.session.modelHistory, permissionMode: input.permission_mode });
  const d = describeModel(obs.info, input.permission_mode);
  const notes = [`[synora] workflow hooks active (Prompt Master, gates, model routing). session=${sid}`];
  if (obs.info.kind === "hybrid") notes.push(`Model: ${d.text}. The main session EXECUTES with Sonnet; escalate architecture/decomposition/review decisions to the synora-architect subagent (Opus) explicitly.`);
  else if (d.mainIsOpus === false) notes.push(`WARNING: orchestrator should run Opus but session model is '${input.model}'. Run /model opus (opusplan only uses Opus in plan mode).`);
  else if (d.mainIsOpus === "unknown") notes.push(`Model diagnostic: ${d.text}. Routing continues; verify the orchestrator model yourself.`);
  if (obs.changed) notes.push(`Model changed since last SessionStart: '${obs.from}' -> '${obs.info.raw}'.`);
  let mine = null;
  try {
    mine = resolveTask(root, { sid });
  } catch (e) {
    notes.push(`State problem: ${e.message}`);
  }
  if (mine && mine.phase !== "completed") notes.push(`Resume: task ${mine.id} phase=${mine.phase}${mine.awaiting ? " awaiting user" : ""}.`);
  const others = listTasks(root).filter((t) => isActive(t) && (!mine || t.id !== mine.id));
  if (others.length) notes.push(`Other active task(s): ${others.map((t) => `${t.id}(${t.phase})`).join(", ")}. They are untouched; resume one with \`${TASK(root)} adopt <id> --session ${sid}\`.`);
  ctx("SessionStart", notes.join(" "));
}

function postToolUse(input, root, sid) {
  if (!MUTATING_TOOLS.has(input.tool_name)) return;
  const task = resolveTask(root, { sid });
  if (!task) return;
  const ti = input.tool_input || {};
  const file = String(ti.file_path || ti.notebook_path || "");
  if (!file || !inside(root, file) || rel(root, file).startsWith(".claude/state/")) return;
  updateTask(root, task.id, (t) => {
    t.files = [...new Set([...(t.files || []), rel(root, file)])].slice(-300);
    t.lastMutationTs = now();
  });
}

const subagentStart = () => ctx("SubagentStart", POLICY_DIGEST);

function subagentStop(input) {
  if (!WORKER_AGENTS.has(input.agent_type) || input.stop_hook_active) return;
  if (!/\bevidence\s*:/i.test(String(input.last_assistant_message || "")))
    emit({ decision: "block", reason: 'Synora policy: finish with an "Evidence:" block (commands run -> actual results), or "Evidence: none (read-only)". Report ESCALATE: <why> if blocked.' });
}

// ---- critical -----------------------------------------------------------------------------
function userPrompt(input, root, sid) {
  const prompt = input.prompt || "";
  if (!prompt.trim() || isSlashCommand(prompt)) return;
  if (input.model || input.permission_mode) {
    const obs = input.model ? observe(loadSession(root, sid), input.model, "prompt") : null;
    saveSessionInfo(root, sid, { ...(obs ? { model: obs.session.model, modelHistory: obs.session.modelHistory } : {}), permissionMode: input.permission_mode });
  }
  const cur = resolveTask(root, { sid });
  if (isContinuation(prompt, cur)) {
    clearDegraded(root, sid);
    if (cur.awaiting === "user") {
      updateTask(root, cur.id, (t) => {
        t.awaiting = null;
      });
      return ctx("UserPromptSubmit", `[synora/prompt-master] user answered the open question(s) of task ${cur.id} (phase=${cur.phase}). Fold the answer into the preview if it changes scope, then continue the lifecycle.`);
    }
    return;
  }
  const cfg = loadConfig(root);
  const task = newTask(root, prompt, classify(prompt), { sid });
  captureBaseline(root, task.id, ignoreList(cfg));
  clearDegraded(root, sid);
  ctx("UserPromptSubmit", protocol(root, task, sid, input.permission_mode));
}

function preToolUse(input, root, sid) {
  const tool = input.tool_name;
  const ti = input.tool_input || {};
  const cfg = loadConfig(root);
  const task = resolveTask(root, { sid });
  const isShell = tool === "Bash" || tool === "PowerShell";
  const command = isShell ? String(ti.command || "") : "";
  const dialect = dialectOf(tool);
  const screenshotDir = path.posix.dirname(String(cfg.uiScreenshot).replace(/\\/g, "/")) || "screenshots";
  const analysis = isShell ? analyzeCommand(command, { root, dialect, screenshotDir }) : null;
  const filePath = String(ti.file_path || ti.notebook_path || "");

  // 0. Engine state is not writable by tools (task.mjs is the only writer); config edits need the user's approval.
  let configAsk = null;
  if (MUTATING_TOOLS.has(tool) && filePath) {
    const prot = protectedPath(root, filePath);
    if (prot === "state") return deny("Synora: .claude/state is engine-owned (task state, evidence, run records). Use task.mjs; editing it directly would fabricate evidence.");
    if (prot === "config") configAsk = "Synora: this edits the enforcement configuration (.claude/synora*, settings). Approve only if the user asked for it.";
  }
  if (analysis) {
    const pt = protectedTouch(analysis);
    if (pt.state) return deny(`Synora: '${pt.state}' is inside .claude/state (engine-owned). Use task.mjs; touching state directly would fabricate evidence.`);
    if (pt.config) configAsk = `Synora: command touches enforcement configuration ('${pt.config}'). Approve only if the user asked for it.`;
  }

  // 1. Vercel agent-browser is the only sanctioned UI test tool.
  if (!cfg.legacyBrowserFrameworks) {
    if (isShell && matchesCommand(BROWSER_EXEC, command, dialect))
      return deny("Synora policy: UI/browser tests use Vercel agent-browser only (no Playwright/Puppeteer/Cypress/Selenium, no silent fallback). If agent-browser cannot do this, report the limitation and create a Manual Test doc: task.mjs manual-test.");
    if (MUTATING_TOOLS.has(tool)) {
      const body = String(ti.content ?? ti.new_string ?? ti.new_source ?? "");
      const edits = Array.isArray(ti.edits) ? ti.edits.map((e) => e.new_string).join("\n") : "";
      if (MANIFESTS.test(filePath) && LEGACY_BROWSER.test(body + edits))
        return deny("Synora policy: do not add Playwright/Puppeteer/Cypress/Selenium dependencies; use Vercel agent-browser for UI tests.");
      if (tool === "Write" && !fs.existsSync(path.resolve(root, filePath)) && BROWSER_CODE.test(body))
        return deny("Synora policy: new browser-automation code must use Vercel agent-browser, not Playwright/Puppeteer/Cypress/Selenium.");
    }
  }

  // 2a. Degraded enforcement (state/classification failed earlier): no mutation until recovered.
  const degraded = getDegraded(root, sid);
  const mutatingNow = MUTATING_TOOLS.has(tool) ? !(filePath && (!inside(root, filePath) || rel(root, filePath) === ".claude/state/preview-draft.md")) : isShell && analysis.verdict !== "readonly";
  if (degraded && mutatingNow && !hasOverride(task, "hook-failure"))
    return deny(`Synora enforcement is DEGRADED (${degraded.reason}). Mutations are blocked until it recovers. ${RECOVERY}`);
  // Without a task the only thing standing between a mutation and no record at all is a writable state dir. If it is not
  // (and so a degraded marker could not even be written), refuse instead of letting work happen unrecorded.
  if (mutatingNow && !task && !hookFailureAllowed()) {
    try {
      const sd = path.join(stateDir(root), "sessions");
      fs.mkdirSync(sd, { recursive: true });
      fs.accessSync(sd, fs.constants.W_OK);
    } catch (e) {
      return deny(`Synora state directory is not writable (${e.code || e.message}): changes could not be tracked or verified. ${RECOVERY}`);
    }
  }

  // 2b. Prompt Master execution gate.
  if (task && task.phase !== "completed" && !["executing", "validating"].includes(task.phase) && mutatingNow) {
    const why = isShell ? ` (${analysis.reasons.slice(0, 3).join("; ")})` : "";
    return deny(`Prompt Master gate: phase=${task.phase}. No edits/mutating shell until the lifecycle reaches 'executing'${why}. Next: ${TASK(root, task.id)} status (trivial -> advance executing --light; else investigate -> refine -> preview).`);
  }

  if (configAsk) return ask(configAsk); // after the phase gate: a phase deny must win over an approval prompt

  // 3. Model routing for subagents.
  if (tool === "Agent" || tool === "Task") {
    const sub = ti.subagent_type || "general-purpose";
    if (ti.model === "opus" && !OPUS_AGENTS.has(sub))
      return deny(`Model routing: Opus is reserved for architecture/root-cause/review (synora-architect, synora-reviewer). Use synora-implementer (sonnet) or synora-mechanic (haiku) for '${sub}' work.`);
    if (sub === "general-purpose" && !ti.model && inheritsOpus(parseModel(loadSession(root, sid).model), input.permission_mode || loadSession(root, sid).permissionMode))
      return deny("Model routing: general-purpose inherits Opus. Use a synora-* agent (explicit model) or pass model:'sonnet'|'haiku'.");
  }

  // 4. Destructive / remote-write actions need explicit user approval; identity must match.
  if (isShell) {
    for (const [re, why] of DENY_ALWAYS) if (matchesCommand(re, command, dialect)) return deny(`Blocked: ${why}.`);
    const idErr = ghIdentity(root, cfg, command);
    if (idErr) return deny(`GitHub account guard: ${idErr}. Fix the connected account before any push/remote operation.`);
    for (const [re, why] of DESTRUCTIVE) if (matchesCommand(re, command, dialect)) return ask(`Synora: ${why} — approve?`);
    // 5. RTK: compact terminal output (normal permission flow still applies to the rewritten command). Fails open.
    if (tool === "Bash") {
      const next = rtkRewrite(command, analysis);
      if (next) return emit({ hookSpecificOutput: { hookEventName: "PreToolUse", updatedInput: { ...ti, command: next } } });
    }
  }
}

function stop(input, root, sid) {
  let task = resolveTask(root, { sid });
  if (!task || task.phase === "completed" || task.awaiting === "user") return;
  task = settleChanges(root, task); // tool-independent: Bash/Python/node edits count exactly like Edit
  if (!changedPaths(task).length && !(isUnverifiable(task) && task.cls.mutating)) return; // nothing changed: no gates owed
  const problems = task.phase === "executing" ? [`phase=executing: run \`${TASK(root, task.id)} gates\``] : verifyCompletion(root, task);
  if (!problems.length) return;
  if ((task.stopBlocks || 0) >= MAX_STOP_BLOCKS) {
    const rec = writeIncompleteRecord(root, task, problems);
    emit({ systemMessage: `Synora: task ${task.id} left INCOMPLETE — ${problems.length} unmet completion condition(s) (recorded in ${path.relative(root, rec).replace(/\\/g, "/")}; merge-guard will block it). Do not report success.` });
    return;
  }
  updateTask(root, task.id, (t) => {
    t.stopBlocks = (t.stopBlocks || 0) + 1;
  });
  emit({ decision: "block", reason: `Task not complete (evidence-based gates):\n- ${problems.join("\n- ")}\nResolve these (or ask the user) before finishing. Do not claim success without evidence.` });
}

// Critical enforcement failed to evaluate: block (never a silent success) unless the USER authorised otherwise.
function failClosed(err, input, root, sid) {
  logError(root, err);
  const msg = String(err && err.message ? err.message : err).slice(0, 300);
  if (hookFailureAllowed()) return logError(root, `SYNORA_HOOK_FAILURE=allow (user env): ${EVENT} failed open`);
  let task = null;
  try {
    task = resolveTask(root, { sid });
  } catch {}
  if (hasOverride(task, "hook-failure")) return logError(root, `override active for task ${task.id}: ${EVENT} failed open`);
  if (EVENT === "PreToolUse") return deny(`Synora enforcement could not be evaluated (fail-closed): ${msg}. ${RECOVERY}`);
  if (EVENT === "Stop") {
    if (input.stop_hook_active) return emit({ systemMessage: `Synora: completion could NOT be verified (${msg}). Treat the task as unverified. ${RECOVERY}` });
    return emit({ decision: "block", reason: `Synora could not verify completion (fail-closed): ${msg}. ${RECOVERY}` });
  }
  if (EVENT === "UserPromptSubmit") {
    try {
      setDegraded(root, sid, `${EVENT}: ${msg}`);
    } catch {}
    return ctx("UserPromptSubmit", `[synora] ENFORCEMENT DEGRADED: task classification failed (${msg}). Edits and mutating shell are blocked until it recovers. ${RECOVERY}`);
  }
}

const input = readStdin();
const root = projectDir(input);
const sid = sidOf(input);
try {
  const handlers = { SessionStart: sessionStart, UserPromptSubmit: userPrompt, PreToolUse: preToolUse, PostToolUse: postToolUse, SubagentStart: subagentStart, SubagentStop: subagentStop, Stop: stop };
  (handlers[EVENT] || (() => {}))(input, root, sid);
} catch (err) {
  if (CRITICAL.has(EVENT)) {
    try {
      failClosed(err, input, root, sid);
    } catch (e2) {
      logError(root, e2);
    }
  } else logError(root, err);
}
