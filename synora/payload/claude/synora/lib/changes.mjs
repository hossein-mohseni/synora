// Tool-independent change detection. A baseline is captured when a task starts; the diff against the
// current tree says what THIS task changed, whatever produced the change (Edit, Bash, Python, node, ...).
// Modes: "git" (working tree + HEAD movement), "fs" (hash walk, non-git projects), "unverifiable"
// (too large to walk: mutations cannot be proven absent, callers fail closed for mutating tasks).
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { spawnSync } from "node:child_process";
import { taskFile, writeJson, now } from "./state.mjs";

const NOISE = [".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".claude/state", ".ai-cache", "graphify-out", ".synora"];
const MAX_FILES = Number(process.env.SYNORA_MAX_FILES) || 20_000; // env override: tuning + tests
const HASH_FULL_BYTES = 2_000_000;
export const UI_FILE = /\.(css|scss|sass|less|styl|html?|vue|svelte|jsx|tsx|astro)$/i;
export const DOC_FILE = /\.(md|mdx|txt|rst)$/i;

const norm = (p) => p.replace(/\\/g, "/").replace(/^\.\//, "");
const isNoise = (rel, extra = []) => [...NOISE, ...extra].some((n) => rel === n || rel.startsWith(n + "/"));

function hashFile(abs) {
  try {
    const st = fs.statSync(abs);
    if (!st.isFile()) return null;
    if (st.size > HASH_FULL_BYTES) return `big:${st.size}:${Math.floor(st.mtimeMs)}`;
    return crypto.createHash("sha1").update(fs.readFileSync(abs)).digest("hex");
  } catch {
    return null;
  }
}

function git(root, args) {
  const r = spawnSync("git", args, { cwd: root, encoding: "buffer", timeout: 30_000, maxBuffer: 128 * 1024 * 1024 });
  return r.error || r.status !== 0 ? null : r.stdout;
}

// Parse `git status --porcelain=v1 -z` -> [{path, from?, code}]
export function parsePorcelainZ(buf) {
  const parts = buf.toString("utf8").split("\0");
  const out = [];
  for (let i = 0; i < parts.length; i++) {
    const rec = parts[i];
    if (rec.length < 4) continue;
    const xy = rec.slice(0, 2);
    const p = rec.slice(3);
    if (/[RC]/.test(xy)) {
      out.push({ path: p, from: parts[++i], xy });
    } else out.push({ path: p, xy });
  }
  return out;
}
const codeOf = (xy) => (xy === "??" ? "A" : /[RC]/.test(xy) ? "R" : xy.includes("D") ? "D" : xy.includes("A") ? "A" : "M");

function walk(root, dirRel, extra, files, budget) {
  let ents;
  try {
    ents = fs.readdirSync(path.join(root, dirRel), { withFileTypes: true });
  } catch {
    return;
  }
  for (const e of ents) {
    const rel = norm(path.posix.join(dirRel, e.name));
    if (isNoise(rel, extra)) continue;
    if (e.isDirectory()) walk(root, rel, extra, files, budget);
    else if (e.isFile()) {
      if (files.length >= budget.max) {
        budget.over = true;
        return;
      }
      files.push(rel);
    }
  }
}

export function snapshot(root, { ignore = [] } = {}) {
  const entries = {};
  const topBuf = git(root, ["rev-parse", "--show-toplevel"]);
  if (topBuf) {
    const top = topBuf.toString("utf8").trim();
    const st = git(root, ["status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."]);
    if (st) {
      const toRel = (p) => norm(path.relative(root, path.join(top, p)));
      const add = (rel, v) => {
        if (!rel.startsWith("..") && !isNoise(rel, ignore)) entries[rel] = v;
      };
      for (const e of parsePorcelainZ(st)) {
        const rel = toRel(e.path);
        const code = codeOf(e.xy);
        add(rel, { s: code, h: code === "D" ? "deleted" : hashFile(path.join(root, rel)) ?? "deleted", ...(e.from ? { from: toRel(e.from) } : {}) });
        if (e.from) add(toRel(e.from), { s: "D", h: "deleted" });
      }
      // Ignored-but-present files (build output, generated code): listed so they count as changes, but
      // flagged (ig) so they never churn the evidence fingerprint.
      const ign = git(root, ["ls-files", "-z", "-o", "-i", "--exclude-standard", "--directory", "--", "."]);
      if (ign) {
        const files = [];
        const budget = { max: 3000, over: false };
        for (const raw of ign.toString("utf8").split("\0").filter(Boolean)) {
          const rel = toRel(raw.replace(/\/$/, ""));
          if (rel.startsWith("..") || isNoise(rel, ignore)) continue;
          if (raw.endsWith("/")) walk(root, rel, ignore, files, budget);
          else files.push(rel);
        }
        for (const rel of files) if (!entries[rel]) entries[rel] = { s: "G", h: hashFile(path.join(root, rel)) ?? "deleted", ig: true };
      }
      const head = git(root, ["rev-parse", "--verify", "-q", "HEAD"]);
      return { mode: "git", head: head ? head.toString("utf8").trim() : null, top, entries, takenAt: now() };
    }
  }
  // Not a git repository (or git unusable): bounded hash walk.
  const files = [];
  const budget = { max: MAX_FILES, over: false };
  walk(root, "", ignore, files, budget);
  if (budget.over) return { mode: "unverifiable", head: null, entries: {}, takenAt: now(), reason: `more than ${MAX_FILES} files and no usable git` };
  for (const rel of files) entries[rel] = { s: "F", h: hashFile(path.join(root, rel)) ?? "deleted" };
  return { mode: "fs", head: null, entries, takenAt: now() };
}

// Files that differ from the baseline. Pre-existing dirty files with an identical hash are NOT the task's.
export function diff(base, cur, root) {
  const files = {};
  if (!base || base.mode === "unverifiable" || cur.mode === "unverifiable") return { files: [], verifiable: false };
  const bE = base.entries || {};
  const cE = cur.entries || {};
  if (base.mode === "git" && cur.mode === "git") {
    for (const p of new Set([...Object.keys(bE), ...Object.keys(cE)])) {
      const bh = bE[p]?.h ?? null;
      const ch = cE[p]?.h ?? null;
      if (bh !== ch) files[p] = { s: cE[p]?.s || "M", ...(cE[p]?.from ? { from: cE[p].from } : {}), ...(cE[p]?.ig ? { ig: true } : {}), h: ch };
    }
    if (base.head && cur.head && base.head !== cur.head) {
      const out = git(root, ["diff", "--name-status", "-z", "--no-renames", `${base.head}..${cur.head}`, "--", "."]);
      const parts = out ? out.toString("utf8").split("\0").filter(Boolean) : [];
      for (let i = 0; i + 1 < parts.length; i += 2) {
        const rel = norm(path.relative(root, path.join(cur.top, parts[i + 1])));
        if (!rel.startsWith("..") && !isNoise(rel) && !files[rel]) files[rel] = { s: parts[i][0] === "A" ? "A" : parts[i][0] === "D" ? "D" : "M", h: "committed", committed: true };
      }
    }
  } else {
    for (const p of new Set([...Object.keys(bE), ...Object.keys(cE)])) {
      const bh = bE[p]?.h ?? null;
      const ch = cE[p]?.h ?? null;
      if (bh !== ch) files[p] = { s: !bE[p] ? "A" : !cE[p] ? "D" : "M", h: ch };
    }
  }
  return { files: Object.entries(files).map(([path, v]) => ({ path, ...v })).sort((a, b) => a.path.localeCompare(b.path)), verifiable: true };
}

export const fingerprint = (files, skip = new Set()) =>
  crypto.createHash("sha1").update(files.filter((f) => !f.ig && !skip.has(f.path)).map((f) => `${f.path}\t${f.s}\t${f.h}`).join("\n")).digest("hex");

export function captureBaseline(root, taskId, ignore = []) {
  const snap = snapshot(root, { ignore });
  writeJson(taskFile(root, taskId, "baseline.json"), snap);
  return snap;
}
export function loadBaseline(root, taskId) {
  try {
    return JSON.parse(fs.readFileSync(taskFile(root, taskId, "baseline.json"), "utf8"));
  } catch {
    return null;
  }
}

// Recompute what the task changed; persist the detection (and its history) on the task. Mutates `task`.
export function refresh(root, task, { ignore = [] } = {}) {
  const base = loadBaseline(root, task.id);
  const cur = snapshot(root, { ignore });
  const d = base ? diff(base, cur, root) : { files: [], verifiable: false };
  const skip = new Set(task.gateOutputs || []);
  const fp = fingerprint(d.files, skip);
  const prev = task.changes;
  const mode = !base ? "no-baseline" : d.verifiable ? cur.mode : "unverifiable";
  task.changes = { mode, files: d.files, fingerprint: fp, detectedAt: now(), reason: cur.reason || (!base ? "task has no baseline (created before change detection)" : undefined) };
  if (!prev || prev.fingerprint !== fp) {
    if (prev || d.files.length) task.lastMutationTs = now();
    try {
      fs.appendFileSync(taskFile(root, task.id, "changes.jsonl"), JSON.stringify({ ts: now(), mode, fingerprint: fp, files: d.files }) + "\n");
    } catch {}
  }
  return task.changes;
}

// Union of tool-reported edits and detected changes (what the task is accountable for).
export function changedPaths(task) {
  return [...new Set([...(task.files || []), ...((task.changes && task.changes.files) || []).map((f) => f.path)])];
}
export const isUnverifiable = (task) => !!task.changes && (task.changes.mode === "unverifiable" || task.changes.mode === "no-baseline");
