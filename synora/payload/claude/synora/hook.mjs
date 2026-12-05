#!/usr/bin/env node
// Hook launcher: node hook.mjs <SessionStart|UserPromptSubmit|PreToolUse|PostToolUse|SubagentStart|SubagentStop|Stop>
// A hook that crashes at load time (syntax error, missing/corrupt lib file) exits non-zero, which Claude Code treats as a
// NON-blocking error, i.e. enforcement silently disappears. This file has no dependencies besides node: so a broken
// engine is turned into an explicit decision. Critical events (UserPromptSubmit, PreToolUse, Stop) fail closed; the
// rest fail open. The user (not the agent) can opt out with SYNORA_HOOK_FAILURE=allow in their own shell.
import fs from "node:fs";
import path from "node:path";

const EVENT = process.argv[2];
let raw = "";
try {
  raw = fs.readFileSync(0, "utf8");
} catch {}
globalThis.__SYNORA_STDIN = raw || "{}";

try {
  await import("./hook-main.mjs");
} catch (err) {
  const msg = String((err && err.message) || err).slice(0, 300);
  let input = {};
  try {
    input = JSON.parse(raw || "{}");
  } catch {}
  try {
    const dir = path.join(process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd(), ".claude", "state");
    fs.mkdirSync(dir, { recursive: true });
    fs.appendFileSync(path.join(dir, "hook-errors.log"), `[${new Date().toISOString()}] hook engine failed to load (${EVENT}): ${err && err.stack ? err.stack : err}\n`);
  } catch {}
  const recovery = "Recovery (needs the user): reinstall the payload (`synora upgrade`) or inspect .claude/state/hook-errors.log. The USER may export SYNORA_HOOK_FAILURE=allow in their shell to proceed; the agent must not.";
  if (process.env.SYNORA_HOOK_FAILURE !== "allow") {
    const out = (o) => process.stdout.write(JSON.stringify(o));
    if (EVENT === "PreToolUse")
      out({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: `Synora enforcement engine failed to load (fail-closed): ${msg}. ${recovery}` } });
    else if (EVENT === "Stop")
      out(input.stop_hook_active
        ? { systemMessage: `Synora: completion could NOT be verified (engine failed to load: ${msg}). Treat the task as unverified. ${recovery}` }
        : { decision: "block", reason: `Synora could not verify completion (engine failed to load: ${msg}). ${recovery}` });
    else if (EVENT === "UserPromptSubmit")
      out({ hookSpecificOutput: { hookEventName: "UserPromptSubmit", additionalContext: `[synora] ENFORCEMENT DEGRADED: the engine failed to load (${msg}). Edits and shell commands are blocked until it is repaired. ${recovery}` } });
  }
}
