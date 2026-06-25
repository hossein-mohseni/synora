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
) -> None:
    """Detect host agent and run INSTALL.md phases 0-18."""
    code = run_bootstrap(_resolve_path(path), force=force, dry_run=dry_run, skip_tools=skip_tools)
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
    """Show detected AI agent and workspace map (no install)."""
    code = run_detect(_resolve_path(path))
    raise typer.Exit(code)


@app.callback()
def main(
    version: bool = typer.Option(False, "--version", "-V", help="Show version"),
) -> None:
    if version:
        console.print(f"synora {__version__}")
        console.print(f"uvx install: {UVX_INSTALL}")
        raise typer.Exit(0)


if __name__ == "__main__":
    app()
