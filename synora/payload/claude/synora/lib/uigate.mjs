// UI gate: proof that Vercel agent-browser was ACTUALLY executed for this task/run.
// Evidence = structured invocation records written by lib/ab-shim.mjs (on PATH only inside the gate run),
// never text found in a script, a filename, or a PNG on disk.
//
// Limit (documented): a process with shell access can forge any file on the same machine. This closes
// accidental and "just write a PNG / mention agent-browser" fabrication and binds evidence to task+run+commit
// state; it is not a defence against an agent that deliberately reimplements the recorder.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import { taskFile } from "./state.mjs";

const SHIM_JS = path.join(path.dirname(fileURLToPath(import.meta.url)), "ab-shim.mjs");
const INTERACT = new Set(["click", "dblclick", "fill", "type", "press", "select", "check", "uncheck", "hover", "drag", "upload", "scroll", "find"]);
const OBSERVE = new Set(["is", "get", "wait", "eval", "errors", "console", "diff"]);
const isWin = process.platform === "win32";

export const uiRequirements = (cfg) => ({
  requiredCommands: ["open", "snapshot"],
  requireAssertion: true,
  requireScreenshot: true,
  ...(cfg.ui || {}),
});

export function findRealAgentBrowser(shimDir) {
  const override = process.env.SYNORA_AGENT_BROWSER_BIN;
  if (override) return fs.existsSync(override) ? path.resolve(override) : null;
  const names = isWin ? ["agent-browser.exe", "agent-browser.cmd", "agent-browser"] : ["agent-browser"];
  for (const dir of String(process.env.PATH || "").split(path.delimiter)) {
    if (!dir || (shimDir && path.resolve(dir) === path.resolve(shimDir))) continue;
    for (const n of names) {
      const p = path.join(dir, n);
      try {
        if (fs.statSync(p).isFile()) return p;
      } catch {}
    }
  }
  return null;
}

// Prepare one run: unique id, per-task dir, launcher on PATH. Returns null `real` when agent-browser is unavailable.
export function startRun(root, task) {
  const runId = crypto.randomBytes(8).toString("hex");
  const dir = taskFile(root, task.id, path.join("ui", runId));
  const bin = path.join(dir, "bin");
  fs.mkdirSync(bin, { recursive: true });
  const real = findRealAgentBrowser(bin);
  const log = path.join(dir, "invocations.jsonl");
  fs.writeFileSync(log, "");
  if (isWin) fs.writeFileSync(path.join(bin, "agent-browser.cmd"), `@echo off\r\nnode "${SHIM_JS}" %*\r\nexit /b %errorlevel%\r\n`);
  else {
    const sh = path.join(bin, "agent-browser");
    fs.writeFileSync(sh, `#!/bin/sh\nexec node "${SHIM_JS}" "$@"\n`);
    fs.chmodSync(sh, 0o755);
  }
  return {
    runId,
    dir,
    log,
    real,
    startedMs: Date.now(),
    env: {
      PATH: `${bin}${path.delimiter}${process.env.PATH || ""}`,
      SYNORA_RUN_ID: runId,
      SYNORA_TASK_ID: task.id,
      SYNORA_UI_LOG: log,
      SYNORA_AB_REAL: real || "",
      SYNORA_AB_SHIM_DIR: bin,
    },
  };
}

export function readInvocations(logFile, runId, taskId) {
  let text = "";
  try {
    text = fs.readFileSync(logFile, "utf8");
  } catch {
    return [];
  }
  const out = [];
  for (const line of text.split("\n").filter(Boolean)) {
    try {
      const r = JSON.parse(line);
      if (r.runId === runId && r.taskId === taskId && Array.isArray(r.argv)) out.push(r);
    } catch {}
  }
  return out;
}

function imageInfo(buf) {
  if (buf.length > 24 && buf.slice(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) && buf.slice(12, 16).toString() === "IHDR") {
    const w = buf.readUInt32BE(16);
    const h = buf.readUInt32BE(20);
    return w > 0 && h > 0 ? { type: "png", w, h } : null;
  }
  if (buf.length > 4 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return { type: "jpeg" };
  if (buf.length > 12 && buf.slice(0, 4).toString() === "RIFF" && buf.slice(8, 12).toString() === "WEBP") return { type: "webp" };
  return null;
}

// Judge a finished run. `gateExit` is the exit status of the user's gate command.
export function verifyRun(root, task, run, cfg, { gateExit, expectShot, extraRequired = [] }) {
  const req = uiRequirements(cfg);
  const inv = readInvocations(run.log, run.runId, task.id);
  const problems = [];
  const ok = (cmd) => inv.filter((i) => i.cmd === cmd && i.exit === 0);
  if (!inv.length) problems.push("agent-browser was never invoked during this run (a script that only mentions it, or an unrelated PNG, is not evidence)");
  if (gateExit !== 0) problems.push(`gate command exited ${gateExit}`);
  for (const i of inv.filter((x) => x.exit !== 0 && x.cmd !== "close")) problems.push(`agent-browser ${i.argv.join(" ").slice(0, 80)} failed (exit ${i.exit})`);
  for (const c of [...req.requiredCommands, ...extraRequired]) if (inv.length && !ok(c).length) problems.push(`required page interaction not executed: agent-browser ${c}`);
  if (req.requireAssertion && inv.length && !inv.some((i) => i.exit === 0 && OBSERVE.has(i.cmd))) problems.push("no assertion/observable check executed (need at least one of: is, get, wait, eval, errors, console)");

  const shots = [];
  if (req.requireScreenshot || expectShot) {
    const want = expectShot ? path.resolve(root, expectShot) : null;
    for (const i of ok("screenshot")) {
      const s = i.screenshot;
      if (!s || s.missing) continue;
      if (want && path.resolve(s.path) !== want) continue;
      let buf;
      try {
        buf = fs.readFileSync(s.path);
      } catch {
        continue;
      }
      const sha = crypto.createHash("sha256").update(buf).digest("hex");
      const info = imageInfo(buf);
      if (!info) {
        problems.push(`screenshot ${s.path} is not a valid image`);
        continue;
      }
      if (sha !== s.sha256) {
        problems.push(`screenshot ${s.path} was modified after agent-browser captured it`);
        continue;
      }
      if (s.mtimeMs < run.startedMs - 1000) {
        problems.push(`screenshot ${s.path} predates this run`);
        continue;
      }
      const art = path.join(run.dir, `screenshot-${shots.length + 1}.${info.type === "jpeg" ? "jpg" : info.type}`);
      fs.copyFileSync(s.path, art);
      shots.push({ artifact: path.relative(root, art).replace(/\\/g, "/"), sha256: sha, bytes: buf.length, ...info, source: s.path });
    }
    if (!shots.length && !problems.some((p) => p.startsWith("screenshot"))) problems.push(want ? `no agent-browser screenshot of ${expectShot} was captured by this run` : "no screenshot was captured by an agent-browser invocation in this run");
  }
  return {
    problems,
    summary: { invocations: inv.length, commands: [...new Set(inv.map((i) => i.cmd))], failed: inv.filter((i) => i.exit !== 0).length, screenshots: shots },
  };
}

// Re-check a recorded ui evidence entry at completion time (task binding, run records, artifact integrity).
export function verifyUiEvidence(root, task, entry) {
  const problems = [];
  if (entry.taskId !== task.id) problems.push("ui evidence belongs to another task");
  if (!entry.runId) return ["ui evidence has no run id (not produced by the gate runner)"];
  const log = taskFile(root, task.id, path.join("ui", entry.runId, "invocations.jsonl"));
  const inv = readInvocations(log, entry.runId, task.id);
  if (!inv.length) problems.push(`ui run ${entry.runId}: no agent-browser invocation records`);
  for (const s of (entry.ui && entry.ui.screenshots) || []) {
    try {
      const sha = crypto.createHash("sha256").update(fs.readFileSync(path.join(root, s.artifact))).digest("hex");
      if (sha !== s.sha256) problems.push(`screenshot artifact ${s.artifact} was altered`);
    } catch {
      problems.push(`screenshot artifact ${s.artifact} is missing`);
    }
  }
  if (!((entry.ui && entry.ui.screenshots) || []).length && uiNeedsShot(entry)) problems.push("ui evidence has no screenshot");
  return problems;
}
const uiNeedsShot = (entry) => entry.requireScreenshot !== false;
