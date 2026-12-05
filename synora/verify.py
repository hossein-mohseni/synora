from __future__ import annotations

from pathlib import Path

from rich.console import Console

from synora.constants import STACK_VERSION
from synora.detect import ACLI_REGISTRY, detect_all_aclis, format_detection_report
from synora.manifest import manifest_path, read_manifest
from synora.mcp import MCP_SERVER_NAMES, mcp_has_servers, mcp_server_names_in, smoke_mcp_servers
from synora.skills import skills_summary, verify_skills
from synora.surfaces import SURFACES, mcp_targets
from synora.utils import which
from synora.workspace import discover_workspace

console = Console()


def _check_mcp_configs(root: Path, selected: list[str]) -> int:
    passed = 0
    console.print("\n[bold]MCP configs (selected agents only):[/bold]")
    for aid in selected:
        m = SURFACES[aid].mcp
        if not m:
            console.print(f"  [dim]-[/dim] {ACLI_REGISTRY[aid]['label']}: no MCP config surface")
            continue
        p = m.path(root)
        ok = mcp_has_servers(p)
        names = mcp_server_names_in(p)
        extra = f" [{', '.join(names)}]" if names else ""
        console.print(f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {aid}: {p}{extra}")
        passed += ok
    return passed


def run_verify(project_root: Path) -> int:
    root = project_root.resolve()
    issues: list[str] = []
    passed = 0

    console.print("[bold]--- Synora Verify (Phase 17) ---[/bold]\n")

    m = read_manifest(root)
    selected = [a for a in (m or {}).get("selectedAgents") or [] if a in SURFACES]
    if selected:
        console.print(f"[bold]Selected agents:[/bold] {', '.join(selected)} (nothing else is checked)\n")
    else:
        console.print("[yellow]No agents selected[/yellow] — only stack tools are checked. Re-run bootstrap with --agents.\n")

    console.print("[bold]Stack tools:[/bold]")
    for tool in ("codebase-memory-mcp", "graphify", "semble", "rtk", "agent-browser"):
        if which(tool):
            console.print(f"  [green]OK[/green] {tool}")
            passed += 1
        else:
            console.print(f"  [yellow]-[/yellow] {tool} (missing or optional)")
            if tool in ("codebase-memory-mcp", "semble", "agent-browser"):
                issues.append(f"Missing core tool: {tool}")

    mcp_ok = _check_mcp_configs(root, selected)
    passed += mcp_ok
    issues.extend(
        f"{aid}: MCP config missing servers"
        for aid in selected
        if SURFACES[aid].mcp and not mcp_has_servers(SURFACES[aid].mcp.path(root))
    )

    if mcp_targets(root, selected):
        console.print("\n[bold]MCP health (initialize handshake):[/bold]")
        from rich.markup import escape

        healthy = 0
        for name, ok, detail in smoke_mcp_servers(root):
            console.print(f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {escape(detail)}")
            if ok:
                passed += 1
                healthy += 1
            elif name in ("codebase-memory", "semble"):
                issues.append(f"MCP unhealthy: {detail}")
        console.print(f"  [dim]{healthy}/{len(MCP_SERVER_NAMES)} healthy[/dim]")

    if selected:
        console.print("\n[bold]Policy / rules (selected agents):[/bold]")
        from rich.markup import escape as _esc

        skill_results = verify_skills(root, selected)
        sk_ok, sk_total, sk_bad = skills_summary(skill_results)
        for _id, ok, detail in skill_results:
            console.print(f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {_esc(detail)}")
            passed += ok
        issues.extend(sk_bad)
        console.print(f"  [dim]{sk_ok}/{sk_total} checks passed[/dim]")

    mp = manifest_path(root)
    if mp.exists():
        ver = m.get("version") if m else None
        if ver == STACK_VERSION:
            console.print(f"\n[green]OK[/green] Manifest version {STACK_VERSION}")
            passed += 1
        else:
            issues.append(f"Manifest version {ver!r} (expected {STACK_VERSION})")
    else:
        issues.append("manifest.json missing")

    orch = root / "ai-stack-orchestrator.js"
    if orch.exists():
        console.print("[green]OK[/green] ai-stack-orchestrator.js present")
        passed += 1

    console.print(f"\n[bold]Checks passed:[/bold] {passed}")
    if issues:
        console.print("[bold red]Issues:[/bold red]")
        for i in issues:
            console.print(f"  - {i}")
        return 1
    console.print("[bold green]VERIFY PASS[/bold green]")
    return 0

def run_detect(project_root: Path) -> int:
    root = project_root.resolve()
    detected = detect_all_aclis(root)
    ws = discover_workspace(root)
    m = read_manifest(root)

    console.print("[bold]--- Synora Detect ---[/bold]\n")
    console.print(format_detection_report(detected))
    console.print(f"\nProject root:   {root}")
    console.print(f"Package mgr:    {ws.pkg_mgr}")
    console.print(
        f"Stacks:         node={ws.has_node} python={ws.has_python} go={ws.has_go} "
        f"rust={ws.has_rust} java={ws.has_java}"
    )
    console.print(f"Source roots:   {', '.join(ws.src_roots)}")
    console.print(f"\nuv:   {'yes' if which('uv') else 'no'}")
    console.print(f"npm:  {'yes' if which('npm') else 'no'}")
    console.print(f"node: {'yes' if which('node') else 'no'}")
    if m:
        sel = m.get("selectedAgents", [])
        console.print(f"\nManifest:       version {m.get('version')} (host: {m.get('host')})")
        if sel:
            console.print(f"Selected ACLIs: {', '.join(sel)}")
    else:
        console.print("\nManifest:       not installed")
    return 0
