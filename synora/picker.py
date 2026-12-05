from __future__ import annotations

import sys
from typing import Sequence

import questionary
from questionary import Style
from rich.console import Console

from synora.detect import ACLI_REGISTRY, AgentInfo

console = Console()

PICKER_STYLE = Style([
    ("qmark", "fg:cyan bold"),
    ("question", "bold"),
    ("answer", "fg:green bold"),
    ("pointer", "fg:cyan bold"),
    ("highlighted", "fg:cyan bold"),
    ("selected", "fg:green"),
])


def _is_tty() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def _parse_agents_flag(value: str | None, detected: Sequence[AgentInfo]) -> list[str] | None:
    if not value:
        return None
    if value.strip().lower() == "all":
        return [a.id for a in detected]
    chosen = [x.strip() for x in value.split(",") if x.strip()]
    unknown = [x for x in chosen if x not in ACLI_REGISTRY]
    if unknown:
        console.print(f"[yellow]Unknown agent ids (skipped):[/yellow] {', '.join(unknown)}; valid: {', '.join(ACLI_REGISTRY)}")
    return [x for x in chosen if x in ACLI_REGISTRY]


def pick_agents(
    detected: list[AgentInfo],
    *,
    non_interactive: bool = False,
    agents_flag: str | None = None,
) -> list[str]:
    """
    ACLI selection. Synora installs files ONLY for the returned agents (synora.surfaces).
    --agents accepts any supported id (even if not detected) or "all" (= every detected agent).
    """
    if agents_flag is not None:
        parsed = _parse_agents_flag(agents_flag, detected)
        if parsed is not None:
            return parsed

    if non_interactive or not _is_tty():
        if not detected:
            console.print("[yellow]No ACLIs detected - installing tools only. Use --agents <ids> to write agent files.[/yellow]")
            return []
        console.print("[dim]Non-interactive - using all detected ACLIs.[/dim]")
        return [a.id for a in detected]

    if not detected:
        console.print("[yellow]No AI coding agent CLIs detected on this device.[/yellow]")
        console.print("[dim]Installing tools only. Use --agents <ids> to write agent files.[/dim]")
        return []

    if len(detected) == 1:
        agent = detected[0]
        confirmed = questionary.confirm(
            f"Install Synora for {agent.label}?",
            default=True,
            style=PICKER_STYLE,
        ).ask()
        if confirmed is None:
            raise KeyboardInterrupt
        if not confirmed:
            console.print("[yellow]Skipped - no agent files will be written.[/yellow]")
            return []
        return [agent.id]

    choices = [
        questionary.Choice(title=a.display, value=a.id, checked=True)
        for a in detected
    ]
    selected = questionary.checkbox(
        "Select AI coding agents to install for (nothing is written for the others):",
        choices=choices,
        style=PICKER_STYLE,
    ).ask()

    if selected is None:
        raise KeyboardInterrupt
    if not selected:
        console.print("[yellow]No agents selected - installing tools only.[/yellow]")
    return list(selected)
