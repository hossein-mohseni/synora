---
name: synora-manual-test
description: Generate a Manual Test Document for checks an agent cannot execute (real devices, hardware, external systems needing human authorisation). Use whenever a required test cannot be run by the agent.
---
Create with: `node .claude/synora/task.mjs manual-test --title "..." --env "<device/OS/browser>" --prereq "..." --step "..." --expect "..." --evidence "<what to attach>"` (repeat `--prereq/--step/--expect`).
Output: `.synora/manual-tests/<slug>.md`, `Status: PENDING`, `Required for merge: yes` (use `--optional` only if truly not merge-relevant).
Rules: exact reproducible steps, prerequisites, expected result per step, environment/device, required evidence.
A documented test is NOT a completed test: list the path under "pending manual tests" in the final report. Only a human changes Status to APPROVED after running it; the merge-guard workflow fails the PR while any required test is PENDING/FAILED. Never edit Status yourself.
