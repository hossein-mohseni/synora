// Task state, evidence log and pre-mortem store. Single active task per project.
// ponytail: one shared task.json per project — concurrent Claude sessions in the same
// checkout share it; upgrade path = key the directory by session_id.
import fs from "node:fs";
import path from "node:path";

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

export function projectDir(input = {}) {
  return process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();
}
export const stateDir = (root) => path.join(root, ".claude", "state");
const file = (root, name) => path.join(stateDir(root), name);
const now = () => new Date().toISOString();

function readJson(p, fallback) {
  try {
    return JSON.parse(fs.readFileSync(p, "utf8"));
  } catch {
    return fallback;
  }
}
function writeJson(p, data) {
  fs.mkdirSync(path.dirname(p), { recursive: true });
  const tmp = `${p}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2) + "\n");
  fs.renameSync(tmp, p);
}

export const loadTask = (root) => readJson(file(root, "task.json"), null);
export function saveTask(root, task) {
  writeJson(file(root, "task.json"), task);
  return task;
}
export function setPhase(root, task, phase, note = "") {
  task.phase = phase;
  task.log = [...(task.log || []), { phase, ts: now(), note }].slice(-40);
  return saveTask(root, task);
}
export function newTask(root, prompt, cls) {
  const old = loadTask(root);
  const task = {
    id: `t${Date.now().toString(36)}`,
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
    previousTask: old ? { id: old.id, phase: old.phase } : null,
    log: [{ phase: "received", ts: now() }, { phase: "classified", ts: now() }],
  };
  // fresh task => fresh evidence + pre-mortem (old ones archived by overwrite; committed records live in .synora/)
  for (const f of ["evidence.jsonl", "premortem.json", "preview.md"]) fs.rmSync(file(root, f), { force: true });
  return saveTask(root, task);
}

export function appendEvidence(root, entry) {
  fs.mkdirSync(stateDir(root), { recursive: true });
  fs.appendFileSync(file(root, "evidence.jsonl"), JSON.stringify({ ts: now(), ...entry }) + "\n");
}
export function readEvidence(root) {
  try {
    return fs.readFileSync(file(root, "evidence.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
  } catch {
    return [];
  }
}

export const loadPremortem = (root) => readJson(file(root, "premortem.json"), { findings: [], finalized: false });
export const savePremortem = (root, pm) => writeJson(file(root, "premortem.json"), pm);

export function missingPreviewSections(text) {
  return PREVIEW_SECTIONS.filter(([, re]) => !re.test(text)).map(([name]) => name);
}
export const logError = (root, err) => {
  try {
    fs.mkdirSync(stateDir(root), { recursive: true });
    fs.appendFileSync(file(root, "hook-errors.log"), `[${now()}] ${err && err.stack ? err.stack : err}\n`);
  } catch {}
};
export { now };
