#!/usr/bin/env python3
"""Shared validation helpers for the PolyThink Evolution Engine."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

RESULT_SPLITS = {"core", "holdout", "regression"}
REQUIRED_CASE_FIELDS = {
    "case_id", "split", "success", "quality_score", "critical_errors",
    "unsupported_claims", "cost_usd", "latency_seconds",
}


def load_json(path: Path) -> Any:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_result_payload(payload: Any, label: str) -> dict[str, dict[str, dict[str, Any]]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError(f"{label} results must be a JSON object containing a cases array")
    indexed: dict[str, dict[str, dict[str, Any]]] = {split: {} for split in RESULT_SPLITS}
    for index, case in enumerate(payload["cases"]):
        if not isinstance(case, dict):
            raise ValueError(f"{label} case #{index + 1} must be an object")
        missing = sorted(REQUIRED_CASE_FIELDS - set(case))
        if missing:
            raise ValueError(f"{label} case #{index + 1} is missing: {', '.join(missing)}")
        case_id = str(case["case_id"]).strip()
        split = case["split"]
        if not case_id:
            raise ValueError(f"{label} case #{index + 1} has an empty case_id")
        if split not in RESULT_SPLITS:
            raise ValueError(f"{label} case {case_id} has invalid split {split!r}")
        if case_id in indexed[split]:
            raise ValueError(f"{label} contains duplicate case_id {case_id!r} in split {split!r}")
        if not isinstance(case["success"], bool):
            raise ValueError(f"{label} case {case_id}: success must be boolean")
        for field in ("quality_score", "critical_errors", "unsupported_claims", "cost_usd", "latency_seconds"):
            value = case[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{label} case {case_id}: {field} must be numeric")
            if value < 0:
                raise ValueError(f"{label} case {case_id}: {field} cannot be negative")
        if case["quality_score"] > 100:
            raise ValueError(f"{label} case {case_id}: quality_score must be between 0 and 100")
        indexed[split][case_id] = case
    return indexed
