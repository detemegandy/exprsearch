"""Load and save session state to disk."""

from __future__ import annotations

import json
from pathlib import Path

_CONFIG_PATH = Path.home() / ".config" / "exprsearch" / "session.json"


def load_session() -> dict:
    """Return saved session dict, or {} if none exists."""
    try:
        return json.loads(_CONFIG_PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_session(
    enabled_ops: list[str],
    inputs: list[int],
    targets: list[dict],
    max_ops: int,
    max_abs_value: int,
) -> None:
    _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CONFIG_PATH.write_text(
        json.dumps(
            {
                "enabled_ops": enabled_ops,
                "inputs": inputs,
                "targets": targets,
                "max_ops": max_ops,
                "max_abs_value": max_abs_value,
            },
            indent=2,
        )
    )
