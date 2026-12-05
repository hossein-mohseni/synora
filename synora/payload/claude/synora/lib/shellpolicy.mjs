// Allow-list classification of shell commands for the Prompt Master "no mutation before executing" gate.
// Verdicts: "readonly" (every segment approved), "mutating" (a segment is not approved / writes),
// "ambiguous" (cannot be analysed safely: substitution, subshell, heredoc, unterminated quote...).
// Only "readonly" passes before phase=executing. Nothing is exempt because a substring matches:
// an approved executable must be the actual argv[0] of its own segment, and EVERY segment is checked.
import path from "node:path";
import { parseShell, exeName, isBareName } from "./shellcmd.mjs";

const READONLY = new Set(["ls", "dir", "cat", "head", "tail", "wc", "rg", "grep", "egrep", "fgrep", "find", "tree", "stat", "file", "du", "df", "pwd", "echo", "printf", "true", "false", "test", "[", "which", "where", "type", "uname", "whoami", "id", "date", "printenv", "hostname", "sort", "uniq", "cut", "tr", "diff", "cmp", "jq", "cd", "realpath", "basename", "dirname", "nl", "tac", "rev", "column", "less", "more"]);
const PS_READONLY = new Set(["get-childitem", "get-content", "get-item", "get-itemproperty", "get-location", "get-command", "select-string", "test-path", "resolve-path", "measure-object", "select-object", "sort-object", "format-table", "format-list", "out-string", "write-output", "write-host", "get-date", "get-process", "get-filehash", "split-path", "join-path", "gci", "gc", "gl", "sls", "ls", "dir", "cat", "type", "pwd", "echo"]);
const GIT_READ = new Set(["status", "log", "diff", "show", "rev-parse", "rev-list", "ls-files", "ls-tree", "blame", "describe", "shortlog", "grep", "cat-file", "show-ref", "name-rev", "merge-base", "diff-tree", "count-objects", "whatchanged", "version", "check-ignore", "for-each-ref"]);
const BROWSER_SUBS = new Set(["open", "snapshot", "click", "dblclick", "fill", "type", "press", "hover", "focus", "scroll", "select", "check", "uncheck", "wait", "get", "is", "find", "close", "back", "forward", "reload", "screenshot", "console", "errors", "set", "eval", "skills"]);
// agent-browser commands that write state/files or install things: recognised so they are refused, never approved.
const BROWSER_OTHER = new Set(["read", "keyboard", "drag", "upload", "download", "pdf", "mouse", "network", "tab", "state", "connect", "record", "install", "upgrade", "diff", "scrollintoview"]);
// task.mjs subcommands that may run before executing. gate/gates/waive/override are deliberately absent.
const TASK_PRE = new Set(["status", "advance", "ask", "reclassify", "premortem", "manual-test", "report", "schedule", "route", "list", "adopt", "model", "doctor"]);
const TESTERS = new Set(["test", "ls", "list", "view", "outdated", "why", "info", "lint", "typecheck", "check"]);
const PKG = new Set(["npm", "pnpm", "yarn"]);
const posix = (p) => String(p).replace(/\\/g, "/");

export function taskScriptPath(root) {
  return path.join(root, ".claude", "synora", "task.mjs");
}
const samePath = (a, b) => {
  const x = path.resolve(a);
  const y = path.resolve(b);
  return process.platform === "win32" || process.platform === "darwin" ? x.toLowerCase() === y.toLowerCase() : x === y;
};

function findOk(argv) {
  return !argv.some((a) => /^-(delete|exec|execdir|ok|okdir|fprint|fprintf|fls)$/.test(a));
}

function gitOk(argv) {
  let i = 1;
  while (i < argv.length && argv[i].startsWith("-")) {
    if (argv[i] === "--no-pager") i++;
    else if (argv[i] === "-C" && argv[i + 1]) i += 2;
    else return false; // -c alias.x=... can run arbitrary commands
  }
  const sub = argv[i];
  const rest = argv.slice(i + 1);
  if (!sub) return false;
  if (GIT_READ.has(sub)) return !rest.includes("--output") && !rest.some((a) => a.startsWith("--output="));
  if (sub === "branch") return rest.every((a) => /^(--list|-l|-a|-r|-v|-vv|--show-current|--contains|--merged|--no-merged|--all)$/.test(a) || !a.startsWith("-"));
  if (sub === "tag") return rest.length === 0 || rest.every((a) => /^(-l|--list|-n\d*|--contains)$/.test(a));
  if (sub === "remote") return rest.length === 0 || ["-v", "show", "get-url"].includes(rest[0]);
  if (sub === "stash") return ["list", "show"].includes(rest[0]);
  if (sub === "config") return rest.some((a) => ["--get", "--get-all", "--list", "-l"].includes(a)) && !rest.some((a) => /^--(add|unset|replace-all|edit)/.test(a));
  if (sub === "worktree") return rest[0] === "list";
  return false;
}

function pkgOk(argv) {
  const sub = argv[1];
  if (TESTERS.has(sub)) return true;
  return sub === "run" && ["test", "lint", "typecheck", "check"].includes(argv[2]);
}

function pythonOk(argv) {
  if (argv.length === 2 && /^(-V|--version)$/.test(argv[1])) return true;
  const m = argv[1] === "-m" ? argv[2] : "";
  return ["unittest", "pytest"].includes(m);
}

// One segment -> {kind:"readonly"|"sanctioned"|"mutating", why}
export function classifySegment(seg, { root, dialect = "posix", screenshotDir = "screenshots" } = {}) {
  if (seg.argv.length === 0) return { kind: "readonly" };
  const real = seg.redirects.filter((r) => !/^(\/dev\/null|nul|\$null)$/i.test(r.target));
  if (real.length) return { kind: "mutating", why: `redirect (${real[0].op} ${real[0].target})` };
  const [head, ...rest] = seg.argv;
  const name = exeName(head);
  const ps = dialect === "powershell";

  // `node <project>/.claude/synora/task.mjs [--task id] <sub> ...` — script identity, not substring.
  if (name === "node" && rest.length) {
    const script = rest[0];
    if (/task\.mjs$/i.test(script)) {
      if (!samePath(path.resolve(root, script), taskScriptPath(root))) return { kind: "mutating", why: `node ${script}: not this project's task.mjs` };
      let k = 1;
      if (rest[k] === "--task" && rest[k + 1]) k += 2;
      // task: true = this IS the engine's own CLI (the sanctioned writer of state), just not pre-execution safe
      return TASK_PRE.has(rest[k]) ? { kind: "sanctioned" } : { kind: "mutating", task: true, why: `task.mjs ${rest[k] || ""}: not allowed before executing` };
    }
    if (rest.length === 1 && /^(-v|-V|--version)$/.test(rest[0])) return { kind: "readonly" };
    if (rest[0] === "--check") return { kind: "readonly" };
    return { kind: "mutating", why: `node ${script}: runs arbitrary code` };
  }
  // agent-browser: the bare executable name only (never `./x/agent-browser`, `my-agent-browser`...).
  if (head === "agent-browser") {
    // first argument that IS a command (skips `--session <name>` style flags and their values)
    const sub = rest.find((a) => BROWSER_SUBS.has(a) || BROWSER_OTHER.has(a));
    if (!sub || !BROWSER_SUBS.has(sub)) return { kind: "mutating", why: `agent-browser ${sub || rest.find((a) => !a.startsWith("-")) || ""}: subcommand not approved` };
    if (sub === "screenshot") {
      const out = rest.slice(rest.indexOf(sub) + 1).find((a) => !a.startsWith("-"));
      if (out) {
        const rel = posix(path.relative(root, path.resolve(root, out)));
        const outside = rel.startsWith("..") || path.isAbsolute(rel);
        if (!outside && !(rel === screenshotDir || rel.startsWith(screenshotDir + "/"))) return { kind: "mutating", why: `agent-browser screenshot writes ${out} outside ${screenshotDir}/` };
      }
    }
    return { kind: "sanctioned" };
  }
  if (isBareName(head) || ps) {
    const n = name;
    if (n === "git") return gitOk(seg.argv) ? { kind: "readonly" } : { kind: "mutating", why: `git ${rest[0] || ""}` };
    if (n === "find") return findOk(rest) ? { kind: "readonly" } : { kind: "mutating", why: "find with -delete/-exec" };
    if (n === "sort") return rest.some((a) => a === "-o" || a.startsWith("--output")) ? { kind: "mutating", why: "sort -o" } : { kind: "readonly" };
    if (n === "rg") return rest.some((a) => a.startsWith("--pre")) ? { kind: "mutating", why: "rg --pre runs commands" } : { kind: "readonly" };
    if (PKG.has(n)) return pkgOk(seg.argv) ? { kind: "readonly" } : { kind: "mutating", why: `${n} ${rest[0] || ""}` };
    if (n === "python" || n === "python3" || n === "py") return pythonOk(seg.argv) ? { kind: "readonly" } : { kind: "mutating", why: `${n} runs arbitrary code` };
    if (n === "pytest") return { kind: "readonly" };
    if (ps ? PS_READONLY.has(head.toLowerCase()) || PS_READONLY.has(n) : READONLY.has(n)) return { kind: "readonly" };
  }
  return { kind: "mutating", why: `'${head}' is not an approved read-only command` };
}

export function analyzeCommand(cmd, ctx) {
  const dialect = ctx.dialect || "posix";
  const { segments, flags } = parseShell(cmd, { dialect });
  const reasons = [];
  if (flags.size) reasons.push(`unanalysable construct: ${[...flags].join(", ")}`);
  let mutating = false;
  let sanctioned = false;
  const kinds = segments.map((s) => {
    const k = classifySegment(s, { ...ctx, dialect });
    if (k.kind === "mutating") {
      mutating = true;
      reasons.push(k.why);
    }
    if (k.kind === "sanctioned") sanctioned = true;
    return k;
  });
  // heredoc alone is data; but any other ambiguous flag makes the verdict ambiguous
  const hard = [...flags].filter((f) => f !== "expansion" && f !== "heredoc");
  const verdict = hard.length ? "ambiguous" : mutating ? "mutating" : "readonly";
  return { verdict, reasons, segments, kinds, sanctioned, simple: segments.length === 1 && flags.size === 0 };
}

// Paths inside the engine's own state must only be touched by task.mjs, never by arbitrary tools.
const STATE_RE = /\.claude[\\/]+state([\\/]|$)/i;
const CONFIG_RE = /\.claude[\\/]+(synora\.config\.json|settings(\.local)?\.json|synora[\\/])/i;
export function protectedTouch(analysis) {
  let state = null;
  let config = null;
  analysis.segments.forEach((seg, i) => {
    if (analysis.kinds[i].kind !== "mutating" || analysis.kinds[i].task) return;
    for (const t of [...seg.argv, ...seg.redirects.map((r) => r.target)]) {
      const flat = String(t);
      if (STATE_RE.test(flat) && !/preview-draft\.md/i.test(flat)) state = flat;
      else if (CONFIG_RE.test(flat)) config = flat;
    }
  });
  return { state, config };
}
export function protectedPath(root, file) {
  const rel = posix(path.relative(root, path.resolve(root, file)));
  if (rel.startsWith("..")) return null;
  if (/^\.claude\/state(\/|$)/.test(rel) && rel !== ".claude/state/preview-draft.md") return "state";
  if (/^\.claude\/(synora\.config\.json|settings(\.local)?\.json|synora\/)/.test(rel)) return "config";
  return null;
}
