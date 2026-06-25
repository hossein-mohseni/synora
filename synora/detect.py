from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from synora.utils import home, which

# Registry: id -> detection rules
ACLI_REGISTRY: dict[str, dict] = {
    "cursor": {
        "label": "Cursor",
        "cli": ["cursor-agent", "cursor"],
        "env": ["CURSOR_AGENT"],
        "config_dirs": [".cursor"],
    },
    "claude-code": {
        "label": "Claude Code",
        "cli": ["claude"],
        "env": ["CLAUDECODE"],
        "config_dirs": [".claude"],
    },
    "codex": {
        "label": "Codex CLI (ChatGPT)",
        "cli": ["codex"],
        "env": ["CODEX_SANDBOX"],
        "config_dirs": [".codex"],
    },
    "gemini": {
        "label": "Gemini CLI",
        "cli": ["gemini"],
        "env": [],
        "config_dirs": [".gemini"],
    },
    "copilot": {
        "label": "GitHub Copilot",
        "cli": ["copilot", "gh"],
        "env": [],
        "config_dirs": [],
        "project_dirs": [".github"],
    },
    "antigravity": {
        "label": "Antigravity",
        "cli": ["antigravity"],
        "env": [],
        "config_dirs": [],
    },
    "windsurf": {
        "label": "Windsurf",
        "cli": [],
        "env": [],
        "config_dirs": [".codeium/windsurf", ".windsurf"],
    },
    "cline": {
        "label": "Cline / Roo",
        "cli": [],
        "env": [],
        "config_dirs": [],
        "project_files": [".clinerules"],
    },
}

# Per-agent verify targets (project-relative unless global)
AGENT_VERIFY_PATHS: dict[str, list[tuple[str, Path]]] = {
    "cursor": [
        ("MCP (global)", home() / ".cursor" / "mcp.json"),
        ("rules", Path(".cursor/rules")),
    ],
    "claude-code": [
        ("MCP (project)", Path(".mcp.json")),
        ("pointer", Path("CLAUDE.md")),
    ],
    "codex": [
        ("MCP (global)", home() / ".codex" / "config.toml"),
        ("AGENTS.md", Path("AGENTS.md")),
    ],
    "gemini": [
        ("MCP (global)", home() / ".gemini" / "settings.json"),
        ("pointer", Path("GEMINI.md")),
    ],
    "copilot": [
        ("MCP (project)", Path(".vscode/mcp.json")),
        ("pointer", Path(".github/copilot-instructions.md")),
    ],
    "antigravity": [
        ("MCP (project)", Path(".ai-stack/mcp.antigravity.json")),
    ],
    "windsurf": [
        ("pointer", Path(".windsurfrules")),
        ("rules", Path(".windsurf/rules")),
    ],
    "cline": [
        ("pointer", Path(".clinerules")),
    ],
}


@dataclass
class AgentInfo:
    id: str
    label: str
    signals: list[str] = field(default_factory=list)

    @property
    def display(self) -> str:
        hint = ", ".join(self.signals[:2])
        if len(self.signals) > 2:
            hint += ", ..."
        return f"{self.label} ({hint})" if hint else self.label


def _config_dir_exists(name: str) -> bool:
    p = home() / name
    return p.is_dir()


def detect_all_aclis(project_root: Path | None = None) -> list[AgentInfo]:
    """Layered detection: CLI, env vars, global config dirs, project hints."""
    root = (project_root or Path.cwd()).resolve()
    found: dict[str, AgentInfo] = {}

    for agent_id, spec in ACLI_REGISTRY.items():
        signals: list[str] = []

        for cli in spec.get("cli", []):
            if which(cli):
                signals.append(f"cli:{cli}")
        for env in spec.get("env", []):
            if os.environ.get(env):
                signals.append(f"env:{env}")
        for cfg in spec.get("config_dirs", []):
            if _config_dir_exists(cfg):
                signals.append(f"dir:~/{cfg}")
        for pd in spec.get("project_dirs", []):
            if (root / pd).is_dir():
                signals.append(f"project:{pd}/")
        for pf in spec.get("project_files", []):
            if (root / pf).exists():
                signals.append(f"file:{pf}")

        # Copilot: gh alone is weak; require .github or copilot cli
        if agent_id == "copilot" and signals == ["cli:gh"]:
            signals = []

        if signals:
            found[agent_id] = AgentInfo(
                id=agent_id,
                label=spec["label"],
                signals=signals,
            )

    order = list(ACLI_REGISTRY.keys())
    return sorted(found.values(), key=lambda a: order.index(a.id))


def detect_host_with_fallback(project_root: Path) -> str:
    """Primary host for manifest (first detected or project fallback)."""
    detected = detect_all_aclis(project_root)
    if detected:
        return detected[0].id
    if (project_root / ".github").is_dir():
        return "copilot"
    return "unknown"


def format_detection_report(detected: list[AgentInfo]) -> str:
    if not detected:
        return "No AI coding agent CLIs detected on this device."
    lines = [f"  - {a.label} [{a.id}]: {', '.join(a.signals)}" for a in detected]
    return "Detected ACLIs:\n" + "\n".join(lines)
