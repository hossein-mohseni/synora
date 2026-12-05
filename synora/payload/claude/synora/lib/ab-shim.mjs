#!/usr/bin/env node
// agent-browser recording shim. The `ui` gate puts a launcher for this file first on PATH, so any script
// that calls `agent-browser` goes through here. It runs the REAL binary, passes through stdout/stderr/exit
// code unchanged, and appends one structured record per invocation to $SYNORA_UI_LOG.
// A script that merely mentions "agent-browser" (comment, string, filename) produces no records.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import os from "node:os";
import { spawnSync } from "node:child_process";

const log = process.env.SYNORA_UI_LOG;
const real = process.env.SYNORA_AB_REAL;
const runId = process.env.SYNORA_RUN_ID;
const taskId = process.env.SYNORA_TASK_ID;
const args = process.argv.slice(2);
if (!log || !real || !runId || !taskId) {
  console.error("synora ab-shim: not running under `task.mjs gate ui` (missing SYNORA_* env)");
  process.exit(127);
}

const winCmd = process.platform === "win32" && /\.(cmd|bat)$/i.test(real);
const quote = (a) => (/^[\w@%+=:,./\\-]+$/.test(a) ? a : `"${String(a).replace(/"/g, '\\"')}"`);
const start = Date.now();
// Temp files, not pipes: agent-browser starts a daemon that inherits the handles, so a pipe never reaches EOF.
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "synora-ab-"));
const outF = fs.openSync(path.join(tmp, "out"), "w");
const errF = fs.openSync(path.join(tmp, "err"), "w");
const opts = { stdio: ["inherit", outF, errF], cwd: process.cwd(), env: { ...process.env, PATH: stripShim(process.env.PATH) } };
const r = winCmd ? spawnSync([quote(real), ...args.map(quote)].join(" "), { ...opts, shell: true }) : spawnSync(real, args, opts);
fs.closeSync(outF);
fs.closeSync(errF);
const stdout = fs.readFileSync(path.join(tmp, "out"), "utf8");
const stderr = fs.readFileSync(path.join(tmp, "err"), "utf8");
try {
  fs.rmSync(tmp, { recursive: true, force: true }); // a daemon may still hold the handles on Windows; leaking a temp dir is fine
} catch {}
const exit = r.status === null ? 124 : r.status;
process.stdout.write(stdout);
process.stderr.write(stderr);

function stripShim(p) {
  const shim = path.resolve(process.env.SYNORA_AB_SHIM_DIR || "");
  return String(p || "").split(path.delimiter).filter((d) => path.resolve(d) !== shim).join(path.delimiter);
}

const KNOWN = new Set("open read click dblclick type fill press keyboard hover focus check uncheck select drag upload download scroll scrollintoview wait screenshot pdf snapshot eval connect close back forward reload get is find mouse set network tab console errors diff record state skills install upgrade".split(" "));
const rec = { runId, taskId, argv: args, cmd: args.find((a) => KNOWN.has(a)) || args.find((a) => !a.startsWith("-")) || "", cwd: process.cwd(), start: new Date(start).toISOString(), end: new Date().toISOString(), exit, out: stdout.slice(-400), err: stderr.slice(-400) };
if (rec.cmd === "screenshot" && exit === 0) {
  const after = args.slice(args.indexOf("screenshot") + 1).filter((a) => !a.startsWith("-"));
  let p = after[after.length - 1];
  if (!p || !/\.(png|jpe?g|webp)$/i.test(p)) p = (stdout.match(/([^\s"']+\.(?:png|jpe?g|webp))/i) || [])[1];
  if (p) {
    const abs = path.resolve(process.cwd(), p);
    try {
      const st = fs.statSync(abs);
      rec.screenshot = { path: abs, bytes: st.size, sha256: crypto.createHash("sha256").update(fs.readFileSync(abs)).digest("hex"), mtimeMs: Math.floor(st.mtimeMs) };
    } catch {
      rec.screenshot = { path: abs, missing: true };
    }
  }
}
try {
  fs.appendFileSync(log, JSON.stringify(rec) + "\n");
} catch (e) {
  console.error(`synora ab-shim: cannot record invocation (${e.message})`);
  process.exit(126);
}
process.exit(exit);
