---
name: synora-prompt-master
description: Rubric and template for the mandatory Prompt Master preview (interpretation, refined execution prompt, findings, plan, acceptance criteria). Use when a new task has been classified and you must refine and preview it before executing.
---
The lifecycle itself is enforced by hooks; this skill is only the content standard.

## Refine (do not silently invent requirements)
Extract: actual intent; functional + technical requirements; scope AND out-of-scope; constraints; dependencies; assumptions; risks; acceptance criteria; Definition of Done; verification steps.
Anything material you cannot derive from the prompt, repo or earlier decisions is an open question, not an assumption.

## Investigate only what the task needs
Simple/clear task: read the touched files. Larger: architecture, related code, existing implementations, tests, API contracts, prior decisions/docs. Delegate wide reads to `synora-investigator` (parallel if independent). Skip full-repo exploration for small tasks.

## Preview file (H2 headings, all required; the CLI rejects missing ones)
```
## Interpretation            how the original prompt was understood (1-3 lines)
## Refined prompt            the structured execution prompt
## Investigation findings    path:line facts, reuse targets, constraints
## Plan                      ordered steps (+ workstreams/models if delegating)
## Acceptance criteria       checkable bullets
## Definition of Done        incl. gates (tests/lint/types/build/ui) and pre-mortem
## Verification              exact commands / agent-browser scenarios
## Assumptions & open questions
## Grill                     only when the task is flagged grill: questions asked, or "none needed: <evidence>"
```
Show it to the user in chat verbatim, then advance. Blocking question or risky action => `ask` and stop.
