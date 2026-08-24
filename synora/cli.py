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
    force: bool = typer.Option(False, "--force", "-f", help="Re-run even if manifest 4.1 exists; allow home dir"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print plan without writing"),
    skip_tools: bool = typer.Option(False, "--skip-tools", help="Skip external tool installs (configs only)"),
    skip_verify: bool = typer.Option(False, "--skip-verify", help="Skip Phase 17 verify at end"),
    write_globals: bool = typer.Option(
        False,
        "--globals",
        help="Also write user-level pointers (~/.claude, ~/.codex, ~/.gemini)",
    ),
    no_interactive: bool = typer.Option(False, "--no-interactive", help="Skip ACLI picker (CI/scripts)"),
    agents: Optional[str] = typer.Option(
        None,
        "--agents",
        help="Comma-separated ACLI ids or 'all' (e.g. cursor,claude-code)",
    ),
) -> None:
    """Detect ACLIs, pick focus agents, run INSTALL.md phases 0-18."""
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


@app.command("skills-check")
def skills_check(
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
) -> None:
    """Double-check AGENTS.md pipeline skills, shared rules, and pointer fan-out."""
    from rich.markup import escape

    from synora.skills import skills_summary, verify_skills

    root = _resolve_path(path)
    console.print(f"[bold]Skills check for[/bold] {root}\n")
    results = verify_skills(root)
    ok_n, total, bad = skills_summary(results)
    for _id, ok, detail in results:
        console.print(f"  {'[green]OK[/green]' if ok else '[red]FAIL[/red]'} {escape(detail)}")
    console.print(f"\n[bold]{ok_n}/{total}[/bold] passed")
    if bad:
        console.print(
            "\n[yellow]Tip:[/yellow] re-run "
            "[bold]synora bootstrap --path . --skip-tools[/bold] to rewrite AGENTS.md + rules."
        )
    raise typer.Exit(1 if bad else 0)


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
