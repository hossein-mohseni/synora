from __future__ import annotations

from pathlib import Path

from rich.console import Console

from synora.constants import STACK_VERSION
from synora.detect import (
    ACLI_REGISTRY,
    AGENT_VERIFY_PATHS,
    detect_all_aclis,
    format_detection_report,
)
from synora.manifest import manifest_path, read_manifest
from synora.mcp import MCP_SERVER_NAMES, mcp_has_servers, mcp_server_names_in, smoke_mcp_servers
from synora.skills import skills_summary, verify_skills
from synora.utils import home, which
from synora.workspace import discover_workspace

console = Console()


def _verify_selected_agents(root: Path, selected: list[str]) -> tuple[int, list[str]]:
    passed = 0
    issues: list[str] = []
    console.print("[bold]Selected ACLIs (focus):[/bold]")
    for agent_id in selected:
        label = ACLI_REGISTRY.get(agent_id, {}).get("label", agent_id)
        console.print(f"\n  [cyan]{label}[/cyan] [{agent_id}]")
        paths = AGENT_VERIFY_PATHS.get(agent_id, [])
        if not paths:
            console.print("    [dim]no per-agent paths defined[/dim]")
            continue
        for desc, rel in paths:
            p = rel if rel.is_absolute() else root / rel
            if desc.startswith("MCP"):
                ok = mcp_has_servers(p) if p.exists() else False
            elif desc == "rules":
                ok = p.is_dir() and any(p.iterdir()) if p.exists() else False
            else:
                ok = p.exists()
            status = "[green]OK[/green]" if ok else "[yellow]-[/yellow]"
            console.print(f"    {status} {desc}: {p}")
            if ok:
                passed += 1
            else:
                issues.append(f"{agent_id}: missing {desc}")
    return passed, issues


def run_verify(project_root: Path) -> int:
    root = project_root.resolve()
    issues: list[str] = []
    passed = 0

    console.print("[bold]--- Synora Verify (Phase 17) ---[/bold]\n")

    m = read_manifest(root)
    selected = (m or {}).get("selectedAgents") or []
    if selected:
        p, i = _verify_selected_agents(root, selected)
        passed += p
        issues.extend(i)
        console.print("")

    console.print("[bold]Stack tools:[/bold]")
    for tool in ("codebase-memory-mcp", "graphify", "semble", "rtk", "agent-browser"):
        if which(tool):
            console.print(f"  [green]OK[/green] {tool}")
            passed += 1
        else:
            console.print(f"  [yellow]-[/yellow] {tool} (missing or optional)")
            if tool in ("codebase-memory-mcp", "semble"):
                issues.append(f"Missing core tool: {tool}")

    mcp_targets = [
        root / ".mcp.json",
        root / ".cursor" / "mcp.json",
        home() / ".cursor" / "mcp.json",
        home() / ".gemini" / "settings.json",
        root / ".vscode" / "mcp.json",
        home() / ".codex" / "config.toml",
    ]
    console.print("\n[bold]MCP configs (all agents):[/bold]")
    for p in mcp_targets:
        ok = mcp_has_servers(p)
        names = mcp_server_names_in(p)
        extra = f" [{', '.join(names)}]" if names else ""
        console.print(f"  {'[green]OK[/green]' if ok else '[yellow]-[/yellow]'} {p}{extra}")
        if ok:
            passed += 1

    console.print("\n[bold]MCP health (initialize handshake):[/bold]")
    from rich.markup import escape

    health = smoke_mcp_servers(root)
    healthy = 0
    for name, ok, detail in health:
        mark = "[green]OK[/green]" if ok else "[red]FAIL[/red]"
        console.print(f"  {mark} {escape(detail)}")
        if ok:
            passed += 1
            healthy += 1
        elif name in ("codebase-memory", "semble"):
            issues.append(f"MCP unhealthy: {detail}")
    console.print(f"  [dim]{healthy}/{len(MCP_SERVER_NAMES)} healthy[/dim]")

    console.print("\n[bold]Skills / rules (double-check):[/bold]")
    from rich.markup import escape as _esc

    skill_results = verify_skills(root)
    sk_ok, sk_total, sk_bad = skills_summary(skill_results)
    for _id, ok, detail in skill_results:
        mark = "[green]OK[/green]" if ok else "[red]FAIL[/red]"
        console.print(f"  {mark} {_esc(detail)}")
        if ok:
            passed += 1
    if sk_bad:
        issues.extend(sk_bad)
    console.print(f"  [dim]{sk_ok}/{sk_total} skill checks passed[/dim]")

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
