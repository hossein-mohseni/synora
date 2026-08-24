from __future__ import annotations

from pathlib import Path

from synora.templates import RULES, agents_block, pointer_block
from synora.utils import home, upsert_managed_block
from synora.workspace import WorkspaceInfo


def write_agents_md(project_root: Path, ws: WorkspaceInfo, *, dry_run: bool = False) -> None:
    path = project_root / "AGENTS.md"
    block = agents_block(ws.src_roots)
    if dry_run:
        return
    upsert_managed_block(path, block)


def write_pointer_files(project_root: Path, *, dry_run: bool = False) -> None:
    block = pointer_block()
    targets = [
        project_root / "CLAUDE.md",
        project_root / "GEMINI.md",
        project_root / ".github" / "copilot-instructions.md",
        project_root / ".windsurfrules",
        project_root / ".clinerules",
    ]
    if dry_run:
        return
    for path in targets:
        upsert_managed_block(path, block)


def write_global_pointers(*, dry_run: bool = False) -> list[Path]:
    """Optional Phase 11 globals — user-level pointers so flow is on by default."""
    block = pointer_block()
    targets = [
        home() / ".claude" / "CLAUDE.md",
        home() / ".codex" / "AGENTS.md",
        home() / ".gemini" / "GEMINI.md",
    ]
    written: list[Path] = []
    if dry_run:
        return targets
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        upsert_managed_block(path, block)
        written.append(path)
    return written


def write_shared_rules(project_root: Path, *, dry_run: bool = False) -> None:
    if dry_run:
        return
    rules_dir = project_root / ".ai-stack" / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    for filename, (body, always) in RULES.items():
        canonical = rules_dir / filename
        canonical.write_text(body.strip() + "\n", encoding="utf-8")
        _fan_out_rule(project_root, filename, body, always)


def _fan_out_rule(project_root: Path, filename: str, body: str, always_apply: bool) -> None:
    stem = filename.replace(".md", "")
    desc = stem.replace("-", " ").title()
    mdc_body = (
        f"---\ndescription: {desc}\nalwaysApply: {str(always_apply).lower()}\n---\n"
        f"{body.strip()}\n"
    )
    targets = [
        (project_root / ".cursor" / "rules" / f"{stem}.mdc", mdc_body),
        (project_root / ".windsurf" / "rules" / filename, body.strip() + "\n"),
        (project_root / ".github" / "instructions" / f"{stem}.instructions.md", body.strip() + "\n"),
    ]
    for path, content in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
