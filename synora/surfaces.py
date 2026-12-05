"""Per-agent install surfaces: the ONLY files Synora may write for a given agent.

Selecting `cursor` must never create AGENTS.md, CLAUDE.md, .claude/, GEMINI.md, ... — each agent id
maps to exactly the files its host actually reads. Everything that writes agent-specific files goes
through this table.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from synora.utils import home


@dataclass(frozen=True)
class Mcp:
    scope: str  # "project" | "home"
    rel: str  # path relative to project root or home
    key: str  # "mcpServers" | "servers" | "toml"

    def path(self, project_root: Path) -> Path:
        return (project_root if self.scope == "project" else home()) / self.rel


@dataclass(frozen=True)
class Surface:
    policy_file: str | None = None  # project file receiving the full policy block (no native rules dir)
    rules: str | None = None  # native rules dir writer: "cursor" | "windsurf"
    claude: bool = False  # .claude/ payload + CLAUDE.md pointer
    mcp: Mcp | None = None
    global_pointer: str | None = None  # file under $HOME for the optional --globals pointer


SURFACES: dict[str, Surface] = {
    "cursor": Surface(rules="cursor", mcp=Mcp("project", ".cursor/mcp.json", "mcpServers")),
    "claude-code": Surface(claude=True, mcp=Mcp("project", ".mcp.json", "mcpServers"), global_pointer=".claude/CLAUDE.md"),
    "codex": Surface(policy_file="AGENTS.md", mcp=Mcp("home", ".codex/config.toml", "toml"), global_pointer=".codex/AGENTS.md"),
    "gemini": Surface(policy_file="GEMINI.md", mcp=Mcp("project", ".gemini/settings.json", "mcpServers"), global_pointer=".gemini/GEMINI.md"),
    "copilot": Surface(policy_file=".github/copilot-instructions.md", mcp=Mcp("project", ".vscode/mcp.json", "servers")),
    "antigravity": Surface(policy_file="AGENTS.md", mcp=Mcp("project", ".ai-stack/mcp.antigravity.json", "mcpServers")),
    "windsurf": Surface(rules="windsurf", mcp=Mcp("home", ".codeium/windsurf/mcp_config.json", "mcpServers")),
    "cline": Surface(policy_file=".clinerules"),
}


def surface(agent_id: str) -> Surface:
    return SURFACES[agent_id]


def mcp_targets(project_root: Path, agent_ids: list[str]) -> list[tuple[Path, str]]:
    """Unique MCP config files (path, key) for the selected agents only."""
    seen: dict[Path, str] = {}
    for a in agent_ids:
        m = SURFACES[a].mcp
        if m:
            seen.setdefault(m.path(project_root), m.key)
    return list(seen.items())
