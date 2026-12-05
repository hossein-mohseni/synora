from __future__ import annotations

from synora.constants import MANAGED_END, MANAGED_START, STACK_VERSION


def pointer_block() -> str:
    """User-level (--globals) note for hosts that read a home-directory instruction file."""
    return f"""{MANAGED_START}
# AI Stack — if the project has an AI Stack policy file (AGENTS.md / GEMINI.md), obey it.
# Anti-duplication: search existing code BEFORE implementing; reuse/extend.
{MANAGED_END}"""


def claude_pointer_block() -> str:
    # Claude Code auto-loads .claude/rules/synora-*.md and runs the hooks; importing AGENTS.md
    # as well would load the same policy twice (token waste).
    return f"""{MANAGED_START}
# AI Stack — Claude Code
# Policy: .claude/rules/synora-*.md (auto-loaded) + hooks in .claude/synora/ (enforced).
# AGENTS.md is for other agent hosts; do not re-read it here.
{MANAGED_END}"""


def agents_block(src_roots: list[str]) -> str:
    roots_table = "\n".join(
        f"| `{r}` architecture? | graphify | graphify-out/{_domain(r)}/GRAPH_REPORT.md |"
        for r in src_roots
    )
    roots_map = "\n".join(f"- `{r}` → graphify-out/{_domain(r)}/" for r in src_roots)
    return f"""{MANAGED_START}
# AI Stack Policy — Always Active (model-agnostic, v{STACK_VERSION})

Policy for AI coding agents that have no native hook system. (Claude Code gets the same policy
as enforced hooks in `.claude/` instead.) No opt-out.

## SESSION BOOTSTRAP
1. If .ai-stack/manifest.json shows version {STACK_VERSION} → do not reinstall.
2. Otherwise run `synora bootstrap` (or INSTALL.md) once.

## Lifecycle — every new task (Prompt Master)
`received → classified → investigating → refined → previewed → executing → validating → completed`
1. Classify: category, complexity, scope, risk, expertise, repo areas, expected output.
2. Investigate only what the task needs (no full-repo sweeps for simple tasks).
3. Refine into an execution prompt: intent, functional + technical requirements, scope /
   out-of-scope, constraints, dependencies, assumptions, risks, acceptance criteria,
   Definition of Done, verification steps. Never invent requirements silently.
4. Preview to the user: interpretation, refined prompt, findings, plan, acceptance criteria,
   assumptions / open questions.
5. Gate: clear task → continue automatically. Material ambiguity → ask. Destructive,
   irreversible or high-impact action → pause for explicit approval.
6. Validate with evidence (tests, lint, types, build; UI via agent-browser).
7. Final pre-mortem on the real result. Critical/High findings BLOCK completion.
Grill-me: ONLY for complex tasks or material ambiguity. Never for simple, clear tasks.

## ANTI-DUPLICATION (critical)
- Before implementing, search for an existing implementation; REUSE or EXTEND it.
- Before adding a file, config, script or dependency, check it is not already present.

## Context tools — on demand, never an always-on pipeline
| Need | Tool |
|---|---|
| Known file / small file | direct read / rg |
| Callers, deps, dead code, architecture of an indexed repo | codebase-memory-mcp |
| Concept search, unknown location | semble search (read only the returned range) |
| Cross-module structure | graphify GRAPH_REPORT.md (not raw graph.json) |
| Noisy shell output | rtk |
Trivial task → no retrieval tools. Never retrieve the same thing twice.
{roots_table}
Rebuild graphs only when needed: node ai-stack-orchestrator.js rebuild

## UI / browser testing — Vercel agent-browser (mandatory)
https://github.com/vercel-labs/agent-browser — `open → snapshot -i → @eN → screenshot → close`.
Never Playwright/Puppeteer/Cypress/Selenium as default or replacement; no silent fallback.
Cannot test it? Report the limit and write a Manual Test doc (status PENDING ≠ passed).

## Standards for ALL agents (orchestrator, workers, reviewers, testers)
- Follow existing architecture; no unnecessary deps; no unrelated refactors; no silent API changes.
- Add/update tests; verify before reporting; evidence, not assumptions.
- Never claim a test passed unless it was actually executed and passed.
- Escalate architectural uncertainty. Respect security boundaries; never touch prod/user data.
- Caveman ultra (terse output) + ponytail ultra (YAGNI, reuse, root cause, minimal code).

## Workspace Map (auto-discovered)
{roots_map}

## Token Guard
Context > 50k: keep only the needed chunks; use GRAPH_REPORT.md summaries, not raw graphs.
{MANAGED_END}"""


def _domain(src_root: str) -> str:
    if src_root in (".", "./"):
        return "root"
    return src_root.replace("./", "").replace("/", "-")


RULES: dict[str, tuple[str, bool]] = {
    "prompt-master.md": (
        """# Prompt Master — mandatory preprocessing of every new task
Lifecycle: received → classified → investigating → refined → previewed → executing → validating → completed.
Classify (category, complexity, scope, risk, expertise, repo areas, output). Investigate only as needed.
Refine: intent, requirements, scope/out-of-scope, constraints, dependencies, assumptions, risks,
acceptance criteria, Definition of Done, verification. Preview to the user BEFORE editing:
interpretation, refined prompt, findings, plan, acceptance criteria, assumptions/open questions.
Clear task → continue automatically. Material ambiguity → ask. Destructive/irreversible → explicit approval.
Never silently resolve material ambiguity. Claude Code enforces this with hooks; here it is a rule.""",
        True,
    ),
    "engineering.md": (
        """# Engineering standards — all agents; caveman ultra + ponytail ultra
Follow existing architecture; no unnecessary deps; no unrelated refactors; no silent API/contract change.
Add/update tests; verify before reporting; evidence, not assumptions; never claim a test passed unless executed and passed.
Security boundaries respected; no secrets committed; no prod/staging/user-data changes without authorization.
Escalate architectural uncertainty instead of gambling.
Caveman ultra: terse fragments, no preamble/recap, exact code/commands/errors.
Ponytail ultra: YAGNI, reuse, stdlib, root cause, minimal code, one runnable check for non-trivial logic.""",
        True,
    ),
    "modes.md": (
        """# Response Structures Per Mode — caveman ultra always active
DEBUG: <root> cause </root> <fix> changed lines only </fix> <why> 1 sentence </why>
REFACTOR: <50 lines full replacement; >50 lines diff chunks. No new features.
FEATURE: anti-duplication FIRST (search existing). Then implementation; deps; test one-liner.
REVIEW: SECURITY/PERF/BUGS/STYLE — max 3 per category, max 5 total.
DOCS: what (1 sentence) / how (bullets+snippet) / gotchas (only if non-obvious).
COMMIT: output ONLY "type(scope): desc <60 chars" + body bullets. Banned words:
  updated, changed, modified, improved, various, minor. Use: add/remove/fix/extract/rename/move.
GENERAL: direct answer, max 3 sentences or 1 code block.""",
        True,
    ),
    "source.md": (
        """# Source retrieval — on demand (codebase-memory-mcp / semble / graphify / rtk)
Cheapest tool that answers: direct read/rg for known spots; codebase-memory-mcp for structure and call graphs;
semble for concept search (read only the returned range); graphify GRAPH_REPORT.md for architecture; rtk for noisy output.
Trivial tasks: no retrieval tools. No duplicate retrieval. Never load a file >200 lines in full.
ANTI-DUPLICATION: always search for an existing implementation before writing new code.""",
        True,
    ),
    "git.md": (
        """# Git / review / debug / visual regression
DEBUG: targeted search → dedupe logs → <root>/<fix>/<why>.
REVIEW: find_dead_code + impact via call graph → SECURITY/PERF/BUGS/STYLE.
COMMIT: compress diff → infer type → message ONLY → split unrelated into N commits.
UI BUG: find component → agent-browser open/snapshot -i/screenshot/fix/recheck/close.
Remote ops (push, merge, settings) only with explicit authorization and the correct GitHub account.""",
        True,
    ),
    "browser.md": (
        """# Browser automation — Vercel agent-browser is mandatory (never Playwright/Puppeteer/Cypress/Selenium)
open <url> → snapshot -i (@eN refs) → click/fill @eN → screenshot → close. Always close. Use @eN refs, not CSS/XPath.
`agent-browser skills get core` prints the version-matched command reference.
No silent fallback: if agent-browser cannot do a check, report it and write a Manual Test doc (PENDING ≠ passed).
No UI pass without executed commands and a screenshot. Unit tests keep the project's own framework.
Error recovery: daemon stuck → close --all; element missing → re-snapshot; timeout → wait --load networkidle.""",
        False,
    ),
    "ponytail.md": (
        """# Ponytail ULTRA — lazy senior dev mode (always on for coding)
Upstream: https://github.com/DietrichGebert/ponytail
Off only: "stop ponytail" / "normal mode". Intensity: ultra (deletion before addition).

Before writing any code, stop at the first rung that holds:
1. Does this need to be built at all? (YAGNI)
2. Does it already exist in this codebase? Reuse the helper/util/pattern — don't rewrite.
3. Does the standard library already do this? Use it.
4. Does a native platform feature cover it? Use it.
5. Does an already-installed dependency solve it? Use it.
6. Can this be one line? Make it one line.
7. Only then: write the minimum code that works.

The ladder runs after you understand the problem: read the task and the code it
touches, trace the real flow end to end, then climb.

Bug fix = root cause, not symptom. Grep every caller of the function you touch and
fix the shared function once — one guard there beats one per caller.

Rules: no unrequested abstractions; no new dependency if avoidable; no boilerplate
"for later"; deletion over addition; boring over clever; fewest files; shortest
working diff once you understand the problem. Question complex requests:
"Do you actually need X, or does Y cover it?" Mark deliberate simplifications that
cut a real corner with `# ponytail: <ceiling>, <upgrade path>`.

Never lazy about: understanding the problem, input validation at trust boundaries,
error handling that prevents data loss, security, accessibility, hardware
calibration knobs, anything explicitly requested. Non-trivial logic leaves ONE
runnable check (assert demo or one small test). Trivial one-liners need no test.

Pairs with caveman ultra: ponytail shrinks what you build; caveman shrinks what you say.""",
        True,
    ),
    "grill.md": (
        """# Grill-me — complexity-based clarification (policy: complex only)
Use ONLY for complex tasks or when material ambiguity could change architecture, implementation or acceptance criteria.
Never for simple, clear tasks. Answer from the repo/docs/earlier decisions instead of asking; never re-ask.
Ask targeted questions in one batch, each with your recommended answer + why (1 sentence). Summarize decisions after.""",
        False,
    ),
    "premortem.md": (
        """# Pre-mortem — FINAL risk assessment (end of task, after Definition of Done + verification)
Assess the ACTUAL implementation and evidence: regression, architecture consistency, security, data integrity,
performance, edge cases, missing tests, incomplete integrations, deployment risk, cross-module effects.
Severity: Critical/High = BLOCK completion; Medium = record + report; Informational = report only.
Fix safely in scope, or stop and ask the user. Never hide, downgrade or ignore a finding to look done.""",
        False,
    ),
}

ENV_EXAMPLE_BLOCK = """# >>> AI-STACK v4 (managed) >>>
# LLM key for full semantic graphify rebuilds only (AST rebuilds need no key)
# ANTHROPIC_API_KEY=  OPENAI_API_KEY=  GEMINI_API_KEY=
# <<< AI-STACK v4 <<<"""

SEMBLEIGNORE_LINES = [
    "node_modules/", "vendor/", ".venv/", "venv/", "__pycache__/", "dist/", "build/",
    "out/", ".next/", ".nuxt/", "coverage/", "target/", "bin/", "obj/", ".ai-cache/",
    "graphify-out/", "*.min.js", "*.min.css", "*.map", "*.d.ts",
]

GITIGNORE_LINES = [
    ".ai-cache/", "graphify-out/", "screenshots/", "agent-browser-*.png", ".ai-stack/cache/",
]
