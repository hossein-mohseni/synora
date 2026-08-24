from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from synora.constants import MANAGED_END, MANAGED_START, STACK_VERSION


def manifest_path(project_root: Path) -> Path:
    return project_root / ".ai-stack" / "manifest.json"


def read_manifest(project_root: Path) -> dict[str, Any] | None:
    path = manifest_path(project_root)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def is_installed(project_root: Path) -> bool:
    m = read_manifest(project_root)
    return bool(m and m.get("version") == STACK_VERSION)


def flow_hash(agents_md: Path) -> str:
    """Hash only the managed AI-STACK block (matches INSTALL.md Phase 18)."""
    if not agents_md.exists():
        return ""
    text = agents_md.read_text(encoding="utf-8")
    pattern = re.escape(MANAGED_START) + r"[\s\S]*?" + re.escape(MANAGED_END)
    match = re.search(pattern, text)
    payload = match.group(0) if match else text
    return hashlib.sha256(payload.encode()).hexdigest()


def write_manifest(
    project_root: Path,
    *,
    host: str,
    tools: dict[str, str],
    src_roots: list[str],
    selected_agents: list[str] | None = None,
) -> None:
    agents = project_root / "AGENTS.md"
    data = {
        "version": STACK_VERSION,
        "installedAt": datetime.now(timezone.utc).isoformat(),
        "host": host,
        "tools": tools,
        "flowHash": flow_hash(agents),
        "srcRoots": src_roots,
        "installer": "synora-cli",
    }
    if selected_agents is not None:
        data["selectedAgents"] = selected_agents
    path = manifest_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
