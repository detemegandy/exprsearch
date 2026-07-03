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
from exprsearch.operations import ALL_OPERATORS, OPERATOR_ORDER
from exprsearch.render import render_expression
from exprsearch.search import LevelStats, SearchResult, search
from exprsearch.utils import parse_numbers

app = typer.Typer(
    name="exprsearch",
    help="Find the minimum number of operations to reach a target number (Beltmatic solver).",
    add_completion=False,
)

console = Console()


def _prompt_inputs() -> frozenset[int]:
    console.print("[bold]Inputs[/bold] — numbers available on your belts.")
    console.print("  Enter integers, ranges (e.g. [cyan]1-9[/cyan]), or comma/space-separated lists.")
    raw = typer.prompt("Inputs", default="1-9")
    try:
        nums = parse_numbers(raw)
    except ValueError as e:
        console.print(f"[red]Could not parse inputs:[/red] {e}")
        raise typer.Exit(1) from None
    return frozenset(nums)


def _prompt_ops() -> list[str]:
    console.print("\n[bold]Operators[/bold] — toggle which operations to allow.")
    for sym in OPERATOR_ORDER:
        op = ALL_OPERATORS[sym]
        state = "[green]on[/green]" if op.enabled else "[dim]off[/dim]"
        console.print(f"  [{sym}] {op.description} — default {state}")
    raw = typer.prompt(
        "Enabled operators (space/comma-separated)", default="+,-,*"
    )
    ops = [s.strip() for s in raw.replace(",", " ").split() if s.strip()]
    invalid = [o for o in ops if o not in ALL_OPERATORS]
    if invalid:
        console.print(f"[red]Unknown operators:[/red] {invalid}")
        raise typer.Exit(1)
    return ops


@app.command()
def main(
    target: Annotated[int | None, typer.Option("--target", "-t", help="Target number to reach")] = None,
    inputs: Annotated[str | None, typer.Option("--inputs", "-i", help="Input numbers (ranges, comma/space-separated)")] = None,
    max_ops: Annotated[int, typer.Option("--max-ops", "-n", help="Maximum operations to try")] = 10,
    max_abs_value: Annotated[int, typer.Option("--max-abs-value", help="Maximum absolute intermediate value")] = 10_000_000,
    ops: Annotated[str | None, typer.Option("--ops", help="Enabled operators, e.g. '+,-,*'")] = None,
    save: Annotated[Path | None, typer.Option("--save", help="Save result as JSON to this path")] = None,
    graphviz: Annotated[bool, typer.Option("--graphviz", help="Emit Graphviz DOT for the solution")] = False,
) -> None:
    """Find the minimum-operation expression for a target number."""
    interactive = target is None and inputs is None

    if interactive:
        console.print(Panel.fit("[bold cyan]exprsearch[/bold cyan] — Beltmatic optimal solver", border_style="cyan"))

        target = typer.prompt("\nTarget number", type=int)
        input_set = _prompt_inputs()
        enabled_ops = _prompt_ops()
        max_ops = typer.prompt("Max operations", default=max_ops, type=int)
        max_abs_value = typer.prompt("Max intermediate value", default=max_abs_value, type=int)
    else:
        if target is None:
            console.print("[red]--target is required in non-interactive mode[/red]")
            raise typer.Exit(1)
        if inputs is None:
            console.print("[red]--inputs is required in non-interactive mode[/red]")
            raise typer.Exit(1)
        try:
            input_set = frozenset(parse_numbers(inputs))
        except ValueError as e:
            console.print(f"[red]Could not parse --inputs:[/red] {e}")
            raise typer.Exit(1) from None
        if ops is not None:
            enabled_ops = [s.strip() for s in ops.replace(",", " ").split() if s.strip()]
        else:
            enabled_ops = ["+", "-", "*"]

    config = SearchConfig(
        inputs=input_set,
        target=target,
        enabled_ops=enabled_ops,
        max_ops=max_ops,
        max_abs_value=max_abs_value,
    )

    # Config summary
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("Target:", str(config.target))
    table.add_row("Inputs:", ", ".join(str(v) for v in sorted(config.inputs)))
    table.add_row("Operators:", " ".join(config.enabled_ops))
    table.add_row("Max ops:", str(config.max_ops))
    table.add_row("Max abs value:", f"{config.max_abs_value:,}")
    console.print(Panel(table, title="[bold]Configuration[/bold]", border_style="blue"))

    console.print("\n[bold yellow]Searching...[/bold yellow]")
    start = time.perf_counter()
    result: SearchResult | None = None

    try:
        for event in search(config):
            if isinstance(event, LevelStats):
                console.print(
                    f"  Level [cyan]{event.level}[/cyan]: "
                    f"[green]{event.value_count:,}[/green] unique values"
                )
            elif isinstance(event, SearchResult):
                result = event
    except KeyboardInterrupt:
        console.print("\n[yellow]Search interrupted.[/yellow]")
        raise typer.Exit(0) from None

    elapsed = time.perf_counter() - start

    if result is None or not result.found:
        console.print(
            Panel(
                f"[red]Target [bold]{target}[/bold] not reachable within {max_ops} operations.[/red]",
                title="[bold red]NOT FOUND[/bold red]",
                border_style="red",
            )
        )
        raise typer.Exit(1)

    expr_str = render_expression(result.node)

    out = Table.grid(padding=(0, 2))
    out.add_column(style="bold")
    out.add_column()
    out.add_row("Target:", f"[bold cyan]{result.node.value}[/bold cyan]")  # type: ignore[union-attr]
    out.add_row("Min operations:", f"[bold green]{result.ops_used}[/bold green]")
    out.add_row("Expression:", f"[bold white]{expr_str}[/bold white]")
    out.add_row("Total values:", f"{result.total_values:,}")
    out.add_row("Elapsed:", f"{elapsed:.3f}s")
    console.print(Panel(out, title="[bold green]SUCCESS[/bold green]", border_style="green"))

    if graphviz and result.node is not None:
        console.print("\n[bold]Graphviz DOT:[/bold]")
        console.print(_to_dot(result.node))

    if save is not None and result.node is not None:
        payload = {
            "target": target,
            "expression": expr_str,
            "ops_used": result.ops_used,
            "inputs": sorted(config.inputs),
            "enabled_ops": config.enabled_ops,
            "elapsed_s": round(elapsed, 4),
            "total_values": result.total_values,
        }
        save.write_text(json.dumps(payload, indent=2))
        console.print(f"[dim]Saved to {save}[/dim]")


def _to_dot(node: object, parent: str = "", counter: list[int] | None = None) -> str:
    from exprsearch.expression import BinaryExpr, Literal

    if counter is None:
        counter = [0]

    def _node_id() -> str:
        counter[0] += 1
        return f"n{counter[0]}"

    lines: list[str] = []
    node_id = _node_id()

    if isinstance(node, Literal):
        lines.append(f'  {node_id} [label="{node.value}"];')
    elif isinstance(node, BinaryExpr):
        lines.append(f'  {node_id} [label="{node.op}\\n={node.value}"];')
        left_id = _node_id()
        right_id = _node_id()
        # Recurse properly by building sub-graphs inline
        # Simple DFS with mutable counter
        left_lines, left_id = _dot_subtree(node.left, counter)
        right_lines, right_id = _dot_subtree(node.right, counter)
        lines.extend(left_lines)
        lines.extend(right_lines)
        lines.append(f"  {node_id} -> {left_id};")
        lines.append(f"  {node_id} -> {right_id};")

    if not parent:
        return "digraph exprsearch {\n" + "\n".join(lines) + "\n}"
    return "\n".join(lines)


def _dot_subtree(node: object, counter: list[int]) -> tuple[list[str], str]:
    from exprsearch.expression import BinaryExpr, Literal

    counter[0] += 1
    node_id = f"n{counter[0]}"
    lines: list[str] = []

    if isinstance(node, Literal):
        lines.append(f'  {node_id} [label="{node.value}"];')
    elif isinstance(node, BinaryExpr):
        lines.append(f'  {node_id} [label="{node.op}\\n={node.value}"];')
        left_lines, left_id = _dot_subtree(node.left, counter)
        right_lines, right_id = _dot_subtree(node.right, counter)
        lines.extend(left_lines)
        lines.extend(right_lines)
        lines.append(f"  {node_id} -> {left_id};")
        lines.append(f"  {node_id} -> {right_id};")

    return lines, node_id
