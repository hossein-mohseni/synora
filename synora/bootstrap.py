from __future__ import annotations

from pathlib import Path

from rich.console import Console

from synora.agents import write_agent_files, write_global_pointers
from synora.constants import STACK_VERSION
from synora.detect import detect_all_aclis, detect_host_with_fallback, format_detection_report
from synora.manifest import is_installed, write_manifest
from synora.mcp import register_mcp, smoke_mcp_servers
from synora.orchestrator import write_orchestrator
from synora.picker import pick_agents
from synora.scaffold import merge_npm_scripts, scaffold
from synora.tools import install_tools
from synora.utils import home
from synora.verify import run_verify
from synora.workspace import discover_workspace

console = Console(force_terminal=True, soft_wrap=True)


def _is_home_like(root: Path) -> bool:
    try:
        resolved = root.resolve()
        return resolved in {home().resolve(), Path("/root").resolve(), Path("/").resolve()}
    except Exception:
        return False


def _report_mcp_health(root: Path) -> None:
    from rich.markup import escape

    console.print("  [dim]health-checking MCP initialize handshake...[/dim]")
    health = smoke_mcp_servers(root)
    mcp_ok = 0
    for _name, ok, detail in health:
        console.print(f"    {'[green]OK[/green]' if ok else '[yellow]FAIL[/yellow]'} {escape(detail)}")
        mcp_ok += ok
    if mcp_ok < 2:
        console.print("  [yellow]warning:[/yellow] fewer than 2 MCP servers healthy. Reload the IDE MCP panel after fixing PATH / installs.")
    else:
        console.print(f"  [green]{mcp_ok}/{len(health)} MCP servers passed initialize[/green] - reload your agent's MCP panel if tools do not appear")


def run_bootstrap(
    project_root: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_tools: bool = False,
    skip_verify: bool = False,
    write_globals: bool = False,
    non_interactive: bool = False,
    agents_flag: str | None = None,
) -> int:
    root = project_root.resolve()
    if not root.is_dir():
        console.print(f"[red]Path not found:[/red] {root}")
        return 1

    # Phase 0 — idempotency + host detection
    console.print(f"\n[bold]Phase 0[/bold] Idempotency + ACLI detection (stack {STACK_VERSION})")
    if is_installed(root) and not force:
        console.print(
            f"  [green]stack {STACK_VERSION} already installed[/green] "
            "- verifying/updating in place. Use --force to reinstall."
        )

    if _is_home_like(root) and not force:
        console.print(
            f"[red]Refusing to bootstrap home/root directory:[/red] {root}\n"
            "  Pass [bold]--path /path/to/project[/bold] (recommended), or [bold]--force[/bold] "
            "if you really mean it.\n"
            "  Indexing/graphing the whole home tree is slow and usually wrong."
        )
        return 1

    detected = detect_all_aclis(root)
    console.print(format_detection_report(detected))

    try:
        selected_agents = pick_agents(
            detected,
            non_interactive=non_interactive or dry_run,
            agents_flag=agents_flag,
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/yellow]")
        return 130

    host = selected_agents[0] if selected_agents else detect_host_with_fallback(root)

    # Phase 1 — workspace discovery
    console.print("\n[bold]Phase 1[/bold] Workspace discovery...")
    ws = discover_workspace(root)
    if selected_agents:
        console.print(f"  [bold]Focus ACLIs:[/bold] {', '.join(selected_agents)}")
    console.print(f"  [bold]Primary host:[/bold] {host}")
    console.print(f"  [bold]Workspace:[/bold] {root}")
    console.print(f"  [bold]Src roots:[/bold] {', '.join(ws.src_roots)}")
    console.print(
        f"  [dim]stacks:[/dim] node={ws.has_node} python={ws.has_python} "
        f"go={ws.has_go} rust={ws.has_rust} java={ws.has_java}  pkg={ws.pkg_mgr}"
    )

    if dry_run:
        console.print("\n[yellow]Dry run - no files written.[/yellow]")
        install_tools(ws, dry_run=True, console=console)
        console.print(
            "\nWould also run: scaffold (2+16) -> MCP + policy/rules for SELECTED agents only (9-12)"
            + (" + globals" if write_globals else "")
            + " -> orchestrator (13-14) -> manifest (18)"
            + ("" if skip_verify else " -> verify (17)")
        )
        return 0

    # Phase 2 (+16 support files inside scaffold)
    console.print("\n[bold]Phase 2[/bold] Scaffold dirs, gitignore, .sembleignore, .env.example...")
    scaffold(root)

    # Phases 3-8
    tool_versions = install_tools(ws, skip_tools=skip_tools, console=console)

    # Phases 9-12: agent-specific files, ONLY for the selected agents (synora.surfaces)
    if selected_agents:
        console.print(f"\n[bold]Phase 9[/bold] Register MCP servers for: {', '.join(selected_agents)}...")
        mcp_paths = register_mcp(root, selected_agents)
        for p in mcp_paths:
            console.print(f"  merged MCP -> {p}")
        if mcp_paths:
            console.print("  servers: codebase-memory, semble, graphify")
            _report_mcp_health(root)

        console.print("\n[bold]Phase 10-12[/bold] Policy + rules for selected agents only...")
        for p in write_agent_files(root, ws, selected_agents):
            console.print(f"  wrote {p}")

        from synora.skills import skills_summary, verify_skills

        sk = verify_skills(root, selected_agents)
        sk_ok, sk_total, sk_bad = skills_summary(sk)
        from rich.markup import escape as _esc

        for _id, ok, detail in sk:
            if not ok:
                console.print(f"    [yellow]FAIL[/yellow] {_esc(detail)}")
        console.print(f"  [{'yellow' if sk_bad else 'green'}]{sk_ok}/{sk_total} policy checks OK[/]")

        if write_globals:
            console.print("\n[bold]Phase 11 globals[/bold] User-level pointers (selected agents only)...")
            for p in write_global_pointers(selected_agents):
                console.print(f"  upserted -> {p}")
    else:
        console.print(
            "\n[yellow]No agents selected[/yellow] - skipped MCP/policy/rules (tools only). "
            "Re-run with [bold]--agents cursor,claude-code,...[/bold] to write agent files."
        )
    # Phases 13-14
    console.print("\n[bold]Phase 13-14[/bold] Orchestrator + npm scripts...")
    write_orchestrator(root)
    merge_npm_scripts(root)
    console.print("  ai-stack-orchestrator.js ready")

    # Phase 18 (manifest before verify so verify can check version)
    console.print("\n[bold]Phase 18[/bold] Write manifest...")
    write_manifest(
        root,
        host=host,
        tools=tool_versions,
        src_roots=ws.src_roots,
        selected_agents=selected_agents,
    )
    console.print(f"  .ai-stack/manifest.json (version {STACK_VERSION})")

    # Phase 17
    if skip_verify:
        console.print("\n[cyan]Phase 17[/cyan] [dim]skipped (--skip-verify)[/dim]")
        verify_code = 0
    else:
        console.print("\n[bold]Phase 17[/bold] Verify...")
        verify_code = run_verify(root)

    console.print("\n[bold green]--- AI STACK COMPLETE ---[/bold green]")
    console.print(f"Workspace: {root}   Host: {host}   Stack: {STACK_VERSION}")
    if selected_agents:
        console.print(f"Selected ACLIs: {', '.join(selected_agents)}")
    console.print(f"Tools: {tool_versions}")
    console.print(
        "Lifecycle: classify -> investigate -> refine -> preview -> execute -> validate -> pre-mortem "
        "(context tools on demand)"
    )
    console.print("Run [bold]synora verify[/bold] or [bold]node ai-stack-orchestrator.js status[/bold]")
    return 0 if verify_code == 0 else verify_code
