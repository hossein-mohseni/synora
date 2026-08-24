from __future__ import annotations

from synora.constants import MANAGED_END, MANAGED_START, STACK_VERSION


def pointer_block() -> str:
    return f"""{MANAGED_START}
# AI Stack — Always Active. The full pipeline lives in ./AGENTS.md.
# Read ./AGENTS.md now and obey it for EVERY request this session. No opt-out.
# Anti-duplication: search existing code (codebase-memory-mcp + semble) BEFORE
# implementing; reuse/extend, never create a parallel duplicate.
{MANAGED_END}"""


def agents_block(src_roots: list[str]) -> str:
    roots_table = "\n".join(
        f"| `{r}` architecture? | graphify | graphify-out/{_domain(r)}/GRAPH_REPORT.md |"
        for r in src_roots
    )
    roots_map = "\n".join(f"- `{r}` → graphify-out/{_domain(r)}/" for r in src_roots)
    return f"""{MANAGED_START}
# AI Stack Pipeline — Always Active (model-agnostic)

This file is the single source of truth for ALL AI coding agents in this repo
(Claude Code, Cursor, Codex/ChatGPT, GitHub Copilot, Antigravity, Gemini, etc.).
Every agent, every session runs this pipeline. No opt-out.

## SESSION BOOTSTRAP (run first, every session)
1. If .ai-stack/manifest.json shows version {STACK_VERSION} → activate flow, do not reinstall.
2. Otherwise run the setup doc (INSTALL.md) or `synora bootstrap` once, then activate.
3. Activate = obey the pipeline below for every request. Never skip it.

## Pipeline Order
```
INPUT
  → [1. CODEBASE-MEMORY-MCP]  persistent graph, 14 MCP tools, 120x fewer tokens
  → [2. GRAPHIFY]              per-domain static graphs + GRAPH_REPORT.md
  → [3. SEMBLE]                semantic chunk search, 98% fewer tokens
  → [4. RTK]                   session cache + CLI proxy
  → [5. HEADROOM]              compress 60-95% silently
  → [6. PROMPT-MASTER]         classify into 9 modes
  → [7. PONYTAIL]              lazy senior ladder — minimal code (always on)
  → [8. CAVEMAN ULTRA]         minimal output, always on
  → EXECUTE
  ↓ browser task?   → AGENT-BROWSER  → open → snapshot @eN → interact → close
  ↓ plan?           → GRILL-ME       → 1 Q at a time
  ↓ assume failure? → PRE-MORTEM     → tigers + elephants
```

## ANTI-DUPLICATION (critical)
- Before implementing anything, SEARCH the codebase for an existing implementation:
  codebase-memory-mcp search_graph(name_pattern) + semble search "<concept>".
- If a function/module/endpoint already exists → REUSE or EXTEND it. Do NOT create
  a parallel duplicate. Report the existing symbol and its location first.
- Before adding a file, check whether an equivalent already exists.
- Before adding config/scripts/deps, check they are not already present.
- Use find_dead_code to avoid resurrecting removed code.

## Step 1 · codebase-memory-mcp (primary code intelligence)
Prefer graph tools over grep/glob/full-file reads for structural questions.
  "what calls X?"          → trace_call_path("X", "inbound")
  "what does X depend on?" → trace_call_path("X", "outbound")
  "architecture overview"  → get_architecture()
  "find symbol"            → search_graph(name_pattern)
  "dead code?"             → find_dead_code()
  "get source"            → get_code_snippet(symbol_id)
Graph persists (SQLite), rebuilds incrementally. Stale → "Index this project".

## Step 2 · graphify (domain architecture reports)
{roots_table}
Rebuild: node ai-stack-orchestrator.js rebuild (AST, no key needed).

## Step 3 · semble (semantic chunk search)
After structural context, fetch the exact chunk (not the whole file):
  semble search "<query>" .   (or the semble MCP tool)
NEVER grep/find/rg/full-file reads for code discovery.

## Step 4 · rtk (session cache + CLI proxy)
Cache results in .ai-cache/. Same query again → return cached. Proxy dev commands.

## Step 5 · headroom (compress input)
Strip silently: comments, blank lines, debug prints, dup imports, boilerplate.
Logs: keep ERROR+WARN, dedupe [Nx]. Target 60-95%. Never mention.

## Step 6 · prompt-master (classify before executing)
| Keywords | Mode |
|---|---|
| fix/error/bug/crash/exception/traceback | DEBUG |
| clean/refactor/improve/simplify | REFACTOR |
| add/build/implement/create/new | FEATURE |
| review/check/audit/assess | REVIEW |
| explain/document/what does/how | DOCS |
| commit/PR/diff/changelog | COMMIT |
| test/validate/screenshot/browser/E2E/click | BROWSER |
| grill/stress-test/challenge/poke holes/vet | GRILL |
| pre-mortem/assume failed/what will kill/failure | PRE-MORTEM |
Structures: see shared rules (modes). FEATURE mode MUST run anti-duplication first.

## Step 7 · ponytail (always-on when writing code)
Upstream: https://github.com/DietrichGebert/ponytail — lazy senior, not careless.
Before writing code, stop at the first rung that holds:
  1. YAGNI — does this need to exist?
  2. Already in this codebase? Reuse it.
  3. Stdlib? Use it.
  4. Native platform feature? Use it.
  5. Already-installed dependency? Use it.
  6. One line? One line.
  7. Only then: minimum code that works.
Ladder runs AFTER tracing the real flow. Bug fix = root cause in the shared
function, not a symptom patch per caller. Never skip: trust-boundary validation,
data-loss handling, security, accessibility, or anything explicitly requested.
Mark deliberate shortcuts with a `ponytail:` comment (ceiling + upgrade path).
Pairs with caveman: ponytail shrinks code; caveman shrinks prose.

## Step 8 · caveman ultra (permanent output mode)
No preamble. No "Certainly/Sure/Great question". No repeating the user. No closing
summary. Code first. Max 1 sentence per point. Bullets over paragraphs.

## Workspace Map (auto-discovered)
{roots_map}

## Token Guard
Context > 50k: drop docs context, keep codebase-memory-mcp + semble chunks,
use GRAPH_REPORT.md summaries not raw graph.json.

## Tool Routing Summary
| Question | Tool |
|---|---|
| What calls X? / depends on? | codebase-memory-mcp trace_call_path |
| Architecture overview | codebase-memory-mcp get_architecture |
| Find symbol | codebase-memory-mcp search_graph |
| Dead code | codebase-memory-mcp find_dead_code |
| Exact code chunk | semble search |
| Domain arch report | graphify GRAPH_REPORT.md |
| Minimal code / YAGNI | ponytail ladder |
| Test/validate UI | agent-browser |
| Stress-test plan | grill-me |
| Failure analysis | pre-mortem |
{MANAGED_END}"""


def _domain(src_root: str) -> str:
    if src_root in (".", "./"):
        return "root"
    return src_root.replace("./", "").replace("/", "-")


RULES: dict[str, tuple[str, bool]] = {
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
        """# Source retrieval — codebase-memory-mcp + semble
Before reading any file: 1) codebase-memory-mcp (search_graph/trace_call_path/
get_code_snippet) 2) semble search (read only returned line range) 3) graphify
GRAPH_REPORT.md for architecture. Never load a file >200 lines in full.
ANTI-DUPLICATION: always search for an existing implementation before writing new code.
After edits: codebase-memory-mcp auto-syncs; rebuild graphify on major changes.""",
        True,
    ),
    "git.md": (
        """# Git / review / debug / visual regression
DEBUG: graph + semble → dedupe logs → <root>/<fix>/<why>.
REVIEW: find_dead_code + impact via call graph → SECURITY/PERF/BUGS/STYLE.
COMMIT: compress diff → infer type → message ONLY → split unrelated into N commits.
UI BUG: semble find component → agent-browser open/snapshot -i/screenshot/fix/recheck/close.""",
        True,
    ),
    "browser.md": (
        """# Browser automation — agent-browser (never Playwright/Puppeteer)
open <url> → snapshot -i (@eN refs) → click/type @eN → screenshot → close. Always close.
Use @eN refs only, never CSS/XPath. ~300 tokens vs ~13,700 Playwright MCP.
Error recovery: daemon down → daemon start; element missing → re-snapshot; timeout → wait-for-load.""",
        False,
    ),
    "ponytail.md": (
        """# Ponytail — lazy senior dev mode (always on for coding)
Upstream: https://github.com/DietrichGebert/ponytail
Off only: "stop ponytail" / "normal mode". Default intensity: full.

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
        """# Grill-me — plan stress-testing (before deciding)
Activate: grill me / stress-test / challenge / poke holes / vet / what am I missing.
ONE question at a time. Provide your recommended answer + why (1 sentence). Use
codebase context to answer instead of asking when possible. Summarize decisions after.""",
        False,
    ),
    "premortem.md": (
        """# Pre-mortem — failure-first risk (after deciding)
Activate: pre-mortem / assume failed / what will kill this / risk analysis.
Scene: "It is [date]. [Plan] failed. Why?" Generate 10+ scenarios across TECHNICAL/
EXECUTION/PRODUCT/EXTERNAL/OPERATIONAL/ADOPTION. Triage TIGERS (likely+high impact →
mitigate now) vs ELEPHANTS (rare+catastrophic → accept/monitor/tripwire). Output
mitigations with owner + how-validated. NEXT: top 1-2 actions.""",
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
