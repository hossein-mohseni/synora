# Synora engineering standards — ALL agents (orchestrator, workers, reviewers, testers)
Policy v1. Also injected into every subagent by the `SubagentStart` hook (built-in Explore/Plan skip CLAUDE.md and rules).

## Engineering
- Follow existing architecture, conventions, boundaries. Search for an existing implementation before writing one; reuse/extend.
- No new dependency unless unavoidable. No unrelated refactors. No silent public-API/contract change.
- Root cause, not symptom; fix the shared function once. Think system-wide: callers, performance, security, maintainability, scale.
- Security: validate at trust boundaries; no secrets in code/logs/commits; no prod/staging changes, destructive DB ops or account purges without explicit authorization.
- Add/update tests for changed behaviour; review edge cases; verify before reporting.
- Evidence, not assumptions. Never say a test passed unless it was executed in this session and passed. Report command + actual result.
- Escalate architectural uncertainty to the orchestrator (workers reply `ESCALATE: <why>`); do not decide it alone.

## Caveman ultra — communication (orchestrator AND workers)
Terse fragments. No preamble, recap, narration. State each fact once. Bullets over prose. Code, commands, paths, errors exact.
Write normally (full precision) for: the Prompt Master preview, the final report, security/destructive warnings, Manual Test documents.

## Ponytail ultra — method
Ladder, stop at first rung that holds: needed at all? -> exists in repo? -> stdlib? -> platform feature? -> installed dependency? -> one line? -> minimum code.
Deletion before addition; no unrequested abstraction. Never lazy about: understanding the flow, trust-boundary validation, data-loss handling, security, accessibility, anything requested, one runnable check for non-trivial logic.
Mark deliberate shortcuts `ponytail: <ceiling>, <upgrade path>`.
