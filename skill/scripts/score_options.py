#!/usr/bin/env python3
"""Score candidate plans against explicit weighted criteria. Judgment aid, not truth."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

DEFAULT_WEIGHTS = {
    "goal_fit": 0.25,
    "evidence_quality": 0.20,
    "feasibility": 0.15,
    "risk_control": 0.15,
    "cost_time_efficiency": 0.10,
    "robustness": 0.10,
    "simplicity": 0.05,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON file containing options and criterion scores (0-10)")
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    weights = payload.get("weights", DEFAULT_WEIGHTS)
    total_weight = sum(float(v) for v in weights.values())
    if total_weight <= 0:
        raise SystemExit("Weights must sum to a positive number")

    results = []
    for option in payload.get("options", []):
        scores = option.get("scores", {})
        missing = [key for key in weights if key not in scores]
        if missing:
            raise SystemExit(f"Option '{option.get('name', 'unnamed')}' is missing scores: {', '.join(missing)}")
        for key in weights:
            value = float(scores[key])
            if not 0 <= value <= 10:
                raise SystemExit(f"Score {key} for {option.get('name')} must be between 0 and 10")
        weighted = sum(float(scores[k]) * float(w) for k, w in weights.items()) / total_weight
        results.append({"name": option.get("name", "unnamed"), "weighted_score_0_to_10": round(weighted, 3), "scores": scores, "hard_constraints": option.get("hard_constraints", "not supplied")})

    results.sort(key=lambda x: x["weighted_score_0_to_10"], reverse=True)
    print(json.dumps({"warning": "Scores are decision support, not probabilities or automatic decisions.", "ranking": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
