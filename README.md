<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

**English** · [中文](README.zh.md) · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.0-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.0)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>AI optimization stack for coding agents. Faster context, fewer tokens, smarter workflows.</em>

</div>

## What is Synora?
Synora is a **model-agnostic, idempotent optimization layer** for AI coding agents. Synora installs the stack tools once (persistent code memory, semantic search, knowledge graphs, token reduction, browser testing) and writes **only the files of the agents you select** — Cursor, Claude Code, Codex, Gemini, Copilot, Antigravity, Windsurf or Cline. Nothing is written for agents you do not use. On top sit a mandatory request lifecycle (Prompt Master), evidence-based quality gates, and — on Claude Code — hook-enforced orchestration.

## Quick start

### Auto install (uv) — recommended for terminal

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora bootstrap
```

Detects the AI agent CLIs on your device and shows an interactive picker. **Only the agents you select get files and config** (see [Install by agent](#install-by-agent)); everything else is left untouched. Pass `--agents cursor,claude-code` (any supported id, or `all` = every detected agent) to skip the picker. If no agent is selected, only the tools are installed.

```bash
# List every ACLI found on this machine
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora detect

# Verify after install (checks ONLY the selected agents + MCP health)
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora verify

# MCP initialize health only (codebase-memory, semble, graphify)
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora mcp-health

# Policy / rules double-check for the selected agents
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora skills-check

# Upgrade: detect installed tools, compare with upstream, upgrade/repair, re-sync selected agents
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora upgrade

# CI / non-interactive
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora bootstrap --no-interactive --agents all
```

Requires [uv](https://docs.astral.sh/uv/) and Python 3.10+. After bootstrap, **reload the IDE MCP panel** (Cursor Settings → MCP, or Claude `/mcp`) so the registered servers show as active.

### Manual install (agent-bootstrap)

1. Open [INSTALL.md](INSTALL.md) in your AI agent (Cursor, Claude Code, Codex, etc.).
2. Say: **"Follow INSTALL.md and bootstrap this workspace."**
3. The agent runs Phases 0–18 once (install tools, write configs, index the codebase).
4. On every later session, the agent reads `.ai-stack/manifest.json` and **activates** the pipeline without reinstalling.

## How it works

Synora has two flows: **bootstrap** (once per project) and the **request lifecycle** (every request).

### Bootstrap install flow

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect agents on device"]
  detect --> pick["Pick agents (or --agents)"]
  pick --> p2["Phase 2: scaffold (no agent dirs)"]
  p2 --> p37["Phase 3-7: codebase-memory-mcp, graphify, semble, rtk, agent-browser"]
  p37 --> p9["Phase 9: MCP servers into the selected agents' configs only"]
  p9 --> p10["Phase 10-12: policy / rules for the selected agents only"]
  p10 --> p13["Phase 13-14: orchestrator"]
  p13 --> p18["Phase 18: manifest.json"]
```

### Request lifecycle (Prompt Master)

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

- **Prompt Master** classifies every request, investigates, refines it into a prompt, shows a Preview, and only then executes. It auto-continues when the request is clear, asks on material ambiguity, and pauses for approval on destructive actions. On Claude Code this is enforced by hooks; elsewhere it is a rule the agent follows.
- **Context tools** (codebase-memory, graphify, semble, rtk) are used on demand — not as an always-on pipeline.
- **Grill Me** runs for complex tasks only. **Pre-mortem** runs once at the end; Critical/High findings block completion, Medium is recorded, Informational is reported.
- **UI testing** uses [agent-browser](https://github.com/vercel-labs/agent-browser) only — no Playwright, no silent fallback. What it cannot check becomes a Manual Test document (`Status: PENDING` is not completed).

## What's in the stack

| Tool | Type | Purpose |
|------|------|---------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP server | Persistent knowledge graph, ~120× fewer tokens vs grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | Per-domain graphs; MCP queries `graph.json` |
| [semble](https://github.com/MinishLab/semble) | MCP server | Semantic code search (~98% fewer tokens) |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | Token-reduction proxy (60–90% savings) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | Real browser automation for UI tasks |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | Behavioral rule | Synora task modes (9-way classify); upstream skill inspiration |
| [ponytail](https://github.com/DietrichGebert/ponytail) | Behavioral rule | Lazy-senior code ladder (~54% less code) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | Behavioral rule | Minimal output (~65% token reduction) |
| [grill-me](https://github.com/bradford-marais/grill-me) | Behavioral rule | Plan stress-testing (one question at a time) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | Behavioral rule | Failure-first risk analysis (tigers / elephants) |

Behavioral rules are written into each selected agent's own rules/policy file. Synora adapts upstream skills for always-on / on-demand use — see [Special Thanks](#special-thanks).

## Install by agent

Each agent gets **exactly** these files and nothing else (`synora/surfaces.py` is the single source of truth):

| Agent | Policy / rules | MCP servers |
|-------|----------------|-------------|
| Cursor | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code | `CLAUDE.md` (pointer) + `.claude/` (hooks, rules, subagents, skills) | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `~/.codex/config.toml` (global only) |
| Gemini CLI | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` (global only) |
| Cline / Roo | `.clinerules` | — |

Always written, regardless of agent: `.ai-stack/manifest.json`, `ai-stack-orchestrator.js`, and `.gitignore` / `.sembleignore` / `.env.example` entries.

```bash
synora bootstrap --agents cursor                 # Cursor only: .cursor/ + the shared files above
synora bootstrap --agents cursor,claude-code     # both, nothing else
```

- MCP servers (`codebase-memory`, `semble`, `graphify`) are merged by key into those configs; your other servers are kept.
- Re-running with a different selection does not delete files written earlier.
- `--globals` additionally writes user-level pointers (`~/.claude`, `~/.codex`, `~/.gemini`) for the selected agents only.

## Upgrade the stack

```bash
synora upgrade            # detect -> compare with upstream -> upgrade/repair -> re-sync selected agents
synora upgrade --check    # report only; exit 1 if anything is outdated or broken
synora upgrade --install-missing   # also install tools that are not installed
synora upgrade --skip-configs      # tools only, leave agent config untouched
```

| Tool | Version source (upstream) | Upgrade route |
|------|---------------------------|---------------|
| codebase-memory-mcp | GitHub releases, PyPI | `uv tool upgrade` / reinstall, or its `install.sh` for the native binary |
| graphify (`graphifyy`) | PyPI | `uv tool upgrade` |
| semble | PyPI | `uv tool upgrade` |
| rtk | GitHub releases | `cargo install` (cargo installs), `install.sh`, or npm |
| agent-browser | npm | `agent-browser upgrade` + `agent-browser install` |

- Only tools that exist are touched. A tool that is on `PATH` but unusable (for example a corrupted `uv tool` environment) is reported as **broken** and repaired with a reinstall.
- Offline or rate-limited? Upstream shows `?`, the tool is left alone, nothing crashes.
- After the tool step, MCP registration and policy/rules are refreshed for the **selected agents only** (manifest `selectedAgents`, or `--agents`), and tool versions are recorded in the manifest.
- Synora's own version is compared against its Git tags and reported with the exact `uvx` command; it is never self-replaced.

## Claude Code: enforced orchestration

`synora bootstrap --agents claude-code` (or `synora claude-init`) installs `.claude/` with hooks for 7 events, rules, six subagents and five skills:

- **Hooks enforce** the lifecycle: edits and mutating shell commands are denied until the task reaches `executing`; destructive commands and `git push` ask first; legacy browser frameworks are denied.
- **Models are explicit per agent:** Opus for architect/reviewer, Sonnet for implementer/investigator/ui-tester, Haiku for mechanic. `opusplan` is not used. Independent work runs in parallel, dependent work stays sequential; workers escalate architectural issues.
- **Every subagent inherits the policy** through a `SubagentStart` digest (built-in Explore/Plan skip `CLAUDE.md`).
- **Completion needs evidence:** tests/lint/types/build/UI gates are run through `task.mjs gate` and recorded; stale evidence (edits after the last run) fails.
- **GitHub account guard:** set `requiredGithubAccount` in `.claude/synora.config.json`; `git push` asks if the logged-in account differs.
- Hooks **fail open** on internal errors (logged to `.claude/state/hook-errors.log`) so a bug in Synora never bricks a session.

Edit `.claude/synora.config.json` to set gate commands; Synora never overwrites it.

## Advanced install options

**Clone then bootstrap** (recommended for teams):

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
# Open INSTALL.md in your agent and bootstrap
```

**Fetch INSTALL.md without cloning** (pin to a release):

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.0/INSTALL.md -o INSTALL.md
```

Then open `INSTALL.md` in your agent and bootstrap.

## Versioning and releases

Synora uses **semver Git tags** aligned with the **stack version** inside `.ai-stack/manifest.json`.

| Repo tag | Stack version | Meaning |
|----------|---------------|---------|
| `v4.2.0` | `4.2` | Current — per-agent scoped install, `synora upgrade`, Prompt Master lifecycle, Claude hook enforcement; context-compression tool removed |
| `v4.1.3` | `4.1` | MCP smoke, skills-check, ponytail, full tool links |
| `v4.1.2` | `4.1` | ACLI picker + stack polish |
| `v4.1.1` | `4.1` | Pipeline / progress fixes |
| `v4.1.0` | `4.1` | uv CLI auto-install + stack 4.1 |
| `v4.0.0` | `4.0` | Initial public docs + installer |

- **Repo version** (`v4.2.0`) — what you clone, curl, or `uvx` from Git.
- **Stack version** (`4.2` in manifest) — what the installer checks at session bootstrap.
- **Managed-block marker** (`AI-STACK v4`) — idempotent update regions in config files.

See [CHANGELOG.md](CHANGELOG.md) for release history.

## Prerequisites

| Requirement | Used by |
|-------------|---------|
| **uv** | Auto-install CLI (`synora bootstrap`); also installs Python stack tools |
| **git** | Clone, manifest, workspace discovery |
| **Node.js 18+** and **npm** | agent-browser, rtk (npm route), Claude Code hooks |
| **Python 3.10+** | codebase-memory-mcp, graphify, semble |
| **uv** (recommended) or **pipx** | Python tool installs (`uv tool install`) |

Synora adds `$HOME/.local/bin` to PATH automatically (bash/zsh).

## Verify installation

After bootstrap, confirm:

```bash
# Manifest present and current
cat .ai-stack/manifest.json | grep '"version"'

# Tools reachable (some may be npm-global)
codebase-memory-mcp --version
graphify --version
semble --version 2>/dev/null || which semble
rtk --version
agent-browser --version

# Everything for the selected agents (and nothing else)
synora verify
```

Phase 17 in [INSTALL.md](INSTALL.md) runs a full verification checklist automatically.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Agent reinstalls every session | Check `.ai-stack/manifest.json` — `"version"` must be `"4.2"` |
| Duplicate MCP servers | Re-run bootstrap; installer merges by key (overwrites, never duplicates) |
| graphify OOM on large repos | Installer falls back to `--no-cluster` automatically |
| semble has no `index` cmd | Warm up via `semble search . --top-k 1` (0.3.x behavior) |
| Tool reported `broken` | Run `synora upgrade` — it reinstalls a corrupted `uv tool` environment |
| Tool not in PATH | Ensure `$HOME/.local/bin` is in your shell RC; restart terminal |
| MCP subcommand differs | Adjust per upstream README; update managed block in place |
| pip blocked on system Python | Installer tries `uv` → `pipx` → `pip --break-system-packages` |

## FAQ

**Is re-running INSTALL.md safe?**  
Yes. Synora is idempotent — manifest checks, managed-block replacement, and MCP merge-by-key prevent duplication.

**Can I use multiple agents on the same repo?**  
Yes. Select several agents (`--agents cursor,claude-code`); each gets its own files and MCP config, and shared tools are installed once. Agents you did not select are never touched.

**How do I upgrade the tools?**  
Run `synora upgrade` (see [Upgrade the stack](#upgrade-the-stack)). To move to a newer Synora release, run it via `uvx --from git+https://github.com/hossein-mohseni/synora@<tag> synora upgrade`.

**I used 4.1 — what changed?**  
The context-compression tool was removed (its MCP entries are pruned from configs Synora manages), files are written per selected agent only, and `.ai-stack/rules` / `.github/instructions` are no longer generated. Re-run `synora bootstrap --agents <ids>` once.

**Do I need every tool?**  
rtk falls back to plain commands if it is missing. The MCP servers codebase-memory and semble are core.

## Project layout

```
synora/
├── README.md          ← you are here
├── README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md         ← agent-executable bootstrap (Phases 0–18)
├── pyproject.toml     ← Python package (synora CLI)
├── synora/            ← bootstrap / verify / detect implementation
├── CHANGELOG.md
├── LICENSE
└── .ai-stack/         ← created on install (manifest, cache, helpers)
```

After bootstrap, only the files of the agents you selected are created (see [Install by agent](#install-by-agent)).

## Special Thanks

Synora orchestrates excellent open-source tools built by others. We are grateful to the maintainers and communities behind:

| Project | Repository | Role in Synora |
|---------|------------|----------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Persistent knowledge-graph MCP server |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | Per-domain knowledge graphs + MCP |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | Semantic code search via MCP |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | CLI token-reduction proxy |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Browser automation for UI tasks |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | Intent / routing inspiration for Synora task modes |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Lazy-senior minimal-code skill |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Terse output / caveman ultra mode |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | Plan stress-testing (one question at a time) |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | Failure-first risk analysis |

Also related: [mattpocock/skills](https://github.com/mattpocock/skills) (`grill-me` skill family).

If you maintain one of these projects and want attribution adjusted, open an issue — thank you for the work that makes Synora possible.

## License

[Apache License 2.0](LICENSE)
