<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

**English** · [中文](README.zh.md) · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.1.3-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3)
[![Stack](https://img.shields.io/badge/stack-4.1-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>AI optimization stack for coding agents. Faster context, fewer tokens, smarter workflows.</em>

</div>

## What is Synora?
Synora is a **model-agnostic, idempotent optimization layer** for AI coding agents. Drop [INSTALL.md](INSTALL.md) into any project, tell your agent to follow it, and Synora bootstraps a full pipeline: persistent code memory, semantic search, knowledge graphs, context compression, token reduction, and behavioral rules — configured once for **every** supported agent via a single `AGENTS.md` source of truth.

## Quick start

### Auto install (uv) — recommended for terminal

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap
```

Detects **all AI agent CLIs** on your device (Cursor, Claude Code, Codex, etc.) and shows an interactive keyboard picker (checkbox or confirm). Configs are written for all agents; your selection sets verify focus and `selectedAgents` in the manifest.

```bash
# List every ACLI found on this machine
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora detect

# Verify after install (highlights selected ACLIs + MCP health)
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora verify

# MCP initialize health only (codebase-memory, semble, graphify, headroom)
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora mcp-health

# Skills / rules double-check (AGENTS.md pipeline + .cursor/rules fan-out)
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora skills-check

# CI / non-interactive
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap --no-interactive --agents all
```

Requires [uv](https://docs.astral.sh/uv/) and Python 3.10+. After bootstrap, **reload the IDE MCP panel** (Cursor Settings → MCP, or Claude `/mcp`) so the registered servers show as active.

### Manual install (agent-bootstrap)

1. Open [INSTALL.md](INSTALL.md) in your AI agent (Cursor, Claude Code, Codex, etc.).
2. Say: **"Follow INSTALL.md and bootstrap this workspace."**
3. The agent runs Phases A–18 once (install tools, write configs, index the codebase).
4. On every later session, the agent reads `.ai-stack/manifest.json` and **activates** the pipeline without reinstalling.

## Stack pipeline

Synora has two flows: **bootstrap** (once per project) and **runtime** (every agent request).

### Bootstrap install flow

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect ACLIs on device"]
  detect --> pick["Interactive picker"]
  pick --> p2["Phase 2: scaffold"]
  p2 --> p3["Phase 3: codebase-memory-mcp + index"]
  p3 --> p4["Phase 4: graphify + per-root graphs"]
  p4 --> p5["Phase 5: semble + warmup"]
  p5 --> p6["Phase 6: headroom"]
  p6 --> p7["Phase 7: rtk"]
  p7 --> p8["Phase 8: agent-browser"]
  p8 --> p9["Phase 9: MCP merge all agents"]
  p9 --> p10["Phase 10-12: AGENTS.md + rules"]
  p10 --> p13["Phase 13-14: orchestrator"]
  p13 --> p18["Phase 18: manifest.json"]
```

### Runtime request flow (every session, every request)

Matches the canonical order in [INSTALL.md](INSTALL.md) and `AGENTS.md`:

```mermaid
flowchart TB
  input[INPUT] --> s1["1 codebase-memory-mcp"]
  s1 --> s2["2 graphify"]
  s2 --> s3["3 semble"]
  s3 --> s4["4 rtk"]
  s4 --> s5["5 headroom"]
  s5 --> s6["6 prompt-master"]
  s6 --> s7["7 ponytail"]
  s7 --> s8["8 caveman ultra"]
  s8 --> exec[EXECUTE]
  exec -->|browser_UI_task| browser["agent-browser"]
  exec -->|before_deciding| grill["grill-me"]
  exec -->|after_deciding| premortem["pre-mortem"]
```

**Runtime order:** codebase-memory-mcp → graphify → semble → rtk → headroom → prompt-master → **ponytail** → caveman ultra → execute, with agent-browser / grill-me / pre-mortem when the task requires them.

## What's in the stack

| Tool | Type | Purpose |
|------|------|---------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP server | Persistent knowledge graph, ~120× fewer tokens vs grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | Per-domain graphs; MCP queries `graph.json` |
| [semble](https://github.com/MinishLab/semble) | MCP server | Semantic code search (~98% fewer tokens) |
| [headroom](https://github.com/chopratejas/headroom) | CLI + MCP | Context compression (60–95%); MCP compress/retrieve/stats |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | Token-reduction proxy (60–90% savings) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | Real browser automation for UI tasks |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | Behavioral rule | Synora task modes (9-way classify); upstream skill inspiration |
| [ponytail](https://github.com/DietrichGebert/ponytail) | Behavioral rule | Lazy-senior code ladder (~54% less code, always on) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | Behavioral rule | Minimal output (~65% token reduction) |
| [grill-me](https://github.com/bradford-marais/grill-me) | Behavioral rule | Plan stress-testing (one question at a time) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | Behavioral rule | Failure-first risk analysis (tigers / elephants) |

Behavioral rules are encoded in `AGENTS.md` and agent config files (instruction-only). Synora adapts upstream skills for always-on / on-demand use across Cursor, Windsurf, Copilot, Claude Code, and more — see [Special Thanks](#special-thanks).

## Install by agent

### Cursor

1. Clone or copy this repo into your project root (or add [INSTALL.md](INSTALL.md) alone).
2. Open the project in Cursor and start an agent chat.
3. Attach or reference [INSTALL.md](INSTALL.md) and say: *"Follow INSTALL.md and bootstrap this workspace."*
4. After bootstrap, verify:
   - `.ai-stack/manifest.json` shows `"version": "4.1"`
   - `AGENTS.md` contains one `AI-STACK v4` managed block
   - MCP merged into `~/.cursor/mcp.json` (codebase-memory + semble)
   - `.cursor/rules/*.mdc` mirrored from shared rules (incl. `ponytail.mdc`)

### Claude Code

1. Place [INSTALL.md](INSTALL.md) in your project root.
2. Run Claude Code in that directory.
3. Prompt: *"Follow INSTALL.md and bootstrap this workspace."*
4. After bootstrap, verify:
   - `./.mcp.json` has `codebase-memory` and `semble` servers
   - `CLAUDE.md` points to `AGENTS.md`
   - `.ai-stack/manifest.json` version `4.1`

### Codex CLI (ChatGPT)

1. Place [INSTALL.md](INSTALL.md) in your project root.
2. Run `codex` from that directory.
3. Prompt: *"Follow INSTALL.md and bootstrap this workspace."*
4. After bootstrap, verify:
   - `~/.codex/config.toml` has `[mcp_servers.codebase-memory]` and `[mcp_servers.semble]`
   - `AGENTS.md` is the canonical instruction file

### All other supported agents

| Agent | Entry file | MCP config path | Notes |
|-------|------------|-----------------|-------|
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` | Also reads `AGENTS.md` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` | Point Antigravity at project MCP JSON |
| Gemini CLI | `GEMINI.md` | `~/.gemini/settings.json` | Thin pointer → `AGENTS.md` |
| Windsurf | `.windsurfrules` | — | Rules in `.windsurf/rules/` |
| Cline / Roo | `.clinerules` | — | Thin pointer → `AGENTS.md` |

Every agent gets thin pointer files that defer to `AGENTS.md`. Update the stack once — all agents pick it up.

## Advanced install options

**Clone then bootstrap** (recommended for teams):

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
# Open INSTALL.md in your agent and bootstrap
```

**Fetch INSTALL.md without cloning** (pin to a release):

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.1.3/INSTALL.md -o INSTALL.md
```

Then open `INSTALL.md` in your agent and bootstrap.

## Versioning and releases

Synora uses **semver Git tags** aligned with the **stack version** inside `.ai-stack/manifest.json`.

| Repo tag | Stack version | Meaning |
|----------|---------------|---------|
| `v4.1.3` | `4.1` | Current release — MCP smoke, skills-check, ponytail, full tool links |
| `v4.1.2` | `4.1` | ACLI picker + stack polish |
| `v4.1.1` | `4.1` | Pipeline / progress fixes |
| `v4.1.0` | `4.1` | uv CLI auto-install + stack 4.1 |
| `v4.0.0` | `4.0` | Initial public docs + installer |

- **Repo version** (`v4.1.3`) — what you clone, curl, or `uvx` from Git.
- **Stack version** (`4.1` in manifest) — what the installer checks at session bootstrap.
- **Managed-block marker** (`AI-STACK v4`) — idempotent update regions in config files.

See [CHANGELOG.md](CHANGELOG.md) for release history.

## Prerequisites

| Requirement | Used by |
|-------------|---------|
| **uv** | Auto-install CLI (`synora bootstrap`); also installs Python stack tools |
| **git** | Clone, manifest, workspace discovery |
| **Node.js 18+** and **npm** | headroom, rtk, agent-browser |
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

# Single managed block in AGENTS.md
grep -c 'AI-STACK v4' AGENTS.md   # expect 2 (open + close markers)
```

Phase 17 in [INSTALL.md](INSTALL.md) runs a full verification checklist automatically.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Agent reinstalls every session | Check `.ai-stack/manifest.json` — `"version"` must be `"4.1"` |
| Duplicate MCP servers | Re-run bootstrap; installer merges by key (overwrites, never duplicates) |
| graphify OOM on large repos | Installer falls back to `--no-cluster` automatically |
| semble has no `index` cmd | Warm up via `semble search . --top-k 1` (0.3.x behavior) |
| Tool not in PATH | Ensure `$HOME/.local/bin` is in your shell RC; restart terminal |
| MCP subcommand differs | Adjust per upstream README; update managed block in place |
| pip blocked on system Python | Installer tries `uv` → `pipx` → `pip --break-system-packages` |

## FAQ

**Is re-running INSTALL.md safe?**  
Yes. Synora is idempotent — manifest checks, managed-block replacement, and MCP merge-by-key prevent duplication.

**Can I use multiple agents on the same repo?**  
Yes. One `AGENTS.md`, thin pointers per agent, shared MCP servers. Bootstrap writes configs for all agents.

**How do I upgrade from stack 4.0 to 4.1?**  
Run `uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap --force`, or re-open [INSTALL.md](INSTALL.md) in your agent.

**How do I upgrade from stack 4.1 to 4.2?**  
Check out the matching Git tag, re-run `synora bootstrap` or open [INSTALL.md](INSTALL.md) in your agent.

**Do I need every tool?**  
headroom and rtk fall back to behavioral rules if install fails. MCP servers (codebase-memory, semble) are core to the pipeline.

## Project layout

```
synora/
├── README.md          ← you are here
├── README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md         ← agent-executable bootstrap (Phases A–18)
├── pyproject.toml     ← Python package (synora CLI)
├── synora/            ← bootstrap / verify / detect implementation
├── CHANGELOG.md
├── LICENSE
└── .ai-stack/         ← created on install (manifest, cache, helpers)
```

After bootstrap, the agent also creates `AGENTS.md`, agent pointer files, MCP configs, and `.cursor/rules/`.

## Special Thanks

Synora orchestrates excellent open-source tools built by others. We are grateful to the maintainers and communities behind:

| Project | Repository | Role in Synora |
|---------|------------|----------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Persistent knowledge-graph MCP server |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | Per-domain knowledge graphs + MCP |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | Semantic code search via MCP |
| headroom | [chopratejas/headroom](https://github.com/chopratejas/headroom) | Context compression + MCP |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | CLI token-reduction proxy |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Browser automation for UI tasks |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | Intent / routing inspiration for Synora task modes |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Lazy-senior minimal-code skill (always-on rule) |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Terse output / caveman ultra mode |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | Plan stress-testing (one question at a time) |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | Failure-first risk analysis |

Also related: [mattpocock/skills](https://github.com/mattpocock/skills) (`grill-me` skill family).

If you maintain one of these projects and want attribution adjusted, open an issue — thank you for the work that makes Synora possible.

## License

[Apache License 2.0](LICENSE)
