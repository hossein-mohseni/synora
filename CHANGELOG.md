# Changelog

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

**English** · [中文](CHANGELOG.zh.md) · [فارسی](CHANGELOG.fa.md) · [العربية](CHANGELOG.ar.md)

</div>

All notable changes to Synora are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [4.2.0] - 2026-12-05

### Added

- `synora upgrade` (`--check`, `--install-missing`, `--skip-configs`): detects installed tools, compares them with upstream (PyPI / npm / GitHub), upgrades or repairs them (including broken `uv tool` environments) and re-syncs config for the selected agents only
- Per-agent install surfaces (`synora/surfaces.py`): each agent receives only its own policy/rules and MCP config
- Prompt Master lifecycle (received → classified → investigating → refined → previewed → executing → validating → completed) with classifier, preview and execution gate
- Claude Code payload in `.claude/` (`synora claude-init`): 7 hook events, 6 subagents with explicit models, rules, skills, evidence-based quality gates, final pre-mortem, manual-test documents, GitHub account guard
- agent-browser UI gate (`tests/ui/ui_check.py`); no Playwright, no silent fallback

### Changed

- `synora bootstrap` writes MCP configs, policy and rules only for the selected agents; `--agents` accepts any supported id; no selection means tools only
- `synora verify` and `synora skills-check` check the selected agents only
- Gemini, Copilot and Cline get a self-contained policy file; Cursor and Windsurf use their native rules directories
- Context tools (codebase-memory, graphify, semble, rtk) are used on demand instead of an always-on pipeline
- Stack 4.2; CLI and docs pin `@v4.2.0`

### Removed

- headroom: installer, MCP server entry (pruned from managed configs), hooks and docs
- Writes for unselected agents: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.windsurfrules`, `.clinerules`, `.ai-stack/rules`, `.github/instructions`, global `~/.cursor/mcp.json`

## [4.1.3] - 2026-08-24

### Added

- **ponytail** always-on behavioral rule (lazy-senior code ladder) in AGENTS.md + shared rules fan-out
  ([DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail))
- **MCP init + health**: register codebase-memory, semble, graphify, headroom; `synora mcp-health`
  runs initialize handshake; bootstrap Phase 9 smoke-tests servers for IDE readiness
- **Skills double-check**: `synora skills-check` + verify Phase 17 assert AGENTS.md pipeline skills,
  all RULES fan-out (`.ai-stack/rules`, `.cursor/rules/*.mdc` alwaysApply, Windsurf, GitHub), pointers
- Upstream links for all behavioral tools: [prompt-master](https://github.com/nidhinjs/prompt-master),
  [caveman](https://github.com/JuliusBrussee/caveman),
  [grill-me](https://github.com/bradford-marais/grill-me),
  [pre-mortem](https://github.com/AndyShaman/premortem)

### Changed

- CLI / docs pin **`@v4.1.3`**; release badge and versioning table updated
- `synora bootstrap`: labeled Phases 0–18, auto Phase 17 verify, live per-tool install progress
- Refuses bootstrap of `$HOME` / `/root` unless `--force`; prefer `--path <project>`
- Tool install: curl `install.sh` fallbacks for codebase-memory-mcp and rtk; agent-browser smoke test
- Manifest `flowHash` hashes only the AGENTS.md managed block
- New flags: `--skip-verify`, `--globals` (user-level pointers)
- MCP: fix semble args (drop trailing `mcp`); prefer `uvx` for codebase-memory; absolute paths;
  project `.cursor/mcp.json`; graphify MCP only when `graph.json` exists
- headroom install prefers `headroom-ai[mcp]` so `headroom mcp serve` works
- INSTALL.md / README (EN/ZH/FA/AR): pipeline includes ponytail; Special Thanks lists every stack tool

## [4.1.2] - 2026-06-25

### Changed

- **Bootstrap Phases 3-8**: per-tool install progress with live command output (Phase 3 codebase-memory-mcp through Phase 8 agent-browser)
- README pipeline diagrams split into bootstrap install flow vs runtime request flow (EN/ZH/FA/AR)

## [4.1.1] - 2026-06-25

### Added

- **Interactive ACLI picker** on `synora bootstrap` (questionary checkbox / confirm)
- **Layered multi-ACLI detection** — CLI, env vars, config dirs, project hints (macOS/Windows/Linux)
- `synora detect` lists all detected agents with signals
- Manifest field `selectedAgents` for verify focus
- Flags: `--no-interactive`, `--agents cursor,claude-code` or `--agents all`

### Changed

- Bootstrap always prompts for ACLI focus (confirm if 1, checkbox if 2+); configs still written for all agents
- CLI version 4.1.1; stack manifest remains 4.1

## [4.1.0] - 2026-06-25

### Added

- **uv auto-install CLI**: `synora bootstrap`, `synora verify`, `synora detect`
- Invoke via `uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora bootstrap`
- Python package in `synora/` with Typer CLI implementing INSTALL.md Phases 0–18
- Host agent auto-detection (Cursor, Claude Code, Codex, Gemini, Copilot, etc.)
- Stack version **4.1** in `.ai-stack/manifest.json`
- INSTALL.md section: AUTO INSTALL VIA UV
- README updates (EN/ZH/FA/AR) with dual install paths (uv + manual)

## [4.0.0] - 2026-06-25

### Added

- Initial public release: README, INSTALL.md, CHANGELOG, Apache-2.0 license
- Agent-bootstrap installer for stack 4.0

[Unreleased]: https://github.com/hossein-mohseni/synora/compare/v4.1.3...HEAD
[4.1.3]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3
[4.1.2]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.2
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0
