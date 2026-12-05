from __future__ import annotations

from pathlib import Path

from synora.claude import write_claude_payload
from synora.surfaces import SURFACES
from synora.templates import RULES, agents_block, claude_pointer_block, pointer_block
from synora.utils import home, upsert_managed_block
from synora.workspace import WorkspaceInfo


def write_agent_files(
    project_root: Path, ws: WorkspaceInfo, agent_ids: list[str], *, dry_run: bool = False
) -> list[Path]:
    """Write policy/rules ONLY for the selected agents (see synora.surfaces). Returns paths touched."""
    touched: list[Path] = []
    block = agents_block(ws.src_roots)
    for aid in agent_ids:
        s = SURFACES[aid]
        if s.policy_file:
            path = project_root / s.policy_file
            if path not in touched:
                touched.append(path)
                if not dry_run:
                    upsert_managed_block(path, block)
        if s.rules:
            touched.extend(_write_rules(project_root, s.rules, dry_run))
        if s.claude:
            touched.append(project_root / "CLAUDE.md")
            if not dry_run:
                upsert_managed_block(project_root / "CLAUDE.md", claude_pointer_block())
            touched.extend(Path(p) for p in write_claude_payload(project_root, dry_run=dry_run))
    return touched


def _write_rules(project_root: Path, kind: str, dry_run: bool) -> list[Path]:
    out: list[Path] = []
    for filename, (body, always) in RULES.items():
        if kind == "cursor":
            desc = body.strip().splitlines()[0].lstrip("# ").strip()
            path = project_root / ".cursor" / "rules" / filename.replace(".md", ".mdc")
            content = f"---\ndescription: {desc}\nalwaysApply: {str(always).lower()}\n---\n{body.strip()}\n"
        else:  # windsurf
            path = project_root / ".windsurf" / "rules" / filename
            content = body.strip() + "\n"
        out.append(path)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return out


def write_global_pointers(agent_ids: list[str], *, dry_run: bool = False) -> list[Path]:
    """Optional --globals: user-level pointer files, selected agents only."""
    written: list[Path] = []
    for aid in agent_ids:
        rel = SURFACES[aid].global_pointer
        if not rel:
            continue
        path = home() / rel
        written.append(path)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            upsert_managed_block(path, claude_pointer_block() if aid == "claude-code" else pointer_block())
    return written
