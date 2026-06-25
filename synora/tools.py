from __future__ import annotations

from pathlib import Path

from synora.utils import run, which
from synora.workspace import WorkspaceInfo


def _tool_version(cmd: str, version_flag: str = "--version") -> str:
    try:
        r = run([cmd, version_flag], capture=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.strip().split("\n")[0]
    except Exception:
        pass
    return "unknown"


def install_python_tool(name: str, pip_name: str | None = None) -> bool:
    pkg = pip_name or name
    if which(name):
        try:
            run(["uv", "tool", "upgrade", pkg], capture=True, timeout=45)
        except Exception:
            pass
        return True
    for cmd in (
        ["uv", "tool", "install", pkg],
        ["pipx", "install", pkg],
        ["pip", "install", "--upgrade", "--break-system-packages", pkg],
    ):
        if not which(cmd[0]):
            continue
        try:
            r = run(cmd, capture=True, timeout=60)
            if r.returncode == 0:
                return True
        except Exception:
            continue
    return False


def install_tools(ws: WorkspaceInfo, *, dry_run: bool = False, skip_tools: bool = False) -> dict[str, str]:
    versions: dict[str, str] = {}
    if skip_tools:
        for name in ("codebase-memory-mcp", "graphify", "semble", "headroom", "rtk", "agent-browser"):
            versions[name] = _tool_version(name) if which(name) else "skipped"
        return versions
    steps = [
        ("codebase-memory-mcp", lambda: install_python_tool("codebase-memory-mcp")),
        ("graphify", lambda: install_python_tool("graphify", "graphifyy")),
        ("semble", lambda: install_python_tool("semble")),
        ("headroom", lambda: _install_headroom(ws)),
        ("rtk", lambda: _install_rtk()),
        ("agent-browser", lambda: _install_agent_browser()),
    ]
    for name, fn in steps:
        if dry_run:
            versions[name] = "dry-run"
            continue
        try:
            ok = fn()
            versions[name] = _tool_version(name) if ok else "missing"
        except Exception:
            versions[name] = "error"
    if not dry_run:
        try:
            _index_codebase(ws.project_root)
        except Exception:
            pass
        try:
            _build_graphs(ws)
        except Exception:
            pass
        try:
            _warm_semble()
        except Exception:
            pass
    return versions


def _install_headroom(ws: WorkspaceInfo) -> bool:
    if not which("npm"):
        return False
    try:
        if (ws.project_root / "package.json").exists():
            run([ws.pkg_mgr, "install", "--save-dev", "headroom-ai@latest"], cwd=ws.project_root, capture=True, timeout=180)
            return True
        run(["npm", "install", "-g", "headroom-ai@latest"], capture=True, timeout=180)
        return True
    except Exception:
        return False


def _install_rtk() -> bool:
    if which("rtk"):
        return True
    if which("npm"):
        try:
            run(["npm", "install", "-g", "@rtk-ai/rtk@latest"], capture=True, timeout=180)
            return which("rtk") is not None
        except Exception:
            return False
    return False


def _install_agent_browser() -> bool:
    if which("agent-browser"):
        return True
    if which("npm"):
        try:
            run(["npm", "install", "-g", "agent-browser@latest"], capture=True, timeout=180)
            if which("agent-browser"):
                run(["agent-browser", "install"], capture=True, timeout=120)
                return True
        except Exception:
            return False
    return False


def _index_codebase(root: Path) -> None:
    if which("codebase-memory-mcp"):
        try:
            run(["codebase-memory-mcp", "index", "--path", "."], cwd=root, capture=True, timeout=300)
        except Exception:
            pass


def _domain_dir(src_root: str) -> str:
    if src_root in (".", "./"):
        return "root"
    return src_root.replace("./", "").replace("/", "-")


def _build_graphs(ws: WorkspaceInfo) -> None:
    if not which("graphify"):
        return
    for src in ws.src_roots:
        domain = _domain_dir(src)
        out = ws.project_root / "graphify-out" / domain
        out.mkdir(parents=True, exist_ok=True)
        src_path = ws.project_root / src if src != "." else ws.project_root
        try:
            run(["graphify", str(src_path), "--output", str(out)], cwd=ws.project_root, capture=True, timeout=120)
        except Exception:
            pass
        if not (out / "graph.json").exists():
            try:
                run(["graphify", "update", str(src_path), "--no-cluster"], cwd=ws.project_root, capture=True, timeout=120)
            except Exception:
                pass


def _warm_semble() -> None:
    if which("semble"):
        try:
            run(["semble", "search", ".", "--top-k", "1"], capture=True, timeout=60)
        except Exception:
            pass
