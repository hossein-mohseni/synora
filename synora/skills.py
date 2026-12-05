from __future__ import annotations

import re
from pathlib import Path

from synora.claude import check_claude_payload
from synora.surfaces import SURFACES
from synora.templates import RULES
from synora.utils import count_managed_blocks

# Behavioral / pipeline skills that must appear in every policy file (case-insensitive).
PIPELINE_SKILLS: tuple[tuple[str, str], ...] = (
    ("codebase-memory", r"codebase-memory"),
    ("graphify", r"graphify"),
    ("semble", r"semble"),
    ("rtk", r"\brtk\b"),
    ("agent-browser", r"agent-browser"),
    ("prompt-master", r"prompt master|prompt-master"),
    ("ponytail", r"ponytail"),
    ("caveman", r"caveman"),
    ("grill-me", r"grill"),
    ("pre-mortem", r"pre-?mortem|premortem"),
)

# Unique marker substring expected inside each rule body (sanity, not full hash).
RULE_MARKERS: dict[str, str] = {
    "prompt-master.md": "received → classified",
    "engineering.md": "caveman ultra + ponytail ultra",
    "modes.md": "caveman ultra always active",
    "source.md": "on demand",
    "git.md": "find_dead_code",
    "browser.md": "never Playwright",
    "ponytail.md": "YAGNI",
    "grill.md": "complex only",
    "premortem.md": "BLOCK completion",
}

def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def check_policy_file(root: Path, rel: str) -> list[tuple[str, bool, str]]:
    """A self-contained policy file (AGENTS.md, GEMINI.md, ...): one managed block naming every skill."""
    path = root / rel
    if not path.is_file():
        return [(f"policy:{rel}", False, f"missing {rel}")]
    text = _read(path)
    blocks = count_managed_blocks(text)
    out = [(f"policy:{rel}", blocks == 1, f"{rel}: exactly one managed block" if blocks == 1 else f"{rel}: managed blocks={blocks} (expected 1)")]
    for name, pattern in PIPELINE_SKILLS:
        ok = bool(re.search(pattern, text, re.I))
        out.append((f"policy:{rel}:{name}", ok, f"{rel} mentions {name}" if ok else f"{rel} missing {name}"))
    return out


def check_rules_dir(root: Path, kind: str) -> list[tuple[str, bool, str]]:
    """Native rules dir for cursor (.mdc, alwaysApply honoured) or windsurf (.md)."""
    out: list[tuple[str, bool, str]] = []
    for filename, (_body, always) in RULES.items():
        stem = filename.replace(".md", "")
        marker = RULE_MARKERS.get(filename, stem).lower()
        rel = f".cursor/rules/{stem}.mdc" if kind == "cursor" else f".windsurf/rules/{filename}"
        text = _read(root / rel)
        flag = f"alwaysapply:{str(always).lower()}"
        if not text.strip():
            out.append((f"rule:{stem}:{kind}", False, f"missing {rel}"))
        elif kind == "cursor" and flag not in re.sub(r"\s+", "", text.lower()):
            out.append((f"rule:{stem}:{kind}", False, f"{rel} wrong alwaysApply (expected {always})"))
        elif marker not in text.lower():
            out.append((f"rule:{stem}:{kind}", False, f"{rel} missing marker {marker!r}"))
        else:
            out.append((f"rule:{stem}:{kind}", True, rel))
    return out


def check_claude_pointer(root: Path) -> list[tuple[str, bool, str]]:
    text = _read(root / "CLAUDE.md")
    ok = count_managed_blocks(text) == 1 and ".claude/rules" in text
    return [("pointer:CLAUDE.md", ok, "CLAUDE.md -> .claude/rules" if ok else "CLAUDE.md missing/invalid managed pointer to .claude/rules")]


def verify_skills(project_root: Path, agent_ids: list[str]) -> list[tuple[str, bool, str]]:
    """Double-check ONLY the files owned by the selected agents (see synora.surfaces)."""
    root = project_root.resolve()
    out: list[tuple[str, bool, str]] = []
    seen: set[str] = set()
    for aid in agent_ids:
        s = SURFACES[aid]
        if s.policy_file and s.policy_file not in seen:
            seen.add(s.policy_file)
            out.extend(check_policy_file(root, s.policy_file))
        if s.rules:
            out.extend(check_rules_dir(root, s.rules))
        if s.claude:
            out.extend(check_claude_pointer(root))
            out.extend(check_claude_payload(root))
    return out


def skills_summary(results: list[tuple[str, bool, str]]) -> tuple[int, int, list[str]]:
    ok_n = sum(1 for _, ok, _ in results if ok)
    bad = [detail for _, ok, detail in results if not ok]
    return ok_n, len(results), bad