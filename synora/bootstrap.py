from __future__ import annotations

from pathlib import Path

from rich.console import Console

from synora.agents import write_agents_md, write_pointer_files, write_shared_rules
from synora.constants import STACK_VERSION
from synora.detect import detect_all_aclis, detect_host_with_fallback, format_detection_report
from synora.manifest import is_installed, write_manifest
from synora.mcp import register_all_mcp
from synora.orchestrator import write_orchestrator
from synora.picker import pick_agents
from synora.scaffold import merge_npm_scripts, scaffold
from synora.tools import install_tools
from synora.workspace import discover_workspace

console = Console(force_terminal=True, soft_wrap=True)


def run_bootstrap(
    project_root: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_tools: bool = False,
    non_interactive: bool = False,
    agents_flag: str | None = None,
) -> int:
    root = project_root.resolve()
    if not root.is_dir():
        console.print(f"[red]Path not found:[/red] {root}")
        return 1

    if is_installed(root) and not force:
        console.print(
            f"[green]Synora stack {STACK_VERSION} already installed[/green] "
            f"- verifying/updating in place. Use --force to reinstall."
        )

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
    ws = discover_workspace(root)

    if selected_agents:
        console.print(f"[bold]Focus ACLIs:[/bold] {', '.join(selected_agents)}")
    console.print(f"[bold]Primary host:[/bold] {host}")
    console.print(f"[bold]Workspace:[/bold] {root}")
    console.print(f"[bold]Src roots:[/bold] {', '.join(ws.src_roots)}")

    if dry_run:
        console.print("[yellow]Dry run - no files written.[/yellow]")
        install_tools(ws, dry_run=True, console=console)
        console.print("\nWould also run: scaffold -> MCP -> AGENTS.md -> rules -> orchestrator")
        return 0

    console.print("\n[bold]Phase 2[/bold] Scaffold...")
    scaffold(root)

    tool_versions = install_tools(ws, skip_tools=skip_tools, console=console)

    console.print("\n[bold]Phase 9[/bold] Register MCP servers...")
    mcp_paths = register_all_mcp(root)
    for p in mcp_paths:
        console.print(f"  merged MCP -> {p}")

    console.print("[bold]Phase 10-12[/bold] Write AGENTS.md, pointers, rules...")
    write_agents_md(root, ws)
    write_pointer_files(root)
    write_shared_rules(root)

    console.print("[bold]Phase 13-14[/bold] Orchestrator + npm scripts...")
    write_orchestrator(root)
    merge_npm_scripts(root)

    console.print("[bold]Phase 18[/bold] Write manifest...")
    write_manifest(
        root,
        host=host,
        tools=tool_versions,
        src_roots=ws.src_roots,
        selected_agents=selected_agents,
    )

    console.print("\n[bold green]--- AI STACK COMPLETE ---[/bold green]")
    console.print(f"Workspace: {root}   Host: {host}   Stack: {STACK_VERSION}")
    if selected_agents:
        console.print(f"Selected ACLIs: {', '.join(selected_agents)}")
    console.print(f"Tools: {tool_versions}")
    console.print("Run [bold]synora verify[/bold] or [bold]node ai-stack-orchestrator.js status[/bold]")
    return 0
