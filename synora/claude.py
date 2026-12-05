"""Claude Code policy payload: hooks, rules, subagents, skills and the node engine in `.claude/`.

Source of truth is `synora/payload/claude/` (real files, directly testable); this module only
copies them into a workspace and merges `settings.json` without touching foreign keys.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from synora.utils import append_line_if_missing, which

PAYLOAD_ROOT = Path(__file__).parent / "payload" / "claude"
HOOK_MARK = ".claude/synora/hook.mjs"
HOOK_EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop", "Stop")
MODEL_ALIASES = {"opus", "sonnet", "haiku"}
# Written once, then owned by the user (gate commands, GitHub account guard).
USER_OWNED = {"settings.json", "synora.config.json"}


def _managed_files() -> list[Path]:
    return sorted(p.relative_to(PAYLOAD_ROOT) for p in PAYLOAD_ROOT.rglob("*") if p.is_file() and p.name not in USER_OWNED)


def _is_synora_entry(entry: dict) -> bool:
    return any(HOOK_MARK in " ".join(h.get("args", []) + [h.get("command", "")]) for h in entry.get("hooks", []))


def merge_settings(path: Path) -> None:
    """Replace Synora's hook entries, keep everything else the user configured."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    ours = json.loads((PAYLOAD_ROOT / "settings.json").read_text(encoding="utf-8"))["hooks"]
    hooks = data.setdefault("hooks", {})
    for event, entries in ours.items():
        kept = [e for e in hooks.get(event, []) if not _is_synora_entry(e)]
        hooks[event] = kept + entries
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def write_claude_payload(project_root: Path, *, dry_run: bool = False) -> list[str]:
    dest = project_root / ".claude"
    written = [str(dest / rel) for rel in _managed_files()]
    if dry_run:
        return written
    for rel in _managed_files():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((PAYLOAD_ROOT / rel).read_bytes())
    merge_settings(dest / "settings.json")
    cfg = dest / "synora.config.json"
    if not cfg.exists():
        cfg.write_bytes((PAYLOAD_ROOT / "synora.config.json").read_bytes())
    append_line_if_missing(project_root / ".gitignore", ".claude/state/")
    return written


def _frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return {}
    return dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line and not line.startswith((" ", "-")))


def check_claude_payload(project_root: Path) -> list[tuple[str, bool, str]]:
    """Validate hooks/rules/agents/skills on disk against the packaged payload (drift = FAIL)."""
    root = project_root.resolve()
    out: list[tuple[str, bool, str]] = []
    out.append(("claude:node", bool(which("node")), "node on PATH (hooks need it)" if which("node") else "node missing: hooks cannot run"))

    drift = [str(rel) for rel in _managed_files()
             if not (root / ".claude" / rel).is_file() or (root / ".claude" / rel).read_bytes() != (PAYLOAD_ROOT / rel).read_bytes()]
    out.append(("claude:payload", not drift, ".claude payload matches package" if not drift else f"missing/drifted: {', '.join(drift[:6])}"))

    try:
        hooks = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
        missing = [e for e in HOOK_EVENTS if not any(_is_synora_entry(x) for x in hooks.get(e, []))]
    except (OSError, json.JSONDecodeError):
        missing = list(HOOK_EVENTS)
    out.append(("claude:hooks", not missing, "all 7 hook events registered" if not missing else f"hook events missing: {', '.join(missing)}"))

    bad = []
    for f in sorted((root / ".claude" / "agents").glob("synora-*.md")):
        if _frontmatter(f.read_text(encoding="utf-8")).get("model", "").strip() not in MODEL_ALIASES:
            bad.append(f.name)
    out.append(("claude:agent-models", not bad, "every synora agent pins an explicit model" if not bad else f"no explicit model: {', '.join(bad)}"))
    return out
