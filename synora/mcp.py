from __future__ import annotations

import json
import re
from pathlib import Path

from synora.constants import MANAGED_END, MANAGED_START
from synora.utils import home, upsert_managed_block


def _mcp_servers(use_servers_schema: bool = False) -> dict:
    stdio = {"type": "stdio"} if use_servers_schema else {}
    return {
        "codebase-memory": {
            **stdio,
            "command": "codebase-memory-mcp",
            "args": ["serve"],
        },
        "semble": {
            **stdio,
            "command": "uvx",
            "args": ["--from", "semble[mcp]", "semble", "mcp"],
        },
    }


def merge_mcp_json(path: Path, key: str = "mcpServers") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    use_servers = key == "servers"
    servers = _mcp_servers(use_servers_schema=use_servers)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    bucket = data.setdefault(key, {})
    for name, cfg in servers.items():
        bucket[name] = cfg
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def merge_codex_toml(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    block = """
# >>> AI-STACK v4 (managed) >>>
[mcp_servers.codebase-memory]
command = "codebase-memory-mcp"
args = ["serve"]

[mcp_servers.semble]
command = "uvx"
args = ["--from", "semble[mcp]", "semble", "mcp"]
# <<< AI-STACK v4 <<<
""".strip()
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        content = ""
    if MANAGED_START in content:
        pattern = re.escape(MANAGED_START) + r"[\s\S]*?" + re.escape(MANAGED_END)
        content = re.sub(pattern, block, content)
    else:
        content = (content.rstrip() + "\n\n" if content.strip() else "") + block + "\n"
    path.write_text(content, encoding="utf-8")


def register_all_mcp(project_root: Path, *, dry_run: bool = False) -> list[str]:
    targets = [
        (project_root / ".mcp.json", "mcpServers"),
        (home() / ".cursor" / "mcp.json", "mcpServers"),
        (home() / ".gemini" / "settings.json", "mcpServers"),
        (project_root / ".vscode" / "mcp.json", "servers"),
        (project_root / ".ai-stack" / "mcp.antigravity.json", "mcpServers"),
    ]
    written: list[str] = []
    for path, key in targets:
        if dry_run:
            written.append(str(path))
            continue
        if key == "servers":
            merge_mcp_json(path, key)
        elif path.suffix == ".toml":
            merge_codex_toml(path)
        else:
            merge_mcp_json(path, key)
        written.append(str(path))
    codex = home() / ".codex" / "config.toml"
    if not dry_run:
        merge_codex_toml(codex)
    written.append(str(codex))
    return written


def mcp_has_servers(path: Path) -> bool:
    if not path.exists():
        return False
    if path.suffix == ".toml":
        text = path.read_text(encoding="utf-8")
        return "codebase-memory" in text and "semble" in text
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    for key in ("mcpServers", "servers"):
        bucket = data.get(key, {})
        if "codebase-memory" in bucket and "semble" in bucket:
            return True
    return False
