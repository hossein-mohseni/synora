from __future__ import annotations

import json
from pathlib import Path

from synora.templates import ENV_EXAMPLE_BLOCK, GITIGNORE_LINES, SEMBLEIGNORE_LINES
from synora.utils import append_line_if_missing, home, upsert_managed_block


def scaffold(project_root: Path, *, dry_run: bool = False) -> None:
    dirs = [
        ".ai-stack",
        ".ai-cache/graph",
        "screenshots",
        "graphify-out",
        ".cursor/rules",
        ".windsurf/rules",
        ".github",
        ".github/instructions",
    ]
    if dry_run:
        return
    for d in dirs:
        (project_root / d).mkdir(parents=True, exist_ok=True)
    for line in GITIGNORE_LINES:
        append_line_if_missing(project_root / ".gitignore", line)
    for line in SEMBLEIGNORE_LINES:
        append_line_if_missing(project_root / ".sembleignore", line)
    env_path = project_root / ".env.example"
    upsert_managed_block(env_path, ENV_EXAMPLE_BLOCK)
    _ensure_path_in_shell_rc()


def _ensure_path_in_shell_rc() -> None:
    line = 'export PATH="$HOME/.local/bin:$PATH"'
    for rc in (home() / ".bashrc", home() / ".zshrc"):
        if rc.exists():
            text = rc.read_text(encoding="utf-8")
            if ".local/bin" not in text:
                rc.write_text(text.rstrip() + "\n" + line + "\n", encoding="utf-8")


def merge_npm_scripts(project_root: Path, *, dry_run: bool = False) -> None:
    pkg_path = project_root / "package.json"
    if not pkg_path.exists() or dry_run:
        return
    scripts = {
        "ai:status": "node ai-stack-orchestrator.js status",
        "ai:index": "codebase-memory-mcp index --path . && node ai-stack-orchestrator.js status",
        "ai:rebuild-all-graphs": "node ai-stack-orchestrator.js rebuild",
        "ai:rebuild": "node ai-stack-orchestrator.js rebuild",
        "ai:graph-full": "node ai-stack-orchestrator.js rebuild-full",
        "ai:semble": "node ai-stack-orchestrator.js semble",
        "ai:logs": "tail -30 .ai-cache/stack.log 2>/dev/null || echo 'no logs'",
        "browser:smoke": "agent-browser open http://localhost:3000 && agent-browser snapshot -i && agent-browser close",
        "browser:restart": "agent-browser daemon stop; agent-browser daemon start",
    }
    data = json.loads(pkg_path.read_text(encoding="utf-8"))
    data.setdefault("scripts", {}).update(scripts)
    pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
