from __future__ import annotations

import sys
from typing import Sequence

import questionary
from questionary import Style
from rich.console import Console

from synora.detect import AgentInfo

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
    ids = {a.id for a in detected}
    chosen = [x.strip() for x in value.split(",") if x.strip()]
    unknown = [x for x in chosen if x not in ids]
    if unknown:
        console.print(f"[yellow]Unknown agent ids (skipped):[/yellow] {', '.join(unknown)}")
    return [x for x in chosen if x in ids]


def pick_agents(
    detected: list[AgentInfo],
    *,
    non_interactive: bool = False,
    agents_flag: str | None = None,
) -> list[str]:
    """
    Interactive ACLI selection. Configs are still written for all agents;
    selection drives manifest selectedAgents and verify highlights.
    """
    if agents_flag is not None:
        parsed = _parse_agents_flag(agents_flag, detected)
        if parsed is not None:
            return parsed

    if non_interactive or not _is_tty():
        if not detected:
            console.print("[yellow]No ACLIs detected - continuing with portable all-agent configs.[/yellow]")
            return []
        console.print("[dim]Non-interactive - using all detected ACLIs.[/dim]")
        return [a.id for a in detected]

    if not detected:
        console.print("[yellow]No AI coding agent CLIs detected on this device.[/yellow]")
        console.print("[dim]Continuing with portable configs for all supported agents.[/dim]")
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
            console.print("[yellow]Skipped - no agents selected for focus.[/yellow]")
            return []
        return [agent.id]

    choices = [
        questionary.Choice(title=a.display, value=a.id, checked=True)
        for a in detected
    ]
    selected = questionary.checkbox(
        "Select AI coding agents to focus on (configs written for all):",
        choices=choices,
        style=PICKER_STYLE,
    ).ask()

    if selected is None:
        raise KeyboardInterrupt
    if not selected:
        console.print("[yellow]No agents selected - verify will check global stack only.[/yellow]")
    return list(selected)
