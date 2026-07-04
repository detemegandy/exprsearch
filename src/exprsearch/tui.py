"""Textual TUI for exprsearch."""

from __future__ import annotations

from dataclasses import dataclass

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Checkbox,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    Static,
)
from textual.worker import get_current_worker

from exprsearch.config import SearchConfig
from exprsearch.operations import ALL_OPERATORS, OPERATOR_ORDER
from exprsearch.persistence import load_session, save_session
from exprsearch.render import render_expression
from exprsearch.search import SearchResult
from exprsearch.search import search as do_search
from exprsearch.utils import parse_numbers


@dataclass
class TargetResult:
    target: int
    expression: str = ""
    ops: int = -1
    status: str = "pending"  # pending | solving | found | not_found


_OP_ID: dict[str, str] = {
    "+": "plus", "-": "minus", "*": "mul", "/": "div", "^": "exp", "%": "mod"
}
_ID_OP: dict[str, str] = {v: k for k, v in _OP_ID.items()}


def _compact_inputs(nums: frozenset[int]) -> str:
    if not nums:
        return "(none)"
    sorted_nums = sorted(nums)
    parts: list[str] = []
    start = end = sorted_nums[0]
    for n in sorted_nums[1:]:
        if n == end + 1:
            end = n
        else:
            parts.append(f"{start}-{end}" if end > start else str(start))
            start = end = n
    parts.append(f"{start}-{end}" if end > start else str(start))
    return ", ".join(parts)


class AddTargetModal(ModalScreen[int | None]):
    BINDINGS = [("escape", "dismiss(None)", "Cancel")]

    DEFAULT_CSS = """
    AddTargetModal { align: center middle; }
    #add-modal {
        background: $surface;
        border: thick $primary;
        padding: 2 4;
        width: 50;
        height: auto;
    }
    #add-modal Horizontal { height: auto; margin-top: 1; }
    #add-modal Button { margin-right: 1; }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="add-modal"):
            yield Label("Enter target number:")
            yield Input(placeholder="e.g. 301", id="target-input")
            with Horizontal():
                yield Button("Add", id="ok-btn", variant="primary")
                yield Button("Cancel", id="cancel-btn")

    def on_mount(self) -> None:
        self.query_one("#target-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "ok-btn":
            self._submit()
        else:
            self.dismiss(None)

    def on_input_submitted(self, _: Input.Submitted) -> None:
        self._submit()

    def _submit(self) -> None:
        inp = self.query_one("#target-input", Input)
        try:
            self.dismiss(int(inp.value.strip()))
        except ValueError:
            inp.border_title = "Must be an integer"


class EditInputsModal(ModalScreen[frozenset[int] | None]):
    BINDINGS = [("escape", "dismiss(None)", "Cancel")]

    DEFAULT_CSS = """
    EditInputsModal { align: center middle; }
    #inputs-modal {
        background: $surface;
        border: thick $primary;
        padding: 2 4;
        width: 64;
        height: auto;
    }
    #inputs-modal Horizontal { height: auto; margin-top: 1; }
    #inputs-modal Button { margin-right: 1; }
    """

    def __init__(self, current: frozenset[int]) -> None:
        super().__init__()
        self._current = current

    def compose(self) -> ComposeResult:
        current_str = ", ".join(str(v) for v in sorted(self._current))
        with Vertical(id="inputs-modal"):
            yield Label("Inputs — ranges (1-9), comma or space separated:")
            yield Input(value=current_str, id="inputs-input")
            with Horizontal():
                yield Button("OK", id="ok-btn", variant="primary")
                yield Button("Cancel", id="cancel-btn")

    def on_mount(self) -> None:
        self.query_one("#inputs-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "ok-btn":
            self._submit()
        else:
            self.dismiss(None)

    def on_input_submitted(self, _: Input.Submitted) -> None:
        self._submit()

    def _submit(self) -> None:
        inp = self.query_one("#inputs-input", Input)
        try:
            nums = parse_numbers(inp.value)
            self.dismiss(frozenset(nums))
        except ValueError:
            inp.border_title = "Invalid input"


class ExprSearchApp(App[None]):
    TITLE = "exprsearch — Beltmatic optimal solver"

    CSS = """
    #layout {
        layout: horizontal;
        height: 1fr;
    }

    #config-panel {
        width: 36;
        border: solid $primary;
        padding: 1 2;
        height: 1fr;
    }

    #results-panel {
        width: 1fr;
        border: solid $success;
        padding: 1 2;
        height: 1fr;
    }

    .panel-title {
        text-style: bold;
        margin-bottom: 1;
    }

    .section-title {
        color: $text-muted;
        margin-top: 1;
        margin-bottom: 0;
    }

    #inputs-display {
        color: $accent;
        margin-top: 0;
    }

    #edit-inputs-btn {
        width: 100%;
        margin-top: 1;
    }

    #target-buttons {
        height: auto;
        margin-top: 1;
    }

    #target-buttons Button {
        width: 1fr;
    }

    DataTable {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("a", "add_target", "Add target"),
        Binding("d", "delete_target", "Remove", show=True),
        Binding("delete", "delete_target", "Remove", show=False),
        Binding("backspace", "delete_target", "Remove", show=False),
        Binding("e", "edit_inputs", "Edit inputs"),
        Binding("q", "quit", "Quit"),
    ]

    # Mutable state (not reactive — we control re-solves manually)
    _enabled_ops: set[str]
    _inputs: frozenset[int]
    _targets: list[TargetResult]

    def __init__(
        self,
        initial_targets: list[int] | None = None,
        initial_inputs: frozenset[int] | None = None,
        initial_ops: list[str] | None = None,
        max_ops: int | None = None,
        max_abs_value: int | None = None,
    ) -> None:
        super().__init__()
        saved = load_session()
        self._enabled_ops = set(initial_ops or saved.get("enabled_ops") or ["+", "-", "*"])
        self._inputs = initial_inputs or frozenset(saved.get("inputs") or range(1, 10))
        self._max_ops = max_ops if max_ops is not None else saved.get("max_ops", 10)
        self._max_abs_value = max_abs_value if max_abs_value is not None else saved.get("max_abs_value", 10_000_000)
        def _restore(raw: int | dict) -> TargetResult:
            if isinstance(raw, int):
                return TargetResult(target=raw)
            status = raw.get("status", "pending")
            # Interrupted mid-solve — treat as pending so it gets re-solved
            if status == "solving":
                status = "pending"
            return TargetResult(
                target=raw["target"],
                expression=raw.get("expression", ""),
                ops=raw.get("ops", -1),
                status=status,
            )

        saved_raw = saved.get("targets") or []
        saved_targets = [_restore(r) for r in sorted(saved_raw, key=lambda r: r if isinstance(r, int) else r["target"])]
        cli_targets = [TargetResult(target=t) for t in sorted(initial_targets or [])]
        # Merge: CLI targets take priority; add saved ones that aren't already listed
        cli_vals = {tr.target for tr in cli_targets}
        self._targets = cli_targets + [tr for tr in saved_targets if tr.target not in cli_vals]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Horizontal(id="layout"):
            with Vertical(id="config-panel"):
                yield Label("Configuration", classes="panel-title")
                yield Label("Operators", classes="section-title")
                for sym in OPERATOR_ORDER:
                    op = ALL_OPERATORS[sym]
                    yield Checkbox(
                        f"{sym}  {op.description}",
                        value=sym in self._enabled_ops,
                        id=f"op-{_OP_ID[sym]}",
                    )
                yield Label("Inputs", classes="section-title")
                yield Static(_compact_inputs(self._inputs), id="inputs-display")
                yield Button("Edit inputs [e]", id="edit-inputs-btn")

            with Vertical(id="results-panel"):
                yield Label("Solutions", classes="panel-title")
                table = DataTable(id="results-table", cursor_type="row")
                table.add_column("Target", width=10, key="target")
                table.add_column("Ops", width=5, key="ops")
                table.add_column("Expression", width=60, key="expression")
                yield table
                with Horizontal(id="target-buttons"):
                    yield Button("Add [a]", id="add-target-btn", variant="primary")
                    yield Button("Remove [d]", id="remove-target-btn", variant="error")

        yield Footer()

    def on_mount(self) -> None:
        self._rebuild_table()
        if self._targets:
            self._solve_pending()

    def on_unmount(self) -> None:
        save_session(
            enabled_ops=sorted(self._enabled_ops),
            inputs=sorted(self._inputs),
            targets=[
                {"target": tr.target, "expression": tr.expression, "ops": tr.ops, "status": tr.status}
                for tr in sorted(self._targets, key=lambda t: t.target)
            ],
            max_ops=self._max_ops,
            max_abs_value=self._max_abs_value,
        )

    # ── Table ────────────────────────────────────────────────────────────────

    def _rebuild_table(self) -> None:
        table = self.query_one("#results-table", DataTable)
        table.clear()
        for tr in self._targets:
            table.add_row(*self._row_cells(tr), key=str(tr.target))

    def _row_cells(self, tr: TargetResult) -> tuple[str, str, str]:
        match tr.status:
            case "found":
                return str(tr.target), str(tr.ops), tr.expression
            case "not_found":
                return str(tr.target), "—", "not reachable"
            case "solving":
                return str(tr.target), "…", "solving…"
            case _:
                return str(tr.target), "", ""

    def _update_row(self, tr: TargetResult) -> None:
        t, o, e = self._row_cells(tr)
        table = self.query_one("#results-table", DataTable)
        table.update_cell(str(tr.target), "target", t)
        table.update_cell(str(tr.target), "ops", o)
        table.update_cell(str(tr.target), "expression", e)

    # ── Event handlers ───────────────────────────────────────────────────────

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        cid = event.checkbox.id or ""
        if not cid.startswith("op-"):
            return
        sym = _ID_OP.get(cid[3:])
        if sym is None:
            return
        if event.value:
            self._enabled_ops.add(sym)
        else:
            self._enabled_ops.discard(sym)
        self._reset_and_solve()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add-target-btn":
            self.action_add_target()
        elif event.button.id == "remove-target-btn":
            self.action_delete_target()
        elif event.button.id == "edit-inputs-btn":
            self.action_edit_inputs()

    # ── Actions ──────────────────────────────────────────────────────────────

    def action_add_target(self) -> None:
        def handle(target: int | None) -> None:
            if target is None or any(tr.target == target for tr in self._targets):
                return
            self._targets = sorted(
                self._targets + [TargetResult(target=target)],  # status="pending"
                key=lambda tr: tr.target,
            )
            self._rebuild_table()
            # Only solve pending/interrupted targets — existing solutions stay valid
            self._solve_pending()

        self.push_screen(AddTargetModal(), handle)

    def action_delete_target(self) -> None:
        table = self.query_one("#results-table", DataTable)
        if table.row_count == 0:
            return
        try:
            row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
            target_val = int(row_key.value)
        except Exception:
            return
        self._targets = [tr for tr in self._targets if tr.target != target_val]
        self._rebuild_table()

    def action_edit_inputs(self) -> None:
        def handle(new_inputs: frozenset[int] | None) -> None:
            if new_inputs is None:
                return
            self._inputs = new_inputs
            self.query_one("#inputs-display", Static).update(_compact_inputs(self._inputs))
            self._reset_and_solve()

        self.push_screen(EditInputsModal(self._inputs), handle)

    # ── Solver ───────────────────────────────────────────────────────────────

    def _reset_and_solve(self) -> None:
        """Config changed — invalidate everything and re-solve from scratch."""
        for tr in self._targets:
            tr.status = "pending"
            tr.expression = ""
            tr.ops = -1
        self._rebuild_table()
        if self._targets:
            self._solve_pending()

    @work(thread=True, exclusive=True, group="solver")
    def _solve_pending(self) -> None:
        """Solve targets that are pending or were interrupted; skip already-solved ones."""
        worker = get_current_worker()
        ops = list(self._enabled_ops)
        inputs = self._inputs

        for tr in sorted(self._targets, key=lambda t: t.target):
            if worker.is_cancelled:
                break
            if tr.status in ("found", "not_found"):
                continue  # valid result, no need to re-solve

            tr.status = "solving"
            self.call_from_thread(self._update_row, tr)

            config = SearchConfig(
                inputs=inputs,
                target=tr.target,
                enabled_ops=ops,
                max_ops=self._max_ops,
                max_abs_value=self._max_abs_value,
            )

            result: SearchResult | None = None
            for event in do_search(config):
                if worker.is_cancelled:
                    break
                if isinstance(event, SearchResult):
                    result = event

            if worker.is_cancelled:
                break

            if result is not None and result.found and result.node is not None:
                tr.status = "found"
                tr.expression = render_expression(result.node)
                tr.ops = result.ops_used
            else:
                tr.status = "not_found"

            self.call_from_thread(self._update_row, tr)
