---
name: synora-premortem
description: Final pre-mortem risk assessment at the END of a task, after Definition of Done and gates pass. Classifies findings; Critical/High block completion. Use before advancing to completed.
---
Not brainstorming: assess the ACTUAL implementation and recorded evidence.
1. Spawn `synora-reviewer` (Opus) with: task id, `git diff` scope, `task.mjs report`.
2. Cover: regression, architectural consistency, security, data integrity, performance, edge cases, missing tests, incomplete integrations, deployment risk, cross-module effects.
3. Record each finding: `task.mjs premortem add --severity critical|high|medium|info --title "..." --note "evidence"`. An informational "reviewed X, no blocking risk" entry is required if clean.
| Severity | Policy |
|---|---|
| critical, high | BLOCK completion |
| medium | record + report |
| info | report only |
4. Blockers: fix safely in scope, re-run gates, then `premortem resolve <id> --note "..."`. Not safely fixable in scope => stop and ask the user; only the user can disposition (`premortem disposition <id> --by user --note "<their decision>"`, asks for approval).
5. `premortem finalize` (commit the generated `.synora/quality/premortem-*.md`), then `advance completed`.
Never hide, downgrade or drop a finding to finish.
