"""CLI entry point for exprsearch."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from exprsearch.config import SearchConfig
from exprsearch.render import render_expression
from exprsearch.search import SearchResult, search
from exprsearch.utils import parse_numbers

app = typer.Typer(
    name="exprsearch",
    help="Find the minimum number of operations to reach a target number (Beltmatic solver).",
    add_completion=False,
)

console = Console()


@app.command()
def main(
    target: Annotated[
        list[int] | None,
        typer.Option("--target", "-t", help="Target number (repeat for multiple)"),
    ] = None,
    inputs: Annotated[
        str | None,
        typer.Option("--inputs", "-i", help="Input numbers (ranges, comma/space-separated)"),
    ] = None,
    max_ops: Annotated[int, typer.Option("--max-ops", "-n", help="Maximum operations to try")] = 10,
    max_abs_value: Annotated[
        int, typer.Option("--max-abs-value", help="Maximum absolute intermediate value")
    ] = 10_000_000,
    ops: Annotated[
        str | None, typer.Option("--ops", help="Enabled operators, e.g. '+,-,*'")
    ] = None,
    save: Annotated[
        Path | None, typer.Option("--save", help="Save result as JSON to this path")
    ] = None,
    no_tui: Annotated[
        bool, typer.Option("--no-tui", help="Non-interactive batch mode (requires --target and --inputs)")
    ] = False,
) -> None:
    """Find the minimum-operation expression for a target number.

    Without --no-tui, launches an interactive terminal UI where you can add
    multiple targets, toggle operators, and edit inputs with arrow keys.
    """
    enabled_ops = [s.strip() for s in ops.replace(",", " ").split() if s.strip()] if ops else None

    if not no_tui:
        # Launch TUI
        from exprsearch.tui import ExprSearchApp

        initial_inputs: frozenset[int] | None = None
        if inputs is not None:
            try:
                initial_inputs = frozenset(parse_numbers(inputs))
            except ValueError as e:
                console.print(f"[red]Could not parse --inputs:[/red] {e}")
                raise typer.Exit(1) from None

        ExprSearchApp(
            initial_targets=target or [],
            initial_inputs=initial_inputs,
            initial_ops=enabled_ops,
            max_ops=max_ops,
            max_abs_value=max_abs_value,
        ).run()
        return

    # ── Non-interactive batch mode ────────────────────────────────────────────
    if not target:
        console.print("[red]--target is required in --no-tui mode[/red]")
        raise typer.Exit(1)
    if inputs is None:
        console.print("[red]--inputs is required in --no-tui mode[/red]")
        raise typer.Exit(1)

    try:
        input_set = frozenset(parse_numbers(inputs))
    except ValueError as e:
        console.print(f"[red]Could not parse --inputs:[/red] {e}")
        raise typer.Exit(1) from None

    active_ops = enabled_ops or ["+", "-", "*"]

    results = []
    for t in sorted(target):
        config = SearchConfig(
            inputs=input_set,
            target=t,
            enabled_ops=active_ops,
            max_ops=max_ops,
            max_abs_value=max_abs_value,
        )

        start = time.perf_counter()
        result: SearchResult | None = None
        try:
            for event in search(config):
                if isinstance(event, SearchResult):
                    result = event
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted.[/yellow]")
            raise typer.Exit(0) from None

        elapsed = time.perf_counter() - start

        if result is None or not result.found or result.node is None:
            console.print(
                Panel(
                    f"[red]Target [bold]{t}[/bold] not reachable within {max_ops} ops[/red]",
                    title=f"[bold red]NOT FOUND: {t}[/bold red]",
                    border_style="red",
                )
            )
            results.append({"target": t, "found": False})
            continue

        expr_str = render_expression(result.node)
        out = Table.grid(padding=(0, 2))
        out.add_column(style="bold")
        out.add_column()
        out.add_row("Target:", f"[bold cyan]{t}[/bold cyan]")
        out.add_row("Min operations:", f"[bold green]{result.ops_used}[/bold green]")
        out.add_row("Expression:", f"[bold white]{expr_str}[/bold white]")
        out.add_row("Elapsed:", f"{elapsed:.3f}s")
        console.print(Panel(out, title=f"[bold green]FOUND: {t}[/bold green]", border_style="green"))
        results.append(
            {
                "target": t,
                "found": True,
                "expression": expr_str,
                "ops_used": result.ops_used,
                "elapsed_s": round(elapsed, 4),
            }
        )

    if save is not None:
        save.write_text(json.dumps(results, indent=2))
        console.print(f"[dim]Saved to {save}[/dim]")
