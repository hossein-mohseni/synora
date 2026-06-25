from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from synora.constants import MANAGED_END, MANAGED_START


def home() -> Path:
    return Path.home()


def augmented_path() -> str:
    local_bin = home() / ".local" / "bin"
    sep = os.pathsep
    return f"{local_bin}{sep}{os.environ.get('PATH', '')}"


def run(
    cmd: list[str] | str,
    *,
    cwd: Path | None = None,
    check: bool = False,
    capture: bool = False,
    timeout: int | None = 300,
) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PATH": augmented_path()}
    kwargs: dict = {
        "cwd": cwd,
        "env": env,
        "check": check,
        "text": True,
        "capture_output": capture,
        "timeout": timeout,
    }
    if isinstance(cmd, str):
        return subprocess.run(cmd, shell=True, **kwargs)
    return subprocess.run(cmd, **kwargs)


def which(name: str) -> str | None:
    return shutil.which(name, path=augmented_path())


def upsert_managed_block(path: Path, block: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        content = ""
    block = block.strip() + "\n"
    pattern = re.escape(MANAGED_START) + r"[\s\S]*?" + re.escape(MANAGED_END)
    if re.search(pattern, content):
        content = re.sub(pattern, block.strip(), content)
    else:
        content = (content.rstrip() + "\n\n" if content.strip() else "") + block
    path.write_text(content, encoding="utf-8")


def count_managed_blocks(content: str) -> int:
    return content.count(MANAGED_START)


def append_line_if_missing(path: Path, line: str) -> None:
    lines: list[str] = []
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
    if line not in lines:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            if lines:
                f.write("\n")
            f.write(line + "\n")
