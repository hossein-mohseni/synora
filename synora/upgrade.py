"""`synora upgrade`: detect installed stack tools, compare with upstream, upgrade/repair, re-sync configs.

Only touches tools that exist (unless --install-missing) and only re-writes config for the agents the
user selected at bootstrap (manifest `selectedAgents`, or --agents).
"""
from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from rich.console import Console
from rich.table import Table

from synora import __version__
from synora.manifest import manifest_path, read_manifest
from synora.utils import run, which

console = Console(soft_wrap=True)
Fetch = Callable[[str], object]
Runner = Callable[[list[str] | str], bool]

SYNORA_REPO = "hossein-mohseni/synora"


@dataclass(frozen=True)
class Tool:
    name: str
    kind: str  # "uv" (python tool) | "npm" | "rtk" (no self-upgrade command)
    pkg: str
    latest: tuple[tuple[str, str], ...]  # ordered (source, ref): pypi | npm | github
    install_sh: str | None = None  # native-binary installer used when the tool is not uv-managed
    post: tuple[str, ...] = ()  # args run on the tool itself after an upgrade


TOOLS: tuple[Tool, ...] = (
    Tool("codebase-memory-mcp", "uv", "codebase-memory-mcp",
         (("github", "DeusData/codebase-memory-mcp"), ("pypi", "codebase-memory-mcp")),
         install_sh="https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh"),
    Tool("graphify", "uv", "graphifyy", (("pypi", "graphifyy"),)),
    Tool("semble", "uv", "semble", (("pypi", "semble"),)),
    Tool("rtk", "rtk", "@rtk-ai/rtk", (("github", "rtk-ai/rtk"),),
         install_sh="https://raw.githubusercontent.com/rtk-ai/rtk/main/install.sh"),
    Tool("agent-browser", "npm", "agent-browser", (("npm", "agent-browser"),), post=("install",)),
)

_FEEDS = {
    "pypi": ("https://pypi.org/pypi/{ref}/json", lambda d: d["info"]["version"]),
    "npm": ("https://registry.npmjs.org/{ref}/latest", lambda d: d["version"]),
    "github": ("https://api.github.com/repos/{ref}/releases/latest", lambda d: d["tag_name"]),
}


@dataclass
class Row:
    tool: Tool
    status: str  # missing | broken | outdated | current | unknown
    installed: str | None = None
    latest: str | None = None


def fetch_json(url: str, timeout: float = 10.0) -> object | None:
    """None on any network/parse failure: upgrade must degrade offline, never crash."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "synora-upgrade"})
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https feeds)
            return json.load(r)
    except Exception:
        return None


def parse_version(text: str | None) -> tuple[int, ...] | None:
    m = re.search(r"\d+(?:\.\d+)+", text or "")
    return tuple(int(x) for x in m.group(0).split(".")) if m else None


def _uv_versions() -> dict[str, str]:
    """{package: version} from `uv tool list` (some tools, e.g. semble, have no --version flag)."""
    if not which("uv"):
        return {}
    try:
        out = run(["uv", "tool", "list"], capture=True, timeout=30).stdout
    except Exception:
        return {}
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^([\w.-]+) v?(\d+(?:\.\d+)+)", out)}


def installed_version(tool: Tool) -> tuple[str, str | None]:
    """('missing'|'broken'|'ok', version). `broken` = on PATH but unusable (e.g. dead uv tool venv)."""
    exe = which(tool.name)
    if not exe:
        return "missing", None
    if tool.kind == "uv" and (v := _uv_versions().get(tool.pkg)):
        return "ok", v
    try:
        r = run([exe, "--version"], capture=True, timeout=30)
    except Exception:
        return "broken", None
    v = parse_version(r.stdout)
    return ("ok", ".".join(map(str, v))) if r.returncode == 0 and v else ("broken", None)

def latest_version(tool: Tool, fetch: Fetch = fetch_json) -> str | None:
    for source, ref in tool.latest:
        url, pick = _FEEDS[source]
        try:
            v = parse_version(str(pick(fetch(url.format(ref=ref)))))
        except Exception:
            continue
        if v:
            return ".".join(map(str, v))
    return None


def survey(fetch: Fetch = fetch_json, probe: Callable[[Tool], tuple[str, str | None]] | None = None) -> list[Row]:
    probe = probe or installed_version
    rows = []
    for t in TOOLS:
        state, inst = probe(t)
        latest = latest_version(t, fetch)
        if state != "ok":
            status = state
        elif latest is None:
            status = "unknown"
        else:
            status = "outdated" if parse_version(inst) < parse_version(latest) else "current"
        rows.append(Row(t, status, inst, latest))
    return rows


def uv_managed(pkg: str) -> bool:
    """True if `uv tool` owns this package (also when its venv is broken and absent from `uv tool list`)."""
    if not which("uv"):
        return False
    try:
        d = run(["uv", "tool", "dir"], capture=True, timeout=30).stdout.strip()
    except Exception:
        return False
    return bool(d) and (Path(d) / pkg).exists()


def upgrade_steps(row: Row, *, uv_owned: bool, have: Callable[[str], bool] = lambda n: bool(which(n))) -> list[list[str] | str]:
    """Commands to upgrade/repair one tool. Empty list = no automatic route (caller prints manual hint)."""
    t, exe = row.tool, which(row.tool.name)
    healthy = row.status in ("outdated", "unknown")
    steps: list[list[str] | str] = []
    if t.kind == "uv" and uv_owned and have("uv"):
        steps.append(["uv", "tool", "upgrade", t.pkg] if healthy else ["uv", "tool", "install", t.pkg, "--reinstall"])
    elif t.kind == "npm" and healthy and exe:
        steps.append([exe, "upgrade"])  # agent-browser detects npm/brew/cargo itself
    elif t.kind == "npm" and have("npm"):
        steps.append(["npm", "install", "-g", f"{t.pkg}@latest"])
    elif t.kind == "rtk" and exe and ".cargo" in exe.replace("\\", "/") and have("cargo"):
        steps.append(["cargo", "install", "--git", "https://github.com/rtk-ai/rtk", "--force"])
    elif t.install_sh and have("curl") and have("bash"):
        steps.append(f'curl -fsSL "{t.install_sh}" | bash')
    elif t.kind == "rtk" and have("npm"):
        steps.append(["npm", "install", "-g", f"{t.pkg}@latest"])
    elif t.kind == "uv" and have("uv") and not healthy:  # never shadow a healthy non-uv install
        steps.append(["uv", "tool", "install", t.pkg, "--reinstall"])
    if steps and t.post:
        steps.append([which(t.name) or t.name, *t.post])
    return steps


def latest_synora(fetch: Fetch = fetch_json) -> str | None:
    data = fetch(f"https://api.github.com/repos/{SYNORA_REPO}/tags")
    versions = [parse_version(t.get("name")) for t in data if isinstance(t, dict)] if isinstance(data, list) else []
    best = max((v for v in versions if v), default=None)
    return ".".join(map(str, best)) if best else None


def _table(rows: list[Row]) -> Table:
    tbl = Table(title="Stack tools")
    for c in ("tool", "installed", "latest", "status"):
        tbl.add_column(c)
    color = {"current": "green", "outdated": "yellow", "broken": "red", "missing": "dim", "unknown": "dim"}
    for r in rows:
        tbl.add_row(r.tool.name, r.installed or "-", r.latest or "?", f"[{color[r.status]}]{r.status}[/]")
    return tbl


def _resync(root: Path, agents: list[str]) -> None:
    from synora.agents import write_agent_files
    from synora.bootstrap import _report_mcp_health
    from synora.mcp import register_mcp
    from synora.workspace import discover_workspace

    console.print(f"\n[bold]Re-syncing config[/bold] for selected agents only: {', '.join(agents)}")
    for p in register_mcp(root, agents):
        console.print(f"  MCP -> {p}")
    for p in write_agent_files(root, discover_workspace(root), agents):
        console.print(f"  wrote {p}")
    _report_mcp_health(root)


def _record(root: Path, rows: list[Row], agents: list[str]) -> None:
    m = read_manifest(root)
    if m is None:
        return
    m["tools"] = {r.tool.name: r.installed or "missing" for r in rows}
    m["selectedAgents"] = sorted(set(m.get("selectedAgents") or []) | set(agents))
    manifest_path(root).write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")


def run_upgrade(
    root: Path,
    *,
    check: bool = False,
    agents: list[str] | None = None,
    install_missing: bool = False,
    skip_configs: bool = False,
    fetch: Fetch = fetch_json,
    runner: Runner | None = None,
) -> int:
    from synora.surfaces import SURFACES
    from synora.tools import _run_visible

    runner = runner or (lambda cmd: _run_visible(console, cmd, timeout=900))
    rows = survey(fetch)
    console.print(_table(rows))

    newest = latest_synora(fetch)
    synora_old = bool(newest) and parse_version(__version__) < parse_version(newest)
    console.print(f"synora {__version__}" + (f" -> [yellow]{newest} available[/yellow] (re-run via uvx --from git+https://github.com/{SYNORA_REPO}@v{newest} synora upgrade)" if synora_old else " [green]current[/green]" if newest else " (upstream unknown)"))

    actionable = [r for r in rows if r.status in ("outdated", "broken") or (install_missing and r.status == "missing")]
    if check:
        return 1 if any(r.status in ("outdated", "broken") for r in rows) or synora_old else 0

    for r in actionable:
        console.print(f"\n[bold]{r.tool.name}[/bold] ({r.status}: {r.installed or '-'} -> {r.latest or 'latest'})")
        steps = upgrade_steps(r, uv_owned=uv_managed(r.tool.pkg))
        if not steps or not all(runner(s) for s in steps):
            console.print(f"  [red]no working automatic route[/red] - upgrade {r.tool.name} manually")
    if actionable:
        rows = survey(fetch)
        console.print(_table(rows))
    attempted = {r.tool.name for r in actionable}
    # a tool is still unhealthy if it is broken, or we tried it and it is not current afterwards
    failed = [r.tool.name for r in rows if r.status == "broken" or (r.tool.name in attempted and r.status in ("outdated", "missing"))]

    selected = [a for a in (agents if agents is not None else (read_manifest(root) or {}).get("selectedAgents") or []) if a in SURFACES]
    if skip_configs:
        console.print("\n[dim]--skip-configs: agent config untouched[/dim]")
    elif selected:
        _resync(root, selected)
        _record(root, rows, selected)
    else:
        console.print("\n[dim]No selected agents in this project (run bootstrap --agents ... or pass --agents): tools only.[/dim]")

    if failed:
        console.print(f"\n[yellow]Still not healthy:[/yellow] {', '.join(failed)}")
    return 1 if failed else 0
