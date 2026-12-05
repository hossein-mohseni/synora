#!/usr/bin/env node
// CI merge guard (strict_manual). Thin I/O wrapper around lib/mergeguard.mjs.
//   node guard.mjs [projectRoot] [--base <dir>] [--policy <file>] [--context <file>] [--wait <seconds>]
// projectRoot : PR head checkout (data: .synora/**).   --base : base-branch checkout (anti-tamper comparison).
// --policy    : {approvers[], requiredChecks[]}, taken from the BASE branch so a PR cannot add itself as approver
//               or remove a required check.
// --context   : {headSha, reviews[], runs[]} for offline runs/tests; otherwise read from the GitHub API
//               (GITHUB_EVENT_PATH + GITHUB_TOKEN), which is also what is used whenever GITHUB_ACTIONS=true.
// --wait      : keep polling this many seconds while required CI checks are still running (the guard starts in parallel with CI).
import fs from "node:fs";
import path from "node:path";
import { loadConfig } from "./lib/quality.mjs";
import { evaluate } from "./lib/mergeguard.mjs";

const argv = process.argv.slice(2);
const opt = (name) => {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] : undefined;
};
const positional = argv.filter((a, i) => !a.startsWith("--") && !(i > 0 && argv[i - 1].startsWith("--")));
const root = path.resolve(positional[0] || process.cwd());
const baseRoot = opt("base") ? path.resolve(opt("base")) : null;
const cfg = loadConfig(root);

function docs(r, dir, ext) {
  try {
    return fs.readdirSync(path.join(r, dir)).filter((f) => ext.some((e) => f.endsWith(e))).map((f) => ({ file: path.posix.join(dir.replace(/\\/g, "/"), f), text: fs.readFileSync(path.join(r, dir, f), "utf8") }));
  } catch {
    return [];
  }
}
// Prefer the JSON record; a legacy .md is only read when no .json twin exists.
function premortems(r) {
  const all = docs(r, cfg.qualityDir, [".json", ".md"]).filter((d) => d.file.includes("premortem-"));
  const jsonBases = new Set(all.filter((d) => d.file.endsWith(".json")).map((d) => d.file.slice(0, -5)));
  return all.filter((d) => d.file.endsWith(".json") || !jsonBases.has(d.file.slice(0, -3)));
}
const load = (r) => ({ manual: docs(r, cfg.manualTestDir, [".md"]), premortem: premortems(r), incomplete: docs(r, cfg.qualityDir, [".md"]).filter((d) => d.file.includes("incomplete-")) });

function readJson(p, fallback) {
  try {
    return JSON.parse(fs.readFileSync(p, "utf8"));
  } catch {
    return fallback;
  }
}

async function paged(url, headers, key) {
  const items = [];
  for (let page = 1; page <= 10; page++) {
    const res = await fetch(`${url}${url.includes("?") ? "&" : "?"}per_page=100&page=${page}`, { headers });
    if (!res.ok) throw new Error(`GitHub API ${res.status} for ${url.replace(/\?.*/, "")}`);
    const body = await res.json();
    const batch = key ? body[key] : body;
    items.push(...batch);
    if (batch.length < 100) break;
  }
  return items;
}

async function githubContext() {
  const ev = readJson(process.env.GITHUB_EVENT_PATH || "", null);
  const pr = ev && ev.pull_request;
  const token = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
  if (!pr || !token) return { error: "not running on a pull_request with a token: cannot read reviews or CI results" };
  const api = process.env.GITHUB_API_URL || "https://api.github.com";
  const repo = `${api}/repos/${process.env.GITHUB_REPOSITORY}`;
  const headers = { authorization: `Bearer ${token}`, accept: "application/vnd.github+json" };
  try {
    // current head from the API, not the (possibly older) event payload: approvals and CI are bound to THIS commit
    const cur = await (await fetch(`${repo}/pulls/${pr.number}`, { headers })).json();
    const headSha = cur?.head?.sha || pr.head.sha;
    const reviews = await paged(`${repo}/pulls/${pr.number}/reviews`, headers);
    const runs = await paged(`${repo}/commits/${headSha}/check-runs?filter=latest`, headers, "check_runs");
    return { headSha, reviews, runs };
  } catch (e) {
    return { error: e.message };
  }
}

const policy = readJson(opt("policy") || path.join(root, ".github", "synora-approvers.json"), {});
const required = policy.requiredChecks || [];
const input = { ...load(root), base: baseRoot ? load(baseRoot) : null, approvers: policy.approvers || [] };
const useContext = !!opt("context") || process.env.GITHUB_ACTIONS === "true";
const deadline = Date.now() + Number(opt("wait") || 0) * 1000;

let result;
for (;;) {
  const ctx = opt("context") ? readJson(opt("context"), { error: "context file unreadable" }) : useContext ? await githubContext() : {};
  result = evaluate({ ...input, headSha: ctx.headSha, reviews: ctx.reviews, checks: useContext ? { required, runs: ctx.runs } : null });
  if (ctx.error) result.problems.push(ctx.error);
  if (!result.pending.length || ctx.error || opt("context") || Date.now() >= deadline) break;
  console.log(`merge-guard: waiting for CI: ${result.pending.join(", ")}`);
  await new Promise((r) => setTimeout(r, 15_000));
}

for (const n of result.notes) console.log(`merge-guard: note: ${n}`);
if (result.problems.length) {
  console.error("merge-guard: BLOCKED\n" + result.problems.map((p) => "  - " + p).join("\n"));
  process.exit(1);
}
console.log("merge-guard: ok");
