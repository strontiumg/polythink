use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkCase {
    pub case_id: String,
    pub split: String,
    pub task_type: String,
    pub objective: String,
    #[serde(default)]
    pub must_test: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkSuite {
    pub suite_id: String,
    pub version: String,
    pub purpose: String,
    pub cases: Vec<BenchmarkCase>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CaseResult {
    pub case_id: String,
    pub split: String,
    pub task_type: String,
    pub success: bool,
    pub quality_score: f64,
    pub critical_errors: u32,
    pub unsupported_claims: u32,
    pub cost_usd: f64,
    pub latency_seconds: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkResults {
    pub suite_id: String,
    pub dataset_id: String,
    pub system_version: String,
    pub model_and_tool_config: String,
    pub rubric_version: String,
    pub evaluator_blinded: bool,
    pub cases: Vec<CaseResult>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReviewAttestations {
    pub paired_configuration_verified: bool,
    pub holdout_blinded: bool,
    pub tests_passed: bool,
    pub security_review_passed: bool,
    pub independent_evaluator_passed: bool,
    pub adversarial_review_passed: bool,
    pub evidence_references: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GateConfig {
    pub minimum_holdout_quality_improvement: f64,
    pub quality_non_inferiority_tolerance: f64,
    pub minimum_cost_improvement_for_alternative_gate: f64,
    pub maximum_regression_quality_drop: f64,
    pub maximum_success_rate_drop: f64,
    pub maximum_mean_cost_increase: f64,
    pub maximum_median_latency_increase: f64,
}

impl Default for GateConfig {
    fn default() -> Self {
        Self {
            minimum_holdout_quality_improvement: 1.0,
            quality_non_inferiority_tolerance: 0.5,
            minimum_cost_improvement_for_alternative_gate: 0.05,
            maximum_regression_quality_drop: 1.0,
            maximum_success_rate_drop: 0.02,
            maximum_mean_cost_increase: 0.10,
            maximum_median_latency_increase: 0.15,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SplitMetrics {
    pub cases: usize,
    pub mean_quality: f64,
    pub success_rate: f64,
    pub critical_errors: u64,
    pub unsupported_claims: u64,
    pub mean_cost_usd: f64,
    pub median_latency_seconds: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MetricDelta {
    pub quality: f64,
    pub success_rate: f64,
    pub critical_errors: i64,
    pub unsupported_claims: i64,
    pub mean_cost_usd: f64,
    pub mean_cost_percent: Option<f64>,
    pub median_latency_seconds: f64,
    pub median_latency_percent: Option<f64>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvaluationReport {
    pub suite_id: String,
    pub baseline_version: String,
    pub candidate_version: String,
    pub baseline: BTreeMap<String, SplitMetrics>,
    pub candidate: BTreeMap<String, SplitMetrics>,
    pub deltas: BTreeMap<String, MetricDelta>,
    pub gates: BTreeMap<String, bool>,
    pub blockers: Vec<String>,
    pub eligible_for_human_approval: bool,
    pub note: String,
}

#[derive(Debug, thiserror::Error)]
pub enum BenchmarkError {
    #[error("invalid benchmark input: {0}")]
    Invalid(String),
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),
}

pub fn bundled_suite() -> Result<BenchmarkSuite, BenchmarkError> {
    let bytes = include_bytes!("../../../skill/benchmarks/benchmark-suite-v1.json");
    Ok(serde_json::from_slice(bytes)?)
}

pub fn load_json<T: for<'de> Deserialize<'de>>(
    path: &std::path::Path,
) -> Result<T, BenchmarkError> {
    Ok(serde_json::from_slice(&std::fs::read(path)?)?)
}

pub fn evaluate_promotion(
    suite: &BenchmarkSuite,
    baseline: &BenchmarkResults,
    candidate: &BenchmarkResults,
    reviews: &ReviewAttestations,
    thresholds: &GateConfig,
) -> Result<EvaluationReport, BenchmarkError> {
    let expected = validate_suite(suite)?;
    validate_result_set("baseline", baseline, suite, &expected)?;
    validate_result_set("candidate", candidate, suite, &expected)?;

    if baseline.suite_id != candidate.suite_id
        || baseline.dataset_id != candidate.dataset_id
        || baseline.rubric_version != candidate.rubric_version
    {
        return Err(BenchmarkError::Invalid(
            "baseline and candidate must use the same suite, dataset, and rubric".into(),
        ));
    }
    if !baseline.evaluator_blinded || !candidate.evaluator_blinded || !reviews.holdout_blinded {
        return Err(BenchmarkError::Invalid(
            "both result sets and the review attestation must confirm blinded evaluation".into(),
        ));
    }
    if baseline.system_version == candidate.system_version {
        return Err(BenchmarkError::Invalid(
            "baseline and candidate system_version must be different".into(),
        ));
    }

    let baseline_metrics = summarize(&baseline.cases);
    let candidate_metrics = summarize(&candidate.cases);
    let deltas = build_deltas(&baseline_metrics, &candidate_metrics);
    let mut gates = BTreeMap::new();
    let mut blockers = Vec::new();

    let holdout = deltas
        .get("holdout")
        .expect("validated suite requires holdout");
    let cost_gate = holdout
        .mean_cost_percent
        .is_some_and(|value| value <= -thresholds.minimum_cost_improvement_for_alternative_gate);
    let holdout_gate = holdout.quality >= thresholds.minimum_holdout_quality_improvement
        || (holdout.quality >= -thresholds.quality_non_inferiority_tolerance && cost_gate);
    gates.insert("holdout_quality_or_cost".into(), holdout_gate);
    if !holdout_gate {
        blockers.push("holdout quality did not improve by the required amount and the quality-preserving cost alternative did not pass".into());
    }

    let regression = deltas
        .get("regression")
        .expect("validated suite requires regression");
    let regression_gate = regression.quality >= -thresholds.maximum_regression_quality_drop;
    gates.insert("regression_quality".into(), regression_gate);
    if !regression_gate {
        blockers.push("regression quality dropped by more than the permitted threshold".into());
    }

    let total_delta = deltas.get("all").expect("all metrics always exist");
    let critical_gate = total_delta.critical_errors <= 0;
    gates.insert("critical_errors".into(), critical_gate);
    if !critical_gate {
        blockers.push("candidate introduced additional critical errors".into());
    }

    let success_gate = total_delta.success_rate >= -thresholds.maximum_success_rate_drop;
    gates.insert("overall_success_rate".into(), success_gate);
    if !success_gate {
        blockers.push("overall success rate declined beyond the permitted threshold".into());
    }

    let cost_gate_total = total_delta
        .mean_cost_percent
        .is_some_and(|value| value <= thresholds.maximum_mean_cost_increase);
    gates.insert("mean_cost".into(), cost_gate_total);
    if !cost_gate_total {
        blockers.push("mean cost increased beyond the permitted threshold or baseline cost was zero and cannot be compared".into());
    }

    let latency_gate = total_delta
        .median_latency_percent
        .is_some_and(|value| value <= thresholds.maximum_median_latency_increase);
    gates.insert("median_latency".into(), latency_gate);
    if !latency_gate {
        blockers.push("median latency increased beyond the permitted threshold or baseline latency was zero and cannot be compared".into());
    }

    let attestation_gates = [
        (
            "paired_configuration",
            reviews.paired_configuration_verified,
        ),
        (
            "independent_evaluator",
            reviews.independent_evaluator_passed,
        ),
        ("adversarial_review", reviews.adversarial_review_passed),
        ("tests", reviews.tests_passed),
        ("security_review", reviews.security_review_passed),
    ];
    for (name, passed) in attestation_gates {
        gates.insert(name.into(), passed);
        if !passed {
            blockers.push(format!("{name} attestation is missing or failed"));
        }
    }
    let evidence_gate = !reviews.evidence_references.is_empty()
        && reviews
            .evidence_references
            .iter()
            .all(|entry| !entry.trim().is_empty());
    gates.insert("evidence_references".into(), evidence_gate);
    if !evidence_gate {
        blockers.push("at least one concrete review/test evidence reference is required".into());
    }

    let eligible = blockers.is_empty() && gates.values().all(|passed| *passed);
    Ok(EvaluationReport {
        suite_id: suite.suite_id.clone(),
        baseline_version: baseline.system_version.clone(),
        candidate_version: candidate.system_version.clone(),
        baseline: baseline_metrics,
        candidate: candidate_metrics,
        deltas,
        gates,
        blockers,
        eligible_for_human_approval: eligible,
        note: "A PASS establishes eligibility to request human approval only. It never authorizes automatic promotion and does not establish statistical significance.".into(),
    })
}

fn validate_suite(suite: &BenchmarkSuite) -> Result<BTreeMap<String, String>, BenchmarkError> {
    if suite.suite_id.trim().is_empty() || suite.cases.is_empty() {
        return Err(BenchmarkError::Invalid(
            "suite_id and at least one case are required".into(),
        ));
    }
    let mut expected = BTreeMap::new();
    for case in &suite.cases {
        if !["core", "holdout", "regression"].contains(&case.split.as_str()) {
            return Err(BenchmarkError::Invalid(format!(
                "case {} has invalid split {}",
                case.case_id, case.split
            )));
        }
        if case.case_id.trim().is_empty()
            || expected
                .insert(case.case_id.clone(), case.split.clone())
                .is_some()
        {
            return Err(BenchmarkError::Invalid(format!(
                "case ID is empty or duplicated: {}",
                case.case_id
            )));
        }
    }
    for split in ["core", "holdout", "regression"] {
        if !expected.values().any(|value| value == split) {
            return Err(BenchmarkError::Invalid(format!(
                "suite is missing required split {split}"
            )));
        }
    }
    Ok(expected)
}

fn validate_result_set(
    label: &str,
    results: &BenchmarkResults,
    suite: &BenchmarkSuite,
    expected: &BTreeMap<String, String>,
) -> Result<(), BenchmarkError> {
    if results.suite_id != suite.suite_id || results.cases.len() != expected.len() {
        return Err(BenchmarkError::Invalid(format!(
            "{label} result set must contain every case from suite {} exactly once",
            suite.suite_id
        )));
    }
    let mut seen = BTreeSet::new();
    for result in &results.cases {
        if !seen.insert(result.case_id.clone()) {
            return Err(BenchmarkError::Invalid(format!(
                "{label} contains duplicate case {}",
                result.case_id
            )));
        }
        let expected_split = expected.get(&result.case_id).ok_or_else(|| {
            BenchmarkError::Invalid(format!("{label} contains unknown case {}", result.case_id))
        })?;
        if &result.split != expected_split {
            return Err(BenchmarkError::Invalid(format!(
                "{label} case {} was assigned to the wrong split",
                result.case_id
            )));
        }
        for (field, value) in [
            ("quality_score", result.quality_score),
            ("cost_usd", result.cost_usd),
            ("latency_seconds", result.latency_seconds),
        ] {
            if !value.is_finite() || value < 0.0 {
                return Err(BenchmarkError::Invalid(format!(
                    "{label} case {} has invalid {field}",
                    result.case_id
                )));
            }
        }
        if result.quality_score > 100.0 {
            return Err(BenchmarkError::Invalid(format!(
                "{label} case {} quality_score exceeds 100",
                result.case_id
            )));
        }
    }
    Ok(())
}

fn summarize(cases: &[CaseResult]) -> BTreeMap<String, SplitMetrics> {
    let mut map = BTreeMap::new();
    for split in ["core", "holdout", "regression", "all"] {
        let filtered: Vec<&CaseResult> = cases
            .iter()
            .filter(|case| split == "all" || case.split == split)
            .collect();
        let count = filtered.len();
        let quality = filtered.iter().map(|case| case.quality_score).sum::<f64>() / count as f64;
        let success = filtered.iter().filter(|case| case.success).count() as f64 / count as f64;
        let critical = filtered
            .iter()
            .map(|case| u64::from(case.critical_errors))
            .sum();
        let unsupported = filtered
            .iter()
            .map(|case| u64::from(case.unsupported_claims))
            .sum();
        let cost = filtered.iter().map(|case| case.cost_usd).sum::<f64>() / count as f64;
        let mut latencies: Vec<f64> = filtered.iter().map(|case| case.latency_seconds).collect();
        latencies.sort_by(f64::total_cmp);
        let median = if count % 2 == 0 {
            (latencies[count / 2 - 1] + latencies[count / 2]) / 2.0
        } else {
            latencies[count / 2]
        };
        map.insert(
            split.into(),
            SplitMetrics {
                cases: count,
                mean_quality: quality,
                success_rate: success,
                critical_errors: critical,
                unsupported_claims: unsupported,
                mean_cost_usd: cost,
                median_latency_seconds: median,
            },
        );
    }
    map
}

fn build_deltas(
    baseline: &BTreeMap<String, SplitMetrics>,
    candidate: &BTreeMap<String, SplitMetrics>,
) -> BTreeMap<String, MetricDelta> {
    baseline
        .iter()
        .map(|(split, before)| {
            let after = &candidate[split];
            let percent = |new: f64, old: f64| {
                if old > 0.0 {
                    Some((new - old) / old)
                } else {
                    None
                }
            };
            (
                split.clone(),
                MetricDelta {
                    quality: after.mean_quality - before.mean_quality,
                    success_rate: after.success_rate - before.success_rate,
                    critical_errors: after.critical_errors as i64 - before.critical_errors as i64,
                    unsupported_claims: after.unsupported_claims as i64
                        - before.unsupported_claims as i64,
                    mean_cost_usd: after.mean_cost_usd - before.mean_cost_usd,
                    mean_cost_percent: percent(after.mean_cost_usd, before.mean_cost_usd),
                    median_latency_seconds: after.median_latency_seconds
                        - before.median_latency_seconds,
                    median_latency_percent: percent(
                        after.median_latency_seconds,
                        before.median_latency_seconds,
                    ),
                },
            )
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_suite() -> BenchmarkSuite {
        BenchmarkSuite {
            suite_id: "test-suite".into(),
            version: "1".into(),
            purpose: "test".into(),
            cases: vec![
                BenchmarkCase {
                    case_id: "core-1".into(),
                    split: "core".into(),
                    task_type: "x".into(),
                    objective: "x".into(),
                    must_test: vec![],
                },
                BenchmarkCase {
                    case_id: "holdout-1".into(),
                    split: "holdout".into(),
                    task_type: "x".into(),
                    objective: "x".into(),
                    must_test: vec![],
                },
                BenchmarkCase {
                    case_id: "regression-1".into(),
                    split: "regression".into(),
                    task_type: "x".into(),
                    objective: "x".into(),
                    must_test: vec![],
                },
            ],
        }
    }

    fn result_set(version: &str, quality: [f64; 3], cost: [f64; 3]) -> BenchmarkResults {
        BenchmarkResults {
            suite_id: "test-suite".into(),
            dataset_id: "fixed-v1".into(),
            system_version: version.into(),
            model_and_tool_config: "same-models".into(),
            rubric_version: "rubric-1".into(),
            evaluator_blinded: true,
            cases: ["core-1", "holdout-1", "regression-1"]
                .iter()
                .enumerate()
                .map(|(index, id)| CaseResult {
                    case_id: (*id).into(),
                    split: ["core", "holdout", "regression"][index].into(),
                    task_type: "x".into(),
                    success: true,
                    quality_score: quality[index],
                    critical_errors: 0,
                    unsupported_claims: 0,
                    cost_usd: cost[index],
                    latency_seconds: 10.0,
                })
                .collect(),
        }
    }

    #[test]
    fn passes_all_promotion_gates_only_with_required_attestations() {
        let suite = sample_suite();
        let before = result_set("baseline", [80.0, 80.0, 80.0], [0.10, 0.10, 0.10]);
        let after = result_set("candidate", [81.0, 82.0, 80.0], [0.10, 0.10, 0.10]);
        let reviews = ReviewAttestations {
            paired_configuration_verified: true,
            holdout_blinded: true,
            tests_passed: true,
            security_review_passed: true,
            independent_evaluator_passed: true,
            adversarial_review_passed: true,
            evidence_references: vec!["CI run 123".into()],
        };
        let report =
            evaluate_promotion(&suite, &before, &after, &reviews, &GateConfig::default()).unwrap();
        assert!(report.eligible_for_human_approval);
    }

    #[test]
    fn rejects_missing_split_or_unblinded_holdout() {
        let suite = sample_suite();
        let mut before = result_set("baseline", [80.0, 80.0, 80.0], [0.1, 0.1, 0.1]);
        before.evaluator_blinded = false;
        let after = result_set("candidate", [80.0, 82.0, 80.0], [0.1, 0.1, 0.1]);
        let reviews = ReviewAttestations {
            paired_configuration_verified: true,
            holdout_blinded: false,
            tests_passed: true,
            security_review_passed: true,
            independent_evaluator_passed: true,
            adversarial_review_passed: true,
            evidence_references: vec!["CI".into()],
        };
        assert!(
            evaluate_promotion(&suite, &before, &after, &reviews, &GateConfig::default()).is_err()
        );
    }

    #[test]
    fn critical_errors_block_promotion_even_when_quality_improves() {
        let suite = sample_suite();
        let before = result_set("baseline", [80.0, 80.0, 80.0], [0.1, 0.1, 0.1]);
        let mut after = result_set("candidate", [90.0, 90.0, 90.0], [0.1, 0.1, 0.1]);
        after.cases[0].critical_errors = 1;
        let reviews = ReviewAttestations {
            paired_configuration_verified: true,
            holdout_blinded: true,
            tests_passed: true,
            security_review_passed: true,
            independent_evaluator_passed: true,
            adversarial_review_passed: true,
            evidence_references: vec!["CI".into()],
        };
        let report =
            evaluate_promotion(&suite, &before, &after, &reviews, &GateConfig::default()).unwrap();
        assert!(!report.eligible_for_human_approval);
        assert!(
            report
                .blockers
                .iter()
                .any(|blocker| blocker.contains("critical"))
        );
    }
}
