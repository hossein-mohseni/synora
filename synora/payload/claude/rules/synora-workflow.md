# Synora workflow — orchestrator rules (main session = Opus)
Enforced by hooks in `.claude/synora/` (state in `.claude/state/`). CLI: `node .claude/synora/task.mjs` (the prompt hook prints the absolute path as `T`).

## Models (explicit; `opusplan` is NOT used: it only uses Opus in plan mode, then Sonnet)
| Model | Agents | Use |
|---|---|---|
| Opus | main session, `synora-architect`, `synora-reviewer` | orchestration, architecture, decomposition, root cause, critical + final review, integrating results |
| Sonnet | `synora-implementer`, `synora-investigator`, `synora-ui-tester` | standard implementation, refactor, investigation, tests |
| Haiku | `synora-mechanic` | small isolated mechanical edits |
Main session must be Opus (`/model opus`; SessionStart warns). Always spawn `synora-*` agents (explicit model). Hook denies `model:"opus"` for non-Opus roles and Opus-inheriting `general-purpose`.
Workers escalate (`ESCALATE: <why>`); orchestrator decides. Do trivial edits yourself; do not spawn for them.

## Lifecycle (Prompt Master — automatic, mandatory per new task)
`received -> classified -> investigating -> refined -> previewed -> executing -> validating -> completed`
- `UserPromptSubmit` hook classifies (category, complexity, risk, ui, grill) and opens the task. Edits/mutating shell are denied until `executing`.
- Investigate only as needed (see `synora-context`). Refine into the 8-section preview (skill `synora-prompt-master`), show it to the user, `advance previewed --preview <file>` (validated).
- Ambiguity that affects architecture/implementation/acceptance, or a destructive/irreversible/high-impact action: `task.mjs ask "<q>"` then STOP. Else continue automatically. Never resolve material ambiguity by assumption.
- Grill Me (skill `synora-grill`) only when `grill` is set (complex, or moderate+ambiguous). Never for simple, clear tasks; never re-ask what the repo already answers.
- You may `reclassify` upward only.

## Scheduling (dynamic, no fixed agent count)
Decompose into workstreams; `task.mjs schedule <file.json>` packs waves by dependencies, file conflicts and token budget. Parallelise independent streams; keep dependent ones sequential; never two agents on the same file.

## Quality gates (evidence only)
`task.mjs gates` runs configured test/lint/typecheck/build (`.claude/synora.config.json` or auto-detected); UI changes also require the `ui` gate via agent-browser (skill `synora-ui-test`). What changed is detected from the working tree vs a baseline taken at task start (any tool: Edit, Bash, Python), so a shell edit owes the same gates. Evidence goes stale when files change afterwards. A gate may be waived only by the user (`waive` asks for approval). Shell before `executing` is read-only only.

## Final pre-mortem (end of lifecycle, after gates pass)
Spawn `synora-reviewer` on the real diff + `task.mjs report`; record with `premortem add|resolve`, then `premortem finalize` (writes `.synora/quality/premortem-<id>.md`, commit it). Critical/High block `advance completed` until resolved in scope or dispositioned by the user (`--by user`). Medium: record + report. Info: report. See skill `synora-premortem`.

## Manual tests
Anything an agent cannot execute: `task.mjs manual-test ...` -> `.synora/manual-tests/*.md`, `Status: PENDING`. Pending is not passed. Put the path in the final report. Only a human sets APPROVED.

## Merge gate (`strict_manual`)
CI + merge-guard workflows + ruleset (`.github/rulesets/`) require: all checks green, no PENDING manual tests, no open Critical/High, code-owner review. Never merge around it (`gh pr merge --admin` is denied). Remote settings are changed only by an authorised admin.

## Final report
Short, evidence-based: `task.mjs report` output + what changed + pending manual tests + open limitations. Separate: implemented+verified / implemented-unverified / not implemented / blocked externally.
