---
name: synora-grill
description: Targeted clarification for complex or materially ambiguous tasks (Grill Me - complex policy). Use only when the task is flagged grill; never for simple, clear tasks.
---
Policy `Grill Me: complex`. Planning/clarification stage only.
1. List decisions that would change architecture, implementation or acceptance criteria.
2. Remove everything the repo, docs or earlier decisions already answer (read before asking).
3. Ask only what remains, in one batch via `task.mjs ask`: each question has your recommended answer + 1-sentence why. Max ~5.
4. After answers, record decisions in the preview (`## Grill`) and continue. Do not re-ask.
If nothing material remains, write `none needed: <evidence>` and proceed without interrupting the user.
