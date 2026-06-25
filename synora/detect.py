from __future__ import annotations

import os

from synora.utils import which


def detect_host() -> str:
    host = "unknown"
    if os.environ.get("CLAUDECODE") or which("claude"):
        host = "claude-code"
    if os.environ.get("CURSOR_AGENT") or which("cursor-agent"):
        host = "cursor"
    if os.environ.get("CODEX_SANDBOX") or which("codex"):
        host = "codex"
    if which("gemini"):
        host = "gemini"
    if which("antigravity"):
        host = "antigravity"
    if which("copilot"):
        host = "copilot"
    return host


def detect_host_with_fallback(project_root) -> str:
    from pathlib import Path

    root = Path(project_root)
    host = detect_host()
    if host == "unknown" and (root / ".github").is_dir():
        host = "copilot"
    return host
