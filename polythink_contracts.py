"""Versioned, provider-independent contracts shared by PolyThink runtimes.

The Rust equivalent is polythink_core::TaskSpec. Keep normalization semantics
covered by the shared fixtures in contracts/v1.
"""
from __future__ import annotations

from typing import Any


def normalize_task_spec(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize the cross-runtime TaskSpec representation.

    Mirrors TaskSpec::new: trim and require a non-empty objective; preserve
    success-criteria and constraint strings without rewriting their contents.
    Missing arrays default to empty, matching Rust serde defaults.
    """
    if not isinstance(payload, dict):
        raise ValueError("task spec must be a JSON object")

    objective = payload.get("objective")
    if not isinstance(objective, str) or not objective.strip():
        raise ValueError("objective must not be empty")
    objective = objective.strip()

    normalized: dict[str, Any] = {"objective": objective}
    for field in ("success_criteria", "constraints"):
        values = payload.get(field, [])
        if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
            raise ValueError(f"{field} must be an array of strings")
        normalized[field] = list(values)
    return normalized
