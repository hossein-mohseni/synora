from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from synora.utils import run, which
from synora.workspace import WorkspaceInfo

if TYPE_CHECKING:
    from rich.console import Console


def _tool_version(cmd: str, version_flag: str = "--version") -> str:
    try:
        r = run([cmd, version_flag], capture=True, timeout=30)
        if r.returncode == 0 and r.stdout:
            return r.stdout.strip().split("\n")[0]
    except Exception:
        pass
    return "unknown"


def _log(console: Console | None, msg: str, *, style: str = "") -> None:
    if console:
        console.print(msg, style=style or None)


def _status(console: Console | None, ok: bool, detail: str) -> None:
    if not console:
        return
    mark = "[green]OK[/green]" if ok else "[yellow]SKIP[/yellow]"
    console.print(f"    {mark} {detail}")


def _run_visible(
    console: Console | None,
    cmd: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 300,
) -> bool:
    label = " ".join(cmd)
    _log(console, f"    [dim]$ {label}[/dim]")
    try:
        r = run(cmd, cwd=cwd, capture=False, timeout=timeout)
        return r.returncode == 0
    except Exception as exc:
        _log(console, f"    [red]failed:[/red] {exc}")
        return False


def install_python_tool(
    name: str,
    console: Console | None,
    *,
    pip_name: str | None = None,
    phase: int,
) -> bool:
    pkg = pip_name or name
    _log(console, f"\n[cyan]Phase {phase}[/cyan] [bold]{name}[/bold]")

    if which(name):
        _log(console, "    already installed - upgrading if possible...")
        if which("uv"):
            _run_visible(console, ["uv", "tool", "upgrade", pkg], timeout=120)
        _status(console, True, _tool_version(name))
        return True

    installers: list[tuple[str, list[str]]] = []
    if which("uv"):
        installers.append(("uv", ["uv", "tool", "install", pkg]))
    if which("pipx"):
        installers.append(("pipx", ["pipx", "install", pkg]))
    if which("pip"):
        installers.append(("pip", ["pip", "install", "--upgrade", "--break-system-packages", pkg]))

    if not installers:
        _status(console, False, "no Python installer (uv/pipx/pip) in PATH")
        return False

    for label, cmd in installers:
        _log(console, f"    installing via {label}...")
        if _run_visible(console, cmd, timeout=300):
            if which(name):
                _status(console, True, _tool_version(name))
                return True
        _log(console, f"    [yellow]{label} attempt did not succeed, trying next...[/yellow]")

    _status(console, False, f"{name} not available after install attempts")
    return False


def install_tools(
    ws: WorkspaceInfo,
    *,
    dry_run: bool = False,
    skip_tools: bool = False,
    console: Console | None = None,
) -> dict[str, str]:
    versions: dict[str, str] = {}

    if skip_tools:
        _log(console, "\n[cyan]Phase 3-8[/cyan] [dim]skipped (--skip-tools)[/dim]")
        for name in ("codebase-memory-mcp", "graphify", "semble", "headroom", "rtk", "agent-browser"):
            versions[name] = _tool_version(name) if which(name) else "skipped"
        return versions

    if dry_run:
        _log(console, "\n[cyan]Phase 3-8[/cyan] [dim]dry-run - would install:[/dim]")
        for phase, name in (
            (3, "codebase-memory-mcp"),
            (4, "graphify"),
            (5, "semble"),
            (6, "headroom"),
            (7, "rtk"),
            (8, "agent-browser"),
        ):
            _log(console, f"  Phase {phase}: {name}")
        for name in ("codebase-memory-mcp", "graphify", "semble", "headroom", "rtk", "agent-browser"):
            versions[name] = "dry-run"
        return versions

    _log(console, "\n[bold]Installing stack tools (phases 3-8)[/bold]")

    # Phase 3
    ok = install_python_tool("codebase-memory-mcp", console, phase=3)
    versions["codebase-memory-mcp"] = _tool_version("codebase-memory-mcp") if ok else "missing"
    if ok and which("codebase-memory-mcp"):
        _log(console, "    indexing codebase...")
        if _run_visible(console, ["codebase-memory-mcp", "index", "--path", "."], cwd=ws.project_root, timeout=300):
            _status(console, True, "codebase indexed")
        else:
            _status(console, False, "index failed (non-fatal)")

    # Phase 4
    ok = install_python_tool("graphify", console, pip_name="graphifyy", phase=4)
    versions["graphify"] = _tool_version("graphify") if ok else "missing"
    if ok and which("graphify"):
        for src in ws.src_roots:
            domain = _domain_dir(src)
            _log(console, f"    building graph for [bold]{src}[/bold] -> graphify-out/{domain}/")
            out = ws.project_root / "graphify-out" / domain
            out.mkdir(parents=True, exist_ok=True)
            src_path = ws.project_root / src if src != "." else ws.project_root
            built = _run_visible(
                console,
                ["graphify", str(src_path), "--output", str(out)],
                cwd=ws.project_root,
                timeout=180,
            )
            if not built and not (out / "graph.json").exists():
                built = _run_visible(
                    console,
                    ["graphify", "update", str(src_path), "--no-cluster"],
                    cwd=ws.project_root,
                    timeout=180,
                )
            _status(console, (out / "graph.json").exists(), f"graph {domain}")

    # Phase 5
    ok = install_python_tool("semble", console, phase=5)
    versions["semble"] = _tool_version("semble") if which("semble") else ("missing" if not ok else "unknown")
    if which("semble"):
        _log(console, "    warming semble index...")
        if _run_visible(console, ["semble", "search", ".", "--top-k", "1"], cwd=ws.project_root, timeout=120):
            _status(console, True, "semble warmed")
        else:
            _status(console, False, "semble warmup skipped")

    # Phase 6
    _log(console, f"\n[cyan]Phase 6[/cyan] [bold]headroom[/bold]")
    versions["headroom"] = _install_headroom(ws, console)

    # Phase 7
    _log(console, f"\n[cyan]Phase 7[/cyan] [bold]rtk[/bold]")
    versions["rtk"] = _install_rtk(console)

    # Phase 8
    _log(console, f"\n[cyan]Phase 8[/cyan] [bold]agent-browser[/bold]")
    versions["agent-browser"] = _install_agent_browser(console)

    return versions


def _install_headroom(ws: WorkspaceInfo, console: Console | None) -> str:
    if not which("npm"):
        _status(console, False, "npm not found - behavioral fallback active")
        return "missing"
    if (ws.project_root / "package.json").exists():
        _log(console, f"    installing headroom-ai via {ws.pkg_mgr} (dev dependency)...")
        ok = _run_visible(
            console,
            [ws.pkg_mgr, "install", "--save-dev", "headroom-ai@latest"],
            cwd=ws.project_root,
            timeout=300,
        )
    else:
        _log(console, "    installing headroom-ai globally via npm...")
        ok = _run_visible(console, ["npm", "install", "-g", "headroom-ai@latest"], timeout=300)
    _status(console, ok, "headroom-ai")
    return "installed" if ok else "missing"


def _install_rtk(console: Console | None) -> str:
    if which("rtk"):
        _status(console, True, _tool_version("rtk"))
        return _tool_version("rtk")
    if not which("npm"):
        _status(console, False, "npm not found - behavioral fallback active")
        return "missing"
    _log(console, "    installing @rtk-ai/rtk globally...")
    ok = _run_visible(console, ["npm", "install", "-g", "@rtk-ai/rtk@latest"], timeout=300)
    if which("rtk"):
        ver = _tool_version("rtk")
        _status(console, True, ver)
        return ver
    _status(console, ok, "rtk")
    return "missing"


def _install_agent_browser(console: Console | None) -> str:
    if which("agent-browser"):
        ver = _tool_version("agent-browser")
        _status(console, True, ver)
        return ver
    if not which("npm"):
        _status(console, False, "npm not found")
        return "missing"
    _log(console, "    installing agent-browser globally...")
    ok = _run_visible(console, ["npm", "install", "-g", "agent-browser@latest"], timeout=300)
    if which("agent-browser"):
        _log(console, "    installing browser engine...")
        _run_visible(console, ["agent-browser", "install"], timeout=180)
        ver = _tool_version("agent-browser")
        _status(console, True, ver)
        return ver
    _status(console, ok, "agent-browser")
    return "missing"


def _domain_dir(src_root: str) -> str:
    if src_root in (".", "./"):
        return "root"
    return src_root.replace("./", "").replace("/", "-")
