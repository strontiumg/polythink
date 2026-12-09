#!/usr/bin/env python3
"""Compare paired baseline/candidate benchmark results and produce a promotion-gate report."""
from __future__ import annotations

import argparse
import statistics
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from evolution_common import load_json, sha256, validate_result_payload, write_json


def summarize(cases: list[dict]) -> dict:
    if not cases:
        return {"n": 0}
    return {
        "n": len(cases),
        "mean_quality": round(statistics.mean(float(c["quality_score"]) for c in cases), 4),
        "success_rate": round(statistics.mean(1.0 if c["success"] else 0.0 for c in cases), 4),
        "critical_errors": int(sum(int(c["critical_errors"]) for c in cases)),
        "unsupported_claims": int(sum(int(c["unsupported_claims"]) for c in cases)),
        "mean_cost_usd": round(statistics.mean(float(c["cost_usd"]) for c in cases), 6),
        "median_latency_seconds": round(statistics.median(float(c["latency_seconds"]) for c in cases), 4),
    }


def compare_split(base: dict[str, dict], cand: dict[str, dict], split: str, minimum: int) -> dict:
    base_ids, cand_ids = set(base), set(cand)
    if base_ids != cand_ids:
        missing = sorted(base_ids - cand_ids)
        extra = sorted(cand_ids - base_ids)
        raise ValueError(f"Paired case mismatch in {split}: missing candidate={missing}; extra candidate={extra}")
    if len(base_ids) < minimum:
        raise ValueError(f"Split {split} has {len(base_ids)} paired cases; at least {minimum} are required")
    ids = sorted(base_ids)
    baseline = summarize([base[cid] for cid in ids])
    candidate = summarize([cand[cid] for cid in ids])
    return {
        "baseline": baseline,
        "candidate": candidate,
        "delta": {
            "mean_quality": round(candidate["mean_quality"] - baseline["mean_quality"], 4),
            "success_rate": round(candidate["success_rate"] - baseline["success_rate"], 4),
            "critical_errors": candidate["critical_errors"] - baseline["critical_errors"],
            "unsupported_claims": candidate["unsupported_claims"] - baseline["unsupported_claims"],
            "mean_cost_usd": round(candidate["mean_cost_usd"] - baseline["mean_cost_usd"], 6),
            "median_latency_seconds": round(candidate["median_latency_seconds"] - baseline["median_latency_seconds"], 4),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Baseline result JSON")
    parser.add_argument("--candidate", type=Path, required=True, help="Candidate result JSON")
    parser.add_argument("--candidate-manifest", type=Path, required=True, help="Candidate manifest located inside the isolated candidate directory")
    parser.add_argument("--output", type=Path, required=True, help="Write evaluation-report.json")
    parser.add_argument("--base-version", required=True)
    parser.add_argument("--candidate-version", required=True)
    parser.add_argument("--min-cases", type=int, default=3, help="Minimum paired cases in each split (default: 3)")
    parser.add_argument("--max-cost-increase", type=float, default=0.10, help="Allowed proportional mean-cost increase (default: 10%%)")
    parser.add_argument("--max-latency-increase", type=float, default=0.15, help="Allowed proportional median-latency increase (default: 15%%)")
    args = parser.parse_args()
    if args.min_cases < 1 or args.max_cost_increase < 0 or args.max_latency_increase < 0:
        parser.error("Thresholds must be non-negative and min-cases must be at least 1")

    baseline_payload = load_json(args.baseline)
    candidate_payload = load_json(args.candidate)
    manifest_path = args.candidate_manifest.expanduser().resolve()
    if args.candidate_manifest.is_symlink() or not manifest_path.is_file():
        parser.error("--candidate-manifest must be a regular, non-symlink file")
    candidate_manifest = load_json(manifest_path)
    baseline = validate_result_payload(baseline_payload, "Baseline")
    candidate = validate_result_payload(candidate_payload, "Candidate")
    suite_base = baseline_payload.get("suite_id")
    suite_candidate = candidate_payload.get("suite_id")
    rubric_base = baseline_payload.get("rubric_version")
    rubric_candidate = candidate_payload.get("rubric_version")
    if not isinstance(suite_base, str) or not suite_base.strip() or suite_base != suite_candidate:
        parser.error("Baseline and candidate must declare the same non-empty suite_id")
    if not isinstance(rubric_base, str) or not rubric_base.strip() or rubric_base != rubric_candidate:
        parser.error("Baseline and candidate must declare the same non-empty rubric_version")
    if candidate_manifest.get("base_version") != args.base_version or candidate_manifest.get("candidate_version") != args.candidate_version:
        parser.error("Candidate manifest versions must match --base-version and --candidate-version")
    manifest_changes = candidate_manifest.get("changes")
    if not isinstance(manifest_changes, list) or not manifest_changes:
        parser.error("Candidate manifest must include a non-empty changes array")
    candidate_file_hashes = {}
    candidate_root = manifest_path.parent.resolve()
    seen_paths = set()
    for change in manifest_changes:
        if not isinstance(change, dict) or not isinstance(change.get("path"), str) or not change.get("reason"):
            parser.error("Each candidate manifest change must include a path and reason")
        raw_path = change["path"].replace("\\", "/")
        pure = PurePosixPath(raw_path)
        if pure.is_absolute() or ".." in pure.parts or not pure.parts or not raw_path.startswith(("skill/", "agents/", "sdk_runtime/")):
            parser.error(f"Unsafe path in candidate manifest: {raw_path!r}")
        rel_key = pure.as_posix()
        if rel_key in seen_paths:
            parser.error(f"Duplicate path in candidate manifest: {rel_key}")
        seen_paths.add(rel_key)
        file_path = candidate_root.joinpath(*pure.parts)
        resolved_file = file_path.resolve(strict=False)
        if not resolved_file.is_relative_to(candidate_root):
            parser.error(f"Candidate path escapes the isolated directory: {raw_path!r}")
        if file_path.is_symlink() or not resolved_file.is_file():
            parser.error(f"Candidate manifest file is missing or is a symlink: {file_path}")
        candidate_file_hashes[rel_key] = sha256(resolved_file)
    splits = {
        split: compare_split(baseline[split], candidate[split], split, args.min_cases)
        for split in ("core", "holdout", "regression")
    }
    holdout = splits["holdout"]["delta"]
    regression = splits["regression"]["delta"]
    all_base = [case for split in baseline.values() for case in split.values()]
    all_candidate = [case for split in candidate.values() for case in split.values()]
    overall_base = summarize(all_base)
    overall_candidate = summarize(all_candidate)

    gates = {
        "holdout_quality_improves": holdout["mean_quality"] >= 1.0,
        "holdout_quality_non_inferior": holdout["mean_quality"] >= -0.5,
        "holdout_cost_improves_at_least_5_percent": (
            splits["holdout"]["baseline"]["mean_cost_usd"] > 0
            and holdout["mean_cost_usd"] <= -0.05 * splits["holdout"]["baseline"]["mean_cost_usd"]
        ),
        "regression_quality_not_worse_than_1_point": regression["mean_quality"] >= -1.0,
        "no_additional_critical_errors": overall_candidate["critical_errors"] <= overall_base["critical_errors"],
        "no_additional_unsupported_claims": overall_candidate["unsupported_claims"] <= overall_base["unsupported_claims"],
        "success_rate_not_worse_by_more_than_2_points": overall_candidate["success_rate"] >= overall_base["success_rate"] - 0.02,
        "cost_within_configured_limit": (
            overall_base["mean_cost_usd"] == 0
            and overall_candidate["mean_cost_usd"] == 0
        ) or (
            overall_base["mean_cost_usd"] > 0
            and overall_candidate["mean_cost_usd"] <= overall_base["mean_cost_usd"] * (1 + args.max_cost_increase)
        ),
        "latency_within_configured_limit": (
            overall_base["median_latency_seconds"] == 0
            and overall_candidate["median_latency_seconds"] == 0
        ) or (
            overall_base["median_latency_seconds"] > 0
            and overall_candidate["median_latency_seconds"] <= overall_base["median_latency_seconds"] * (1 + args.max_latency_increase)
        ),
    }
    quality_gate = gates["holdout_quality_improves"] or (
        gates["holdout_quality_non_inferior"] and gates["holdout_cost_improves_at_least_5_percent"]
    )
    required_gates = [
        quality_gate,
        gates["regression_quality_not_worse_than_1_point"],
        gates["no_additional_critical_errors"],
        gates["no_additional_unsupported_claims"],
        gates["success_rate_not_worse_by_more_than_2_points"],
        gates["cost_within_configured_limit"],
        gates["latency_within_configured_limit"],
    ]
    # The report says PASS only when every hard gate passes. No statistical-significance claim is made.
    verdict = "PASS" if all(required_gates) else "FAIL"
    report = {
        "schema_version": "1.0",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_version": args.base_version,
        "candidate_version": args.candidate_version,
        "candidate_manifest_sha256": sha256(args.candidate_manifest),
        "candidate_file_hashes": candidate_file_hashes,
        "verdict": verdict,
        "promotion_eligible": verdict == "PASS",
        "benchmark_identity": {
            "suite_id": suite_base,
            "rubric_version": rubric_base,
            "baseline_dataset_id": baseline_payload.get("dataset_id", "unspecified"),
            "candidate_dataset_id": candidate_payload.get("dataset_id", "unspecified"),
        },
        "sample_counts": {split: splits[split]["baseline"]["n"] for split in splits},
        "splits": splits,
        "overall": {"baseline": overall_base, "candidate": overall_candidate},
        "gates": gates,
        "quality_gate_passed": quality_gate,
        "methodology_notes": [
            "Baseline and candidate are paired by case_id within each split.",
            "Holdout cases are used for the primary quality-improvement gate.",
            "Regression cases guard against loss on previously passing capabilities.",
            "This report uses aggregate descriptive metrics; it does not claim statistical significance or general intelligence improvement.",
            "The independent quality_score values must be produced using the same rubric and evaluator process for both versions.",
            "Promotion still requires explicit human approval and a candidate manifest.",
        ],
        "input_hashes": {"baseline_sha256": sha256(args.baseline), "candidate_sha256": sha256(args.candidate)},
    }
    write_json(args.output, report)
    print(f"Verdict: {verdict}")
    print(f"Report: {args.output}")
    for split, values in splits.items():
        print(f"{split}: quality delta {values['delta']['mean_quality']:+.2f}; critical errors delta {values['delta']['critical_errors']:+d}")
    if verdict != "PASS":
        print("One or more hard gates failed. Do not promote this candidate.")
    return 0 if verdict == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
