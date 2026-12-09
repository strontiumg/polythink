#!/usr/bin/env python3
"""Calculate Brier score and reliability bins for explicit binary forecasts.

Input is a non-empty JSON array of objects with `probability` (0..1) and
`outcome` (0 or 1). These must be resolved event forecasts, not subjective
confidence ratings attached to arguments or plans.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON array with probability and outcome fields")
    parser.add_argument("--bins", type=int, default=5, help="Number of reliability bins (2..20)")
    args = parser.parse_args()
    if not 2 <= args.bins <= 20:
        raise SystemExit("--bins must be between 2 and 20")
    records = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise SystemExit("Input must be a non-empty JSON list")

    scores = []
    bins = [{"n": 0, "probability_sum": 0.0, "outcome_sum": 0.0} for _ in range(args.bins)]
    for index, row in enumerate(records, 1):
        try:
            probability = float(row["probability"])
            outcome = int(row["outcome"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SystemExit(f"Record {index}: expected numeric probability and binary outcome ({exc})") from exc
        if not 0 <= probability <= 1 or outcome not in (0, 1):
            raise SystemExit(f"Record {index}: probability must be 0..1 and outcome must be 0 or 1")
        scores.append((probability - outcome) ** 2)
        bucket = min(int(probability * args.bins), args.bins - 1)
        bins[bucket]["n"] += 1
        bins[bucket]["probability_sum"] += probability
        bins[bucket]["outcome_sum"] += outcome

    reliability = []
    for index, bucket in enumerate(bins):
        if bucket["n"]:
            reliability.append({
                "bin": index,
                "range": [round(index / args.bins, 3), round((index + 1) / args.bins, 3)],
                "n": bucket["n"],
                "mean_forecast": round(bucket["probability_sum"] / bucket["n"], 4),
                "observed_frequency": round(bucket["outcome_sum"] / bucket["n"], 4),
            })
    brier = sum(scores) / len(scores)
    print(json.dumps({
        "n": len(scores),
        "brier_score": round(brier, 6),
        "reliability_bins": reliability,
        "warning": "Lower Brier is better only when comparing comparable forecast tasks and horizons. Small samples are noisy. Do not input subjective argument/plan confidence values.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
