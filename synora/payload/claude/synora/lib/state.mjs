// Task-scoped state. Layout (all under <project>/.claude/state/):
//   sessions/<sid>.json       session -> task pointer + model diagnostics
//   tasks/<taskId>/           task.json, evidence.jsonl, premortem.json, preview.md, baseline.json,
//                             changes.jsonl, runs/<runId>.json, ui/<runId>/...
//   archive/<taskId>/         completed tasks moved out of the way (never deleted)
// A new task never touches another task's directory. Corrupt state THROWS (StateError): callers on
// enforcement paths fail closed instead of silently treating the project as "no task".
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

export const PHASES = ["received", "classified", "investigating", "refined", "previewed", "executing", "validating", "completed"];
export const PREVIEW_SECTIONS = [
  ["Interpretation", /^#{1,4}\s*interpretation/im],
  ["Refined prompt", /^#{1,4}\s*refined (execution )?prompt/im],
  ["Investigation findings", /^#{1,4}\s*(investigation )?findings/im],
  ["Plan", /^#{1,4}\s*(implementation )?(plan|steps)/im],
  ["Acceptance criteria", /^#{1,4}\s*acceptance criteria/im],
  ["Definition of Done", /^#{1,4}\s*definition of done/im],
  ["Verification", /^#{1,4}\s*(required )?verification/im],
  ["Assumptions & open questions", /^#{1,4}\s*assumptions/im],
];

export class StateError extends Error {}

export function projectDir(input = {}) {
  return process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();
}
export const now = () => new Date().toISOString();
export const stateDir = (root) => path.join(root, ".claude", "state");
// User-controlled (their shell env, not the agent's): lets a crashed hook fail open. Policy decisions still apply.
export const hookFailureAllowed = () => process.env.SYNORA_HOOK_FAILURE === "allow";

const ID_RE = /^t[a-z0-9-]{3,40}$/;
const SID_RE = /^[\w.-]{1,80}$/;
export const validTaskId = (id) => ID_RE.test(String(id));
export function sidOf(input = {}) {
  const s = String(input.session_id ?? "");
  if (!s) return "default";
  return SID_RE.test(s) ? s : `h${crypto.createHash("sha1").update(s).digest("hex").slice(0, 16)}`;
}

const tasksDir = (root) => path.join(stateDir(root), "tasks");
export const taskDir = (root, id) => {
  if (!validTaskId(id)) throw new StateError(`invalid task id '${id}'`);
  return path.join(tasksDir(root), id);
};
export const taskFile = (root, id, name) => path.join(taskDir(root, id), name);
const sessionFile = (root, sid) => path.join(stateDir(root), "sessions", `${sid}.json`);

function readJson(p, fallback, { strict = false } = {}) {
  let text;
  try {
    text = fs.readFileSync(p, "utf8");
  } catch {
    return fallback;
  }
  try {
    return JSON.parse(text);
  } catch (e) {
    if (strict) throw new StateError(`corrupt state file ${p}: ${e.message}`);
    return fallback;
  }
}
export function writeJson(p, data) {
  fs.mkdirSync(path.dirname(p), { recursive: true });
  const tmp = `${p}.${process.pid}.${crypto.randomBytes(3).toString("hex")}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2) + "\n");
  fs.renameSync(tmp, p);
}

// Cross-process lock around read-modify-write of one task (hook + task.mjs can race).
// ponytail: busy-wait on an exclusive-create lock file with a 10s stale break; upgrade path = proper-lockfile.
export function withLock(root, id, fn) {
  const lock = path.join(taskDir(root, id), ".lock");
  fs.mkdirSync(path.dirname(lock), { recursive: true });
  const deadline = Date.now() + 10_000;
  for (;;) {
    try {
      fs.closeSync(fs.openSync(lock, "wx"));
      break;
    } catch (e) {
      if (e.code !== "EEXIST") throw e;
      try {
        if (Date.now() - fs.statSync(lock).mtimeMs > 10_000) fs.rmSync(lock, { force: true });
      } catch {}
      if (Date.now() > deadline) throw new StateError(`task ${id} is locked by another process (${lock})`);
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 25);
    }
  }
  const release = () => fs.rmSync(lock, { force: true });
  process.on("exit", release); // a process.exit() inside fn must not leave the lock behind
  try {
    return fn();
  } finally {
    process.off("exit", release);
    release();
  }
}

// ---- validation --------------------------------------------------------------------------
function checkTask(t, where) {
  if (!t || typeof t !== "object" || !validTaskId(t.id) || !PHASES.includes(t.phase) || !t.cls || typeof t.cls !== "object")
    throw new StateError(`invalid task state ${where}`);
  return t;
}

// ---- legacy (v4.2.0 shared state) migration: COPY, never delete -----------------------------
export function migrateLegacy(root) {
  const dir = stateDir(root);
  const legacy = path.join(dir, "task.json");
  const marker = path.join(dir, "migrated.json");
  if (!fs.existsSync(legacy) || fs.existsSync(marker)) return null;
  const old = readJson(legacy, null, { strict: true });
  if (!old || !old.id) return null;
  let id = old.id;
  if (!validTaskId(id)) id = `tlegacy-${crypto.randomBytes(3).toString("hex")}`;
  const dest = taskDir(root, id);
  if (!fs.existsSync(dest)) {
    fs.mkdirSync(dest, { recursive: true });
    for (const f of ["evidence.jsonl", "premortem.json", "preview.md"]) {
      try {
        fs.copyFileSync(path.join(dir, f), path.join(dest, f));
      } catch {}
    }
    const t = { ...old, id, session: "default", migratedFrom: "shared-state", log: [...(old.log || []), { phase: old.phase, ts: now(), note: "migrated from shared state (originals left in place)" }].slice(-40) };
    writeJson(path.join(dest, "task.json"), t);
    if (t.phase !== "completed" && !fs.existsSync(sessionFile(root, "default"))) bindSession(root, "default", id);
  }
  writeJson(marker, { from: "shared-state", taskId: id, ts: now(), note: "legacy files were copied, not removed; they are ignored from now on" });
  return id;
}

// ---- tasks -------------------------------------------------------------------------------
export function loadTaskById(root, id) {
  migrateLegacy(root);
  const p = taskFile(root, id, "task.json");
  if (!fs.existsSync(p)) return null;
  return checkTask(readJson(p, null, { strict: true }), p);
}
export function saveTask(root, task) {
  checkTask(task, "(save)");
  writeJson(taskFile(root, task.id, "task.json"), task);
  return task;
}
export function listTasks(root) {
  migrateLegacy(root);
  let ids = [];
  try {
    ids = fs.readdirSync(tasksDir(root)).filter(validTaskId);
  } catch {}
  return ids.map((id) => loadTaskById(root, id)).filter(Boolean).sort((a, b) => String(a.created).localeCompare(String(b.created)));
}
export const isActive = (t) => !!t && t.phase !== "completed" && !t.superseded;

export function bindSession(root, sid, taskId, extra = {}) {
  const cur = readJson(sessionFile(root, sid), {});
  writeJson(sessionFile(root, sid), { ...cur, ...extra, taskId, updated: now() });
}
export const loadSession = (root, sid) => readJson(sessionFile(root, sid), {});
export const saveSessionInfo = (root, sid, info) => writeJson(sessionFile(root, sid), { ...loadSession(root, sid), ...info, updated: now() });

// Hook path: the session's own task. CLI path: --task / SYNORA_TASK, else the single active task.
export function resolveTask(root, { sid, taskId } = {}) {
  migrateLegacy(root);
  taskId = taskId || process.env.SYNORA_TASK;
  if (taskId) {
    const t = loadTaskById(root, taskId);
    if (!t) throw new StateError(`no such task '${taskId}' (list: task.mjs list)`);
    return t;
  }
  if (sid) {
    const id = loadSession(root, sid).taskId;
    return id && validTaskId(id) ? loadTaskById(root, id) : null;
  }
  const active = listTasks(root).filter(isActive);
  if (active.length > 1)
    throw new StateError(`${active.length} active tasks (${active.map((t) => t.id).join(", ")}): pass --task <id>`);
  return active[0] || null;
}

export function newTask(root, prompt, cls, { sid = "default", baseline = null } = {}) {
  migrateLegacy(root);
  const prevId = loadSession(root, sid).taskId;
  const prev = prevId && validTaskId(prevId) ? loadTaskById(root, prevId) : null;
  const id = `t${Date.now().toString(36)}-${crypto.randomBytes(3).toString("hex")}`;
  const task = {
    id,
    session: sid,
    created: now(),
    prompt: String(prompt).slice(0, 400),
    phase: "classified",
    cls,
    awaiting: null,
    questions: [],
    files: [],
    lastMutationTs: null,
    stopBlocks: 0,
    waived: [],
    overrides: [],
    previousTask: prev ? { id: prev.id, phase: prev.phase } : null,
    log: [{ phase: "received", ts: now() }, { phase: "classified", ts: now() }],
  };
  fs.mkdirSync(taskDir(root, id), { recursive: true });
  if (baseline) writeJson(taskFile(root, id, "baseline.json"), baseline);
  saveTask(root, task);
  // An unfinished predecessor is kept intact (evidence and all) and merely marked superseded: auditable, resumable.
  if (prev && isActive(prev))
    withLock(root, prev.id, () => saveTask(root, { ...loadTaskById(root, prev.id), superseded: { by: id, ts: now() } }));
  bindSession(root, sid, id);
  return task;
}

// Locked read-modify-write of one task; returns the saved task. Use for any update that can race a hook.
export function updateTask(root, id, fn) {
  return withLock(root, id, () => {
    const t = loadTaskById(root, id);
    if (!t) throw new StateError(`no such task '${id}'`);
    fn(t);
    return saveTask(root, t);
  });
}

export function setPhase(root, task, phase, note = "") {
  const saved = updateTask(root, task.id, (t) => {
    t.phase = phase;
    t.log = [...(t.log || []), { phase, ts: now(), note }].slice(-40);
  });
  task.phase = saved.phase;
  return saved;
}
export function addLog(task, note) {
  task.log = [...(task.log || []), { phase: task.phase, ts: now(), note }].slice(-40);
}

// Move completed tasks beyond the newest `keep` into archive/. Nothing is ever deleted.
export function archiveCompleted(root, keep = 20) {
  const done = listTasks(root).filter((t) => t.phase === "completed");
  const moved = [];
  for (const t of done.slice(0, Math.max(0, done.length - keep))) {
    const dest = path.join(stateDir(root), "archive", t.id);
    if (fs.existsSync(dest)) continue;
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.renameSync(taskDir(root, t.id), dest);
    moved.push(t.id);
  }
  return moved;
}

// ---- evidence / premortem (task-scoped) ----------------------------------------------------
export function appendEvidence(root, taskId, entry) {
  fs.mkdirSync(taskDir(root, taskId), { recursive: true });
  fs.appendFileSync(taskFile(root, taskId, "evidence.jsonl"), JSON.stringify({ ts: now(), ...entry, taskId }) + "\n");
}
export function readEvidence(root, taskId) {
  let text = "";
  try {
    text = fs.readFileSync(taskFile(root, taskId, "evidence.jsonl"), "utf8");
  } catch {
    return [];
  }
  const out = [];
  for (const line of text.split("\n").filter(Boolean)) {
    try {
      const e = JSON.parse(line);
      if (e && e.taskId === taskId) out.push(e); // evidence pasted from another task is ignored
    } catch {} // a torn/corrupt line can never count as evidence
  }
  return out;
}
export const loadPremortem = (root, taskId) => readJson(taskFile(root, taskId, "premortem.json"), { findings: [], finalized: false }, { strict: true });
export const savePremortem = (root, taskId, pm) => writeJson(taskFile(root, taskId, "premortem.json"), pm);
// Locked read-modify-write (concurrent `premortem add` calls must not lose findings). fn returns null => nothing saved.
export const updatePremortem = (root, taskId, fn) =>
  withLock(root, taskId, () => {
    const pm = loadPremortem(root, taskId);
    const res = fn(pm);
    if (res !== null) savePremortem(root, taskId, pm);
    return res;
  });

export function missingPreviewSections(text) {
  return PREVIEW_SECTIONS.filter(([, re]) => !re.test(text)).map(([name]) => name);
}

// ---- degraded marker + overrides -----------------------------------------------------------
const degradedFile = (root, sid) => path.join(stateDir(root), "sessions", `${sid}.degraded.json`);
export const setDegraded = (root, sid, reason) => writeJson(degradedFile(root, sid), { reason: String(reason).slice(0, 500), ts: now() });
export const getDegraded = (root, sid) => readJson(degradedFile(root, sid), null);
export const clearDegraded = (root, sid) => fs.rmSync(degradedFile(root, sid), { force: true });
export const hasOverride = (task, kind) => !!task && (task.overrides || []).some((o) => o.kind === kind);

export const logError = (root, err) => {
  try {
    fs.mkdirSync(stateDir(root), { recursive: true });
    fs.appendFileSync(path.join(stateDir(root), "hook-errors.log"), `[${now()}] ${err && err.stack ? err.stack : err}\n`);
  } catch {}
};
