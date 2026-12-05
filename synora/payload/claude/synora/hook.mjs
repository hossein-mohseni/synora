#!/usr/bin/env node
// Claude Code hook dispatcher: node hook.mjs <SessionStart|UserPromptSubmit|PreToolUse|PostToolUse|SubagentStart|SubagentStop|Stop>
// Reads the event JSON on stdin, prints a decision JSON on stdout. Fail-open: an internal error is
// logged to .claude/state/hook-errors.log and never blocks the session.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { classify, isContinuation, isSlashCommand } from "./lib/classify.mjs";
import { loadTask, newTask, saveTask, projectDir, stateDir, logError, now } from "./lib/state.mjs";
import { loadConfig, verifyCompletion, LEGACY_BROWSER } from "./lib/quality.mjs";

const EVENT = process.argv[2];
const WORKER_AGENTS = new Set(["synora-implementer", "synora-mechanic", "synora-ui-tester", "general-purpose"]);
const OPUS_AGENTS = new Set(["synora-architect", "synora-reviewer"]);
const MUTATING_TOOLS = new Set(["Edit", "Write", "MultiEdit", "NotebookEdit"]);
const MAX_STOP_BLOCKS = 2;

const POLICY_DIGEST = `[synora policy v1] You are a worker under an Opus orchestrator.
- Follow existing architecture/conventions. No new deps, no unrelated refactors, no silent public-API/contract changes. Respect security boundaries; no secrets in code/logs.
- Add/update tests for behaviour you change. Verify before reporting.
- Evidence, not assumptions: never claim a test passed unless you ran it and it passed. Your final message MUST end with "Evidence:" (command -> result), or "Evidence: none (read-only)".
- Escalate, don't gamble: architectural uncertainty, scope creep or cross-module risk => stop early, reply "ESCALATE: <why>".
- UI/browser tests: Vercel agent-browser ONLY (open -> snapshot -i -> @refs -> screenshot -> close). Never Playwright/Puppeteer/Cypress/Selenium; no silent fallback; if blocked, report the limit and request a Manual Test doc.
- Output style caveman ultra: terse, no preamble/recap, code/errors/commands exact. Method ponytail ultra: YAGNI, reuse before write, root cause not symptom, stdlib first, one runnable check.
- Context tools on demand only (semble / codebase-memory / graphify when cheaper than Read/rg; rtk for noisy shell output). No duplicate retrieval.
- Edits are gated by the Prompt Master phase; if blocked, tell the orchestrator.`;

const DESTRUCTIVE = [
  [/\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r|-r\b|--recursive)/i, "recursive delete"],
  [/Remove-Item\b[^\n]*-Recurse/i, "recursive delete"],
  [/\bgit\s+push\b/i, "git push (remote write)"],
  [/\bgit\s+reset\s+--hard\b/i, "git reset --hard"],
  [/\bgit\s+clean\s+-[a-z]*f/i, "git clean -f"],
  [/\bgit\s+(checkout|restore)\s+(--\s+)?\.(\s|$)/i, "discard working tree"],
  [/\bgit\s+branch\s+-D\b/i, "force-delete branch"],
  [/\b(drop|truncate)\s+(table|database|schema)\b/i, "destructive SQL"],
  [/\bdelete\s+from\s+\w+\s*(;|$)/i, "unbounded DELETE"],
  [/\bgh\s+api\b[^\n]*(-X|--method)\s*(POST|PUT|PATCH|DELETE)/i, "GitHub API write"],
  [/\bgh\s+(pr\s+merge|release\s+(create|delete)|repo\s+(delete|edit)|ruleset|workflow\s+run)\b/i, "GitHub remote write"],
  [/\b(npm|pnpm|yarn)\s+publish\b|\btwine\s+upload\b|\buv\s+publish\b/i, "package publish"],
  [/task\.mjs\s+(waive|premortem\s+disposition)\b/i, "needs the user's explicit authorisation"],
];
const DENY_ALWAYS = [[/\bgh\s+pr\s+merge\b[^\n]*--admin/i, "admin-bypass merge defeats the merge gate"]];
const MUTATING_BASH =
  /(^|[;&|]\s*|\s)(git\s+(add|commit|apply|am|switch|checkout|merge|rebase|cherry-pick|stash|mv|rm)|rm|mv|cp|mkdir|touch|tee|sed\s+-i|npm\s+(i|install|uninstall|ci)|pnpm\s+(add|i|install|remove)|yarn\s+(add|install|remove)|pip3?\s+(install|uninstall)|uv\s+(add|remove|sync)|cargo\s+(add|install)|Set-Content|Add-Content|Out-File|New-Item|Move-Item|Copy-Item|Remove-Item)\b/i;
const REDIRECT = /(^|[^0-9&>])>>?\s*(?!&|\/dev\/null|NUL\b|\$null)[^\s&|]/;
const BROWSER_EXEC =
  /(^|[;&|(]\s*)(npx|bunx|pnpm\s+(dlx|add|exec|i|install)|yarn\s+(dlx|add)|npm\s+(i|install|exec|x)|pip3?\s+install|uv\s+(add|pip\s+install|run|tool)|uvx|poetry\s+add)\b[^;&|\n]*\b(playwright|puppeteer|cypress|selenium(-webdriver)?|webdriverio|chromedriver)\b|(^|[;&|(]\s*)(playwright|cypress|puppeteer)\s+\w+/i;
const BROWSER_CODE = /(@playwright\/test|from\s+playwright|import\s+playwright|require\(['"](playwright|puppeteer|cypress|selenium-webdriver)|from\s+selenium|import\s+puppeteer|from\s+['"](playwright|puppeteer)['"])/i;
const MANIFESTS = /(^|[\\/])(package\.json|pyproject\.toml|requirements[^\\/]*\.txt|Pipfile)$/;

const readStdin = () => {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8") || "{}");
  } catch {
    return {};
  }
};
const emit = (o) => process.stdout.write(JSON.stringify(o));
const ctx = (name, text) => emit({ hookSpecificOutput: { hookEventName: name, additionalContext: text } });
const deny = (reason) => emit({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: reason } });
const ask = (reason) => emit({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "ask", permissionDecisionReason: reason } });

const TASK = (root) => `node "${path.join(root, ".claude", "synora", "task.mjs")}"`;
const rel = (root, p) => path.relative(root, path.resolve(root, p)).replace(/\\/g, "/");
const inside = (root, p) => { const r = path.relative(root, path.resolve(root, p)); return !r.startsWith("..") && !path.isAbsolute(r); };

function protocol(root, task) {
  const c = task.cls;
  const t = "T"; // alias defined once in the header: saves ~600 chars of injected context per task
  const head = `[synora/prompt-master] task ${task.id} phase=${task.phase} | ${c.category} complexity=${c.complexity} risk=${c.risk}${c.ui ? " ui" : ""}${c.grill ? " grill" : ""}\nT = ${TASK(root)}`;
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
    c.ui ? "UI change: the `ui` gate is required — verify with Vercel agent-browser only (skill synora-ui-test)." : "",
    c.risk === "high" ? "HIGH risk wording detected: name the risky action in the preview and get explicit approval before doing it." : "",
  ].filter(Boolean).join("\n");
}

function sessionStart(input, root) {
  fs.mkdirSync(stateDir(root), { recursive: true });
  fs.writeFileSync(path.join(stateDir(root), "session.json"), JSON.stringify({ model: input.model || "", ts: now() }));
  const notes = ["[synora] workflow hooks active (Prompt Master, gates, model routing)."];
  if (input.model && !/opus/i.test(input.model))
    notes.push(`WARNING: orchestrator should run Opus but session model is '${input.model}'. Run /model opus (opusplan only uses Opus in plan mode).`);
  const t = loadTask(root);
  if (t && t.phase !== "completed") notes.push(`Resume: task ${t.id} phase=${t.phase}${t.awaiting ? " awaiting user" : ""}.`);
  ctx("SessionStart", notes.join(" "));
}

function userPrompt(input, root) {
  const prompt = input.prompt || "";
  if (!prompt.trim() || isSlashCommand(prompt)) return;
  const cur = loadTask(root);
  if (isContinuation(prompt, cur)) {
    if (cur.awaiting === "user") {
      cur.awaiting = null;
      saveTask(root, cur);
      return ctx("UserPromptSubmit", `[synora/prompt-master] user answered the open question(s) of task ${cur.id} (phase=${cur.phase}). Fold the answer into the preview if it changes scope, then continue the lifecycle.`);
    }
    return;
  }
  const task = newTask(root, prompt, classify(prompt));
  ctx("UserPromptSubmit", protocol(root, task));
}

function shellText(ti) {
  return String(ti.command || "");
}

function ghIdentity(root, cfg, command) {
  const want = cfg.requiredGithubAccount;
  if (!want || !/\b(git\s+push|gh\s+)/i.test(command)) return null;
  const cache = path.join(stateDir(root), "gh-identity.json");
  try {
    const c = JSON.parse(fs.readFileSync(cache, "utf8"));
    if (Date.now() - c.at < 600_000 && c.want === want) return c.error || null;
  } catch {}
  let error = null;
  const gh = spawnSync("gh", ["api", "user", "--jq", ".login"], { encoding: "utf8", timeout: 15_000 });
  const login = (gh.stdout || "").trim();
  if (login.toLowerCase() !== want.toLowerCase()) error = `gh is authenticated as '${login || "unknown"}', required '${want}'`;
  if (!error && /\bgit\s+push\b/i.test(command)) {
    const url = (spawnSync("git", ["remote", "get-url", "--push", "origin"], { cwd: root, encoding: "utf8" }).stdout || "").trim();
    if (!new RegExp(`[:/]${want}/`, "i").test(url)) error = `origin '${url}' is not owned by '${want}'`;
    const host = (url.match(/^(?:ssh:\/\/)?git@([^:/]+)/) || [])[1];
    if (!error && host) {
      const ssh = spawnSync("ssh", ["-T", "-o", "BatchMode=yes", `git@${host}`], { encoding: "utf8", timeout: 20_000 });
      const who = (`${ssh.stdout}${ssh.stderr}`.match(/Hi ([^!\s]+)!/) || [])[1];
      if (!who || who.toLowerCase() !== want.toLowerCase()) error = `ssh identity for '${host}' is '${who || "unknown"}', required '${want}'`;
    }
  }
  try {
    fs.writeFileSync(cache, JSON.stringify({ at: Date.now(), want, error }));
  } catch {}
  return error;
}

function rtkRewrite(command) {
  if (process.env.SYNORA_RTK === "0" || /task\.mjs|agent-browser|<<|^\s*rtk\s/.test(command)) return null;
  const r = spawnSync("rtk", ["rewrite", command], { encoding: "utf8", timeout: 5_000 });
  const next = (r.stdout || "").trim();
  // rtk exit codes (verified on 0.42.4): 0 = rewrite, 3 = rewrite but defer to the user's permission
  // rules, 1 = no equivalent, 2 = deny rule. Both 0 and 3 are safe here: we never pre-approve.
  return (r.status === 0 || r.status === 3) && next && next !== command ? next : null;
}

function preToolUse(input, root) {
  const tool = input.tool_name;
  const ti = input.tool_input || {};
  const cfg = loadConfig(root);
  const task = loadTask(root);
  const isShell = tool === "Bash" || tool === "PowerShell";

  // 1. Vercel agent-browser is the only sanctioned UI test tool.
  if (!cfg.legacyBrowserFrameworks) {
    if (isShell && BROWSER_EXEC.test(shellText(ti)))
      return deny("Synora policy: UI/browser tests use Vercel agent-browser only (no Playwright/Puppeteer/Cypress/Selenium, no silent fallback). If agent-browser cannot do this, report the limitation and create a Manual Test doc: task.mjs manual-test.");
    if (MUTATING_TOOLS.has(tool)) {
      const file = String(ti.file_path || ti.notebook_path || "");
      const body = String(ti.content ?? ti.new_string ?? ti.new_source ?? "");
      const edits = Array.isArray(ti.edits) ? ti.edits.map((e) => e.new_string).join("\n") : "";
      if (MANIFESTS.test(file) && LEGACY_BROWSER.test(body + edits))
        return deny("Synora policy: do not add Playwright/Puppeteer/Cypress/Selenium dependencies; use Vercel agent-browser for UI tests.");
      if (tool === "Write" && !fs.existsSync(path.resolve(root, file)) && BROWSER_CODE.test(body))
        return deny("Synora policy: new browser-automation code must use Vercel agent-browser, not Playwright/Puppeteer/Cypress/Selenium.");
    }
  }

  // 2. Prompt Master execution gate.
  if (task && task.phase !== "completed" && !["executing", "validating"].includes(task.phase)) {
    const file = String(ti.file_path || ti.notebook_path || "");
    const exempt = file && (!inside(root, file) || rel(root, file).startsWith(".claude/state/"));
    let blocked = MUTATING_TOOLS.has(tool) && !exempt;
    if (isShell) {
      const cmd = shellText(ti).replace(/\d?>&\d|\d?>\s*(\/dev\/null|NUL)\b/gi, "");
      blocked = !/task\.mjs|agent-browser/.test(cmd) && (MUTATING_BASH.test(cmd) || REDIRECT.test(cmd));
    }
    if (blocked)
      return deny(`Prompt Master gate: phase=${task.phase}. No edits/mutating shell until the lifecycle reaches 'executing'. Next: ${TASK(root)} status (trivial -> advance executing --light; else investigate -> refine -> preview).`);
  }

  // 3. Model routing for subagents.
  if (tool === "Agent" || tool === "Task") {
    const sub = ti.subagent_type || "general-purpose";
    let sessionModel = "";
    try {
      sessionModel = JSON.parse(fs.readFileSync(path.join(stateDir(root), "session.json"), "utf8")).model || "";
    } catch {}
    if (ti.model === "opus" && !OPUS_AGENTS.has(sub))
      return deny(`Model routing: Opus is reserved for architecture/root-cause/review (synora-architect, synora-reviewer). Use synora-implementer (sonnet) or synora-mechanic (haiku) for '${sub}' work.`);
    if (sub === "general-purpose" && !ti.model && /opus/i.test(sessionModel))
      return deny("Model routing: general-purpose inherits Opus. Use a synora-* agent (explicit model) or pass model:'sonnet'|'haiku'.");
  }

  // 4. Destructive / remote-write actions need explicit user approval; identity must match.
  if (isShell) {
    const command = shellText(ti);
    for (const [re, why] of DENY_ALWAYS) if (re.test(command)) return deny(`Blocked: ${why}.`);
    const idErr = ghIdentity(root, cfg, command);
    if (idErr) return deny(`GitHub account guard: ${idErr}. Fix the connected account before any push/remote operation.`);
    for (const [re, why] of DESTRUCTIVE) if (re.test(command)) return ask(`Synora: ${why} — approve?`);
    // 5. RTK: compact terminal output (normal permission flow still applies to the rewritten command).
    if (tool === "Bash") {
      const next = rtkRewrite(command);
      if (next) return emit({ hookSpecificOutput: { hookEventName: "PreToolUse", updatedInput: { ...ti, command: next } } });
    }
  }
}

function postToolUse(input, root) {
  const task = loadTask(root);
  if (!task || !MUTATING_TOOLS.has(input.tool_name)) return;
  const file = String((input.tool_input || {}).file_path || (input.tool_input || {}).notebook_path || "");
  if (!file || !inside(root, file) || rel(root, file).startsWith(".claude/state/")) return;
  const r = rel(root, file);
  task.files = [...new Set([...(task.files || []), r])].slice(-300);
  task.lastMutationTs = now();
  saveTask(root, task);
}

function subagentStart() {
  ctx("SubagentStart", POLICY_DIGEST);
}

function subagentStop(input) {
  if (!WORKER_AGENTS.has(input.agent_type) || input.stop_hook_active) return;
  if (!/\bevidence\s*:/i.test(String(input.last_assistant_message || "")))
    emit({ decision: "block", reason: 'Synora policy: finish with an "Evidence:" block (commands run -> actual results), or "Evidence: none (read-only)". Report ESCALATE: <why> if blocked.' });
}

function stop(input, root) {
  const task = loadTask(root);
  if (!task || task.phase === "completed" || task.awaiting === "user") return;
  if (!(task.files || []).length) return; // nothing changed: plain answer, no gates owed
  const problems = task.phase === "executing" ? [`phase=executing: run \`${TASK(root)} gates\``] : verifyCompletion(root, task);
  if (!problems.length) return;
  if ((task.stopBlocks || 0) >= MAX_STOP_BLOCKS) {
    emit({ systemMessage: `Synora: task ${task.id} left INCOMPLETE — ${problems.length} unmet completion condition(s). Do not report success.` });
    return;
  }
  task.stopBlocks = (task.stopBlocks || 0) + 1;
  saveTask(root, task);
  emit({ decision: "block", reason: `Task not complete (evidence-based gates):\n- ${problems.join("\n- ")}\nResolve these (or ask the user) before finishing. Do not claim success without evidence.` });
}

const input = readStdin();
const root = projectDir(input);
try {
  const handlers = { SessionStart: sessionStart, UserPromptSubmit: userPrompt, PreToolUse: preToolUse, PostToolUse: postToolUse, SubagentStart: subagentStart, SubagentStop: subagentStop, Stop: stop };
  (handlers[EVENT] || (() => {}))(input, root);
} catch (err) {
  logError(root, err);
}
