# Changelog

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

**English** · [中文](CHANGELOG.zh.md) · [فارسی](CHANGELOG.fa.md) · [العربية](CHANGELOG.ar.md)

</div>

All notable changes to Synora are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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

### Changed

- INSTALL.md stack version 4.0 → 4.1; manifest gate updated
- AGENTS.md bootstrap text references `synora bootstrap` as alternative to INSTALL.md

## [4.0.0] - 2026-06-25

### Added

- Public README with quick start, stack pipeline diagram, and tool reference table
- Tiered per-agent install guides (Cursor, Claude Code, Codex detailed; others in table)
- [INSTALL.md](INSTALL.md) — renamed from `UNIVERSAL_AI_STACK.md`, Synora-branded bootstrap spec (stack v4.0)
- Versioning and release documentation (repo tags ↔ stack manifest version)
- Prerequisites, verification steps, troubleshooting, and FAQ
- Special Thanks section acknowledging upstream open-source dependencies
- README translations: Chinese, Persian, and Arabic with centered language switcher

### Changed

- Install doc self-references updated from `UNIVERSAL_AI_STACK.md` to `INSTALL.md`

[4.1.2]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.2
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0
