from __future__ import annotations

import re
from pathlib import Path

from synora.constants import MANAGED_END, MANAGED_START
from synora.templates import RULES
from synora.utils import count_managed_blocks

# Behavioral / pipeline skills that must appear in AGENTS.md (case-insensitive).
PIPELINE_SKILLS: tuple[tuple[str, str], ...] = (
    ("codebase-memory", r"codebase-memory"),
    ("graphify", r"graphify"),
    ("semble", r"semble"),
    ("rtk", r"\brtk\b"),
    ("headroom", r"headroom"),
    ("prompt-master", r"prompt-master"),
    ("ponytail", r"ponytail"),
    ("caveman", r"caveman"),
    ("grill-me", r"grill"),
    ("pre-mortem", r"pre-?mortem|premortem"),
)

# Unique marker substring expected inside each rule body (sanity, not full hash).
RULE_MARKERS: dict[str, str] = {
    "modes.md": "caveman ultra always active",
    "source.md": "codebase-memory-mcp + semble",
    "git.md": "find_dead_code",
    "browser.md": "agent-browser",
    "ponytail.md": "YAGNI",
    "grill.md": "ONE question at a time",
    "premortem.md": "TIGERS",
}

POINTER_FILES = (
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".windsurfrules",
    ".clinerules",
)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def check_pipeline_skills(agents_md: Path) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []
    if not agents_md.exists():
        return [("AGENTS.md", False, "AGENTS.md missing")]
    text = _read(agents_md)
    blocks = count_managed_blocks(text)
    if blocks != 1:
        results.append(("AGENTS.md managed block", False, f"managed blocks={blocks} (expected 1)"))
    else:
        results.append(("AGENTS.md managed block", True, "exactly one managed block"))
    for name, pattern in PIPELINE_SKILLS:
        if re.search(pattern, text, re.I):
            results.append((f"pipeline:{name}", True, f"AGENTS.md mentions {name}"))
        else:
            results.append((f"pipeline:{name}", False, f"AGENTS.md missing {name}"))
    return results


def check_rule_fanout(project_root: Path) -> list[tuple[str, bool, str]]:
    """Double-check every RULES entry on disk + Cursor/Windsurf/GitHub fan-out."""
    root = project_root.resolve()
    results: list[tuple[str, bool, str]] = []
    for filename, (_body, always) in RULES.items():
        stem = filename.replace(".md", "")
        marker = RULE_MARKERS.get(filename, stem)
        canonical = root / ".ai-stack" / "rules" / filename
        cursor = root / ".cursor" / "rules" / f"{stem}.mdc"
        windsurf = root / ".windsurf" / "rules" / filename
        github = root / ".github" / "instructions" / f"{stem}.instructions.md"

        c_text = _read(canonical)
        if not canonical.is_file() or len(c_text.strip()) < 40:
            results.append((f"rule:{stem}:canonical", False, f"missing/empty {canonical}"))
        elif marker.lower() not in c_text.lower():
            results.append(
                (f"rule:{stem}:canonical", False, f"{filename} missing expected marker {marker!r}")
            )
        else:
            results.append((f"rule:{stem}:canonical", True, f".ai-stack/rules/{filename}"))

        mdc = _read(cursor)
        if not cursor.is_file():
            results.append((f"rule:{stem}:cursor", False, f"missing {cursor}"))
        else:
            normalized = re.sub(r"\s+", "", mdc.lower())
            want = f"alwaysapply:{str(always).lower()}"
            if want not in normalized:
                results.append(
                    (
                        f"rule:{stem}:cursor",
                        False,
                        f"{stem}.mdc wrong alwaysApply (expected {always})",
                    )
                )
            elif marker.lower() not in mdc.lower():
                results.append(
                    (f"rule:{stem}:cursor", False, f"{stem}.mdc body missing marker {marker!r}")
                )
            else:
                results.append(
                    (f"rule:{stem}:cursor", True, f".cursor/rules/{stem}.mdc (alwaysApply={always})")
                )

        if not windsurf.is_file() or len(_read(windsurf).strip()) < 20:
            results.append((f"rule:{stem}:windsurf", False, f"missing {windsurf}"))
        else:
            results.append((f"rule:{stem}:windsurf", True, f".windsurf/rules/{filename}"))

        if not github.is_file() or len(_read(github).strip()) < 20:
            results.append((f"rule:{stem}:github", False, f"missing {github}"))
        else:
            results.append((f"rule:{stem}:github", True, f".github/instructions/{stem}.instructions.md"))

    return results


def check_pointer_skills(project_root: Path) -> list[tuple[str, bool, str]]:
    root = project_root.resolve()
    results: list[tuple[str, bool, str]] = []
    for rel in POINTER_FILES:
        path = root / rel
        text = _read(path)
        if not path.exists():
            results.append((f"pointer:{rel}", False, f"missing {rel}"))
            continue
        if MANAGED_START not in text or MANAGED_END not in text:
            results.append((f"pointer:{rel}", False, f"{rel} missing managed block"))
        elif count_managed_blocks(text) != 1:
            results.append(
                (f"pointer:{rel}", False, f"{rel} managed blocks={count_managed_blocks(text)}")
            )
        elif "AGENTS.md" not in text:
            results.append((f"pointer:{rel}", False, f"{rel} does not point to AGENTS.md"))
        else:
            results.append((f"pointer:{rel}", True, f"{rel} -> AGENTS.md"))
    return results


def verify_skills(project_root: Path) -> list[tuple[str, bool, str]]:
    """Full skills double-check: pipeline + rules fan-out + pointers."""
    root = project_root.resolve()
    out: list[tuple[str, bool, str]] = []
    out.extend(check_pipeline_skills(root / "AGENTS.md"))
    out.extend(check_rule_fanout(root))
    out.extend(check_pointer_skills(root))
    return out


def skills_summary(results: list[tuple[str, bool, str]]) -> tuple[int, int, list[str]]:
    ok_n = sum(1 for _, ok, _ in results if ok)
    bad = [detail for _, ok, detail in results if not ok]
    return ok_n, len(results), bad
