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
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project root"),
    force: bool = typer.Option(False, "--force", "-f", help="Re-run even if manifest 4.1 exists"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print plan without writing"),
    skip_tools: bool = typer.Option(False, "--skip-tools", help="Skip external tool installs (configs only)"),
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
