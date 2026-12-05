#!/usr/bin/env node
// CI merge guard. Exit 1 while a required manual test is not APPROVED or a pre-mortem record has
// open Critical/High findings. Usage: node guard.mjs [projectRoot]
import fs from "node:fs";
import path from "node:path";
import { loadConfig } from "./lib/quality.mjs";

const root = path.resolve(process.argv[2] || process.cwd());
const cfg = loadConfig(root);
const docs = (dir) => {
  try {
    return fs.readdirSync(path.join(root, dir)).filter((f) => f.endsWith(".md")).map((f) => [path.join(dir, f), fs.readFileSync(path.join(root, dir, f), "utf8")]);
  } catch {
    return [];
  }
};

const problems = [];
for (const [file, text] of docs(cfg.manualTestDir)) {
  const status = (/^Status:\s*(\w+)/im.exec(text)?.[1] || "MISSING").toUpperCase();
  const required = !/^Required for merge:\s*no/im.test(text);
  if (required && status !== "APPROVED") problems.push(`${file}: manual test is ${status} (a human must set Status: APPROVED after running it)`);
}
for (const [file, text] of docs(cfg.qualityDir)) {
  const open = Number(/^Open Critical\/High:\s*(\d+)/im.exec(text)?.[1] ?? 0);
  if (open > 0) problems.push(`${file}: ${open} open Critical/High pre-mortem finding(s)`);
}

if (problems.length) {
  console.error("merge-guard: BLOCKED\n" + problems.map((p) => "  - " + p).join("\n"));
  process.exit(1);
}
console.log("merge-guard: ok (no pending required manual tests, no open Critical/High findings)");
