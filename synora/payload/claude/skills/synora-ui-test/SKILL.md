---
name: synora-ui-test
description: Reusable UI/browser test procedure with Vercel agent-browser (mandatory; never Playwright). Use for any UI change - navigation, forms, auth, responsive checks, interactive components, regression, console/network errors, screenshot evidence.
allowed-tools: Bash(agent-browser:*), Bash(node:*)
---
Tool: https://github.com/vercel-labs/agent-browser. Latest command reference: `agent-browser skills get core` (run it; do not guess flags). Install: `npm i -g agent-browser && agent-browser install`.

## Core loop
```
agent-browser open <url>          # start dev server first; use localhost URL
agent-browser snapshot -i         # interactive elements -> @e1, @e2 ...
agent-browser fill @e3 "text"; agent-browser click @e5
agent-browser wait --load networkidle
agent-browser snapshot -i         # refs go stale after any page change: re-snapshot
agent-browser get text @e1        # assert content;  agent-browser is visible @e2
agent-browser console; agent-browser errors          # must be clean (or explained)
agent-browser set viewport 375 812; agent-browser screenshot shot-mobile.png   # responsive
agent-browser screenshot screenshots/ui-check.png
agent-browser close               # ALWAYS, even on failure
```
Use `@eN` refs, not CSS/XPath. Extra: `network requests --filter <p>`, `diff screenshot --baseline <png>`, `record start <webm>`, `--session <name>` for parallel isolated sessions.

## Make it a gate (executable evidence)
Put the scenario in a script (node/python/sh) that calls the `agent-browser` CLI, asserts with `get text` / `is visible`, exits non-zero on failure, and writes the screenshot. Then:
`node .claude/synora/task.mjs gate ui --screenshot screenshots/ui-check.png -- <your script command>`
The gate fails unless the command/script references agent-browser, exits 0, and the screenshot was freshly written. Reference implementation in this repo: `tests/ui/ui_check.py`.

## Limits and failures
Daemon stuck: `agent-browser close --all` then retry. Element missing: re-snapshot. Never switch tools. If a required check is impossible (real device, hardware, 2FA/captcha): say so, `task.mjs manual-test ...`, status PENDING. No pass without executed commands + screenshot.
