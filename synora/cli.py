from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from synora import __version__
from synora.bootstrap import run_bootstrap
from synora.constants import UVX_INSTALL
from synora.verify import run_detect, run_verify

app = typer.Typer(
    name="synora",
    help="Synora AI optimization stack — auto-install CLI",
    no_args_is_help=True,
)
console = Console()


def _resolve_path(path: Optional[Path]) -> Path:
    return (path or Path.cwd()).resolve()


@app.command()
def bootstrap(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root (required if cwd is home)"),
    force: bool = typer.Option(False, "--force", "-f", help="Re-run even if the current stack manifest exists; allow home dir"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print plan without writing"),
    skip_tools: bool = typer.Option(False, "--skip-tools", help="Skip external tool installs (configs only)"),
    skip_verify: bool = typer.Option(False, "--skip-verify", help="Skip Phase 17 verify at end"),
    write_globals: bool = typer.Option(
        False,
        "--globals",
        help="Also write user-level pointers for the selected agents (~/.claude, ~/.codex, ~/.gemini)",
    ),
    no_interactive: bool = typer.Option(False, "--no-interactive", help="Skip ACLI picker (CI/scripts)"),
    agents: Optional[str] = typer.Option(
        None,
        "--agents",
        help="Agents to install for - ONLY these get files/config. Ids (cursor,claude-code,codex,gemini,copilot,antigravity,windsurf,cline) or 'all' (= all detected)",
    ),
) -> None:
    """Detect ACLIs, pick agents, install the stack + files for the selected agents only."""
    try:
        code = run_bootstrap(
            _resolve_path(path),
            force=force,
            dry_run=dry_run,
            skip_tools=skip_tools,
            skip_verify=skip_verify,
            write_globals=write_globals,
            non_interactive=no_interactive,
            agents_flag=agents,
        )
    except KeyboardInterrupt:
        raise typer.Exit(130)
    raise typer.Exit(code)


@app.command()
def verify(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
) -> None:
    """Run Phase 17 verification checklist."""
    code = run_verify(_resolve_path(path))
    raise typer.Exit(code)


@app.command()
def detect(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
) -> None:
    """List all detected AI agent CLIs and workspace map."""
    code = run_detect(_resolve_path(path))
    raise typer.Exit(code)


@app.command("mcp-health")
def mcp_health(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
) -> None:
    """Smoke-test Synora MCP servers (initialize handshake)."""
    from rich.markup import escape

    from synora.mcp import MCP_SERVER_NAMES, build_mcp_servers, smoke_mcp_servers

    root = _resolve_path(path)
    console.print(f"[bold]MCP configs for[/bold] {root}\n")
    servers = build_mcp_servers(root)
    for name in MCP_SERVER_NAMES:
        cfg = servers.get(name)
        if not cfg:
            console.print(f"  [yellow]-[/yellow] {name}: not registered")
            continue
        args = " ".join(cfg.get("args") or [])
        console.print(f"  [cyan]{name}[/cyan]: {escape(cfg['command'])} {escape(args)}")
    console.print("\n[bold]Health:[/bold]")
    results = smoke_mcp_servers(root)
    bad = 0
    for _n, ok, detail in results:
        console.print(
            f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {escape(detail)}"
        )
        if not ok:
            bad += 1
    if bad:
        console.print(
            "\n[yellow]Tip:[/yellow] ensure tools are on PATH ($HOME/.local/bin), "
            "re-run bootstrap (Phase 4 builds graphs for graphify MCP), then reload the IDE MCP panel."
        )
    raise typer.Exit(1 if bad else 0)


@app.command("claude-init")
def claude_init(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
) -> None:
    """Write/refresh only the Claude Code policy payload in .claude/ (no tool installs, no global config)."""
    from synora.claude import write_claude_payload

    root = _resolve_path(path)
    files = write_claude_payload(root)
    console.print(f"[green]OK[/green] wrote {len(files)} managed files + merged hooks into {root / '.claude'}")


@app.command("skills-check")
def skills_check(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
    agents: Optional[str] = typer.Option(None, "--agents", help="Override: check these agent ids (default: manifest selection)"),
) -> None:
    """Double-check policy files and rules for the selected agents only."""
    from rich.markup import escape

    from synora.manifest import read_manifest
    from synora.skills import skills_summary, verify_skills
    from synora.surfaces import SURFACES

    root = _resolve_path(path)
    ids = [a.strip() for a in agents.split(",")] if agents else (read_manifest(root) or {}).get("selectedAgents") or []
    ids = [a for a in ids if a in SURFACES]
    if not ids:
        console.print("[yellow]No selected agents[/yellow] - run bootstrap with --agents, or pass --agents here.")
        raise typer.Exit(1)
    console.print(f"[bold]Skills check for[/bold] {root} [dim]({', '.join(ids)})[/dim]\n")
    results = verify_skills(root, ids)
    ok_n, total, bad = skills_summary(results)
    for _id, ok, detail in results:
        console.print(f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {escape(detail)}")
    console.print(f"\n[bold]{ok_n}/{total}[/bold] passed")
    if bad:
        console.print(
            "\n[yellow]Tip:[/yellow] re-run "
            "[bold]synora upgrade --path . --check[/bold] or [bold]synora bootstrap --path . --skip-tools --agents <ids>[/bold]."
        )
    raise typer.Exit(1 if bad else 0)


@app.command()
def upgrade(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
    check: bool = typer.Option(False, "--check", help="Report only; exit 1 if anything is outdated or broken"),
    agents: Optional[str] = typer.Option(None, "--agents", help="Agent ids to re-sync (default: manifest selection)"),
    install_missing: bool = typer.Option(False, "--install-missing", help="Also install tools that are not installed"),
    skip_configs: bool = typer.Option(False, "--skip-configs", help="Upgrade tools only; leave agent config untouched"),
) -> None:
    """Detect installed tools, compare with upstream, upgrade/repair them, re-sync selected agents' config."""
    from synora.upgrade import run_upgrade

    ids = [a.strip() for a in agents.split(",") if a.strip()] if agents else None
    raise typer.Exit(run_upgrade(_resolve_path(path), check=check, agents=ids, install_missing=install_missing, skip_configs=skip_configs))

@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", "-V", help="Show version"),
) -> None:
    if version:
        console.print(f"synora {__version__}")
        console.print(f"uvx install: {UVX_INSTALL}")
        raise typer.Exit(0)
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
        raise typer.Exit(0)


if __name__ == "__main__":
    app()
