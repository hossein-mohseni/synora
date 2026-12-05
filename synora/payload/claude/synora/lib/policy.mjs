// Static policy data + approval/identity helpers used by hook.mjs.
// DESTRUCTIVE / DENY / BROWSER lists only ever ADD friction (ask/deny); the allow side (what may run
// before `executing`) lives in shellpolicy.mjs and is an allow-list over parsed segments.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { stateDir } from "./state.mjs";
import { parseShell } from "./shellcmd.mjs";

export const WORKER_AGENTS = new Set(["synora-implementer", "synora-mechanic", "synora-ui-tester", "general-purpose"]);
export const OPUS_AGENTS = new Set(["synora-architect", "synora-reviewer"]);
export const MUTATING_TOOLS = new Set(["Edit", "Write", "MultiEdit", "NotebookEdit"]);
export const MAX_STOP_BLOCKS = 2;

export const POLICY_DIGEST = `[synora policy v1] You are a worker under an Opus orchestrator.
- Follow existing architecture/conventions. No new deps, no unrelated refactors, no silent public-API/contract changes. Respect security boundaries; no secrets in code/logs.
- Add/update tests for behaviour you change. Verify before reporting.
- Evidence, not assumptions: never claim a test passed unless you ran it and it passed. Your final message MUST end with "Evidence:" (command -> result), or "Evidence: none (read-only)".
- Escalate, don't gamble: architectural uncertainty, scope creep or cross-module risk => stop early, reply "ESCALATE: <why>".
- UI/browser tests: Vercel agent-browser ONLY (open -> snapshot -i -> @refs -> screenshot -> close). Never Playwright/Puppeteer/Cypress/Selenium; no silent fallback; if blocked, report the limit and request a Manual Test doc.
- Output style caveman ultra: terse, no preamble/recap, code/errors/commands exact. Method ponytail ultra: YAGNI, reuse before write, root cause not symptom, stdlib first, one runnable check.
- Context tools on demand only (semble / codebase-memory / graphify when cheaper than Read/rg; rtk for noisy shell output). No duplicate retrieval.
- Edits are gated by the Prompt Master phase; if blocked, tell the orchestrator.`;

export const DESTRUCTIVE = [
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
  // authorisation-bearing task.mjs commands: waivers, user dispositions, enforcement overrides
  [/task\.mjs\b[^\n]*\b(waive|override|premortem\s+disposition)\b/i, "needs the user's explicit authorisation"],
];
export const DENY_ALWAYS = [[/\bgh\s+pr\s+merge\b[^\n]*--admin/i, "admin-bypass merge defeats the merge gate"]];
export const BROWSER_EXEC =
  /(^|[;&|(]\s*)(npx|bunx|pnpm\s+(dlx|add|exec|i|install)|yarn\s+(dlx|add)|npm\s+(i|install|exec|x)|pip3?\s+install|uv\s+(add|pip\s+install|run|tool)|uvx|poetry\s+add)\b[^;&|\n]*\b(playwright|puppeteer|cypress|selenium(-webdriver)?|webdriverio|chromedriver)\b|(^|[;&|(]\s*)(playwright|cypress|puppeteer)\s+\w+/i;
export const BROWSER_CODE = /(@playwright\/test|from\s+playwright|import\s+playwright|require\(['"](playwright|puppeteer|cypress|selenium-webdriver)|from\s+selenium|import\s+puppeteer|from\s+['"](playwright|puppeteer)['"])/i;
export const MANIFESTS = /(^|[\\/])(package\.json|pyproject\.toml|requirements[^\\/]*\.txt|Pipfile)$/;

// Test a pattern against the raw command AND the quote-normalised argv ("g''it push" -> "git push").
export function matchesCommand(re, command, dialect = "posix") {
  if (re.test(command)) return true;
  const flat = parseShell(command, { dialect }).segments.map((s) => s.argv.join(" ")).join("\n");
  return flat !== command && re.test(flat);
}

export function ghIdentity(root, cfg, command) {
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

// rtk only compacts output; it is convenience, never enforcement, so it fails open. Only plain single commands.
export function rtkRewrite(command, analysis) {
  if (process.env.SYNORA_RTK === "0" || !analysis || !analysis.simple || analysis.sanctioned) return null;
  try {
    const r = spawnSync("rtk", ["rewrite", command], { encoding: "utf8", timeout: 5_000 });
    const next = (r.stdout || "").trim();
    // rtk exit codes (verified on 0.42.4): 0 = rewrite, 3 = rewrite but defer to the user's permission
    // rules, 1 = no equivalent, 2 = deny rule. Both 0 and 3 are safe here: we never pre-approve.
    return (r.status === 0 || r.status === 3) && next && next !== command ? next : null;
  } catch {
    return null;
  }
}
