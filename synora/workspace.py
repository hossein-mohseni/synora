from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

CODE_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs", ".java",
    ".rb", ".php", ".cs", ".kt", ".swift", ".c", ".cpp", ".h",
}

SKIP_PARTS = {".git", "node_modules", "vendor", "dist", "build", "out", ".venv", "venv"}


@dataclass
class WorkspaceInfo:
    project_root: Path
    pkg_mgr: str = "npm"
    has_node: bool = False
    has_python: bool = False
    has_go: bool = False
    has_rust: bool = False
    has_java: bool = False
    has_ruby: bool = False
    has_php: bool = False
    has_dotnet: bool = False
    src_roots: list[str] = field(default_factory=lambda: ["."])


def discover_workspace(project_root: Path) -> WorkspaceInfo:
    root = project_root.resolve()
    info = WorkspaceInfo(project_root=root)

    if (root / "pnpm-lock.yaml").exists():
        info.pkg_mgr = "pnpm"
    elif (root / "yarn.lock").exists():
        info.pkg_mgr = "yarn"
    elif (root / "bun.lockb").exists():
        info.pkg_mgr = "bun"
    elif (root / "package.json").exists():
        info.pkg_mgr = "npm"

    info.has_node = (root / "package.json").exists()
    info.has_python = (
        bool(list(root.glob("requirements*.txt")))
        or (root / "setup.py").exists()
        or (root / "pyproject.toml").exists()
    )
    info.has_go = (root / "go.mod").exists()
    info.has_rust = (root / "Cargo.toml").exists()
    info.has_java = any(root.glob(p) for p in ("pom.xml", "build.gradle", "build.gradle.kts"))
    info.has_ruby = (root / "Gemfile").exists()
    info.has_php = (root / "composer.json").exists()
    info.has_dotnet = bool(list(root.glob("*.sln")) or list(root.glob("*.csproj")))

    scored: list[tuple[int, str]] = []
    for d in root.iterdir():
        if not d.is_dir() or d.name in SKIP_PARTS or d.name.startswith("."):
            continue
        count = 0
        for f in d.rglob("*"):
            if not f.is_file():
                continue
            if any(p in f.parts for p in SKIP_PARTS):
                continue
            if f.suffix.lower() in CODE_EXTS:
                count += 1
                if count >= 50:
                    break
        if count > 0:
            rel = str(d.relative_to(root))
            scored.append((count, rel if rel != "." else "."))

    if not scored:
        for f in root.iterdir():
            if f.is_file() and f.suffix.lower() in CODE_EXTS:
                scored.append((1, "."))
                break

    scored.sort(key=lambda x: -x[0])
    info.src_roots = [r for _, r in scored[:6]] or ["."]
    return info
