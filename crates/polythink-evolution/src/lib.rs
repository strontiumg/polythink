//! PolyThink's separate Evolution Council and approval-gated candidate lifecycle.
//!
//! This crate never edits production during proposal generation or evaluation.
//! It writes proposals and candidate files beneath .polythink/evolution, and
//! promotion requires a passing paired benchmark report plus an explicit
//! human-approved command.

use polythink_benchmark::EvaluationReport;
use polythink_orchestrator::{AgentOutcome, AgentTask};
use polythink_runtime::{AgentPrompt, Runtime, RuntimeError};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs,
    io::Write,
    path::{Component, Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};
use uuid::Uuid;

const EVOLUTION_LEAD: &str = "pt-evolution-lead";
const COUNCIL: [AgentCard; 10] = [
    AgentCard {
        id: "pt-evo-reasoning-optimizer",
        card: include_str!("../../../agents/pt-evo-reasoning-optimizer.md"),
    },
    AgentCard {
        id: "pt-evo-memory-engineer",
        card: include_str!("../../../agents/pt-evo-memory-engineer.md"),
    },
    AgentCard {
        id: "pt-evo-prompt-architect",
        card: include_str!("../../../agents/pt-evo-prompt-architect.md"),
    },
    AgentCard {
        id: "pt-evo-benchmark-specialist",
        card: include_str!("../../../agents/pt-evo-benchmark-specialist.md"),
    },
    AgentCard {
        id: "pt-evo-model-researcher",
        card: include_str!("../../../agents/pt-evo-model-researcher.md"),
    },
    AgentCard {
        id: "pt-evo-architecture-optimizer",
        card: include_str!("../../../agents/pt-evo-architecture-optimizer.md"),
    },
    AgentCard {
        id: "pt-evo-performance-analyst",
        card: include_str!("../../../agents/pt-evo-performance-analyst.md"),
    },
    AgentCard {
        id: "pt-evo-adversarial-reviewer",
        card: include_str!("../../../agents/pt-evo-adversarial-reviewer.md"),
    },
    AgentCard {
        id: "pt-evo-reliability-engineer",
        card: include_str!("../../../agents/pt-evo-reliability-engineer.md"),
    },
    AgentCard {
        id: "pt-evo-independent-evaluator",
        card: include_str!("../../../agents/pt-evo-independent-evaluator.md"),
    },
];

const MAX_TARGET_FILES: usize = 8;
const MAX_TARGET_FILE_BYTES: usize = 256 * 1024;
const MAX_TOTAL_TARGET_BYTES: usize = 1024 * 1024;
const MAX_PROPOSAL_CHANGES: usize = 8;
const DEFAULT_TEMPERATURE: f64 = 0.2;

#[derive(Debug, Clone, Copy)]
struct AgentCard {
    id: &'static str,
    card: &'static str,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvolutionTargetFile {
    pub path: String,
    pub content: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvolutionInput {
    pub baseline_version: String,
    pub diagnostics: String,
    pub benchmark_history: String,
    #[serde(default)]
    pub evidence_references: Vec<String>,
    pub target_files: Vec<EvolutionTargetFile>,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum EvolutionRecommendation {
    TestCandidate,
    KeepCurrent,
    NeedsMoreEvidence,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProposedChange {
    pub target_path: String,
    pub reason: String,
    pub base_sha256: String,
    pub proposed_content: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvolutionProposal {
    pub proposal_id: String,
    pub baseline_version: String,
    pub candidate_version: String,
    pub title: String,
    pub observed_failure_pattern: String,
    pub root_cause_hypothesis: String,
    pub competing_causes: Vec<String>,
    pub changes: Vec<ProposedChange>,
    pub expected_benefit: String,
    pub falsifiable_hypothesis: String,
    pub risks_and_regressions: Vec<String>,
    pub benchmark_plan: Vec<String>,
    pub rollback_steps: Vec<String>,
    pub recommendation: EvolutionRecommendation,
    pub unresolved_dissent: Vec<String>,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IndependentCouncilReview {
    pub agent_id: String,
    pub review: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CouncilExchange {
    pub round: u8,
    pub agent_id: String,
    pub proposal_before: String,
    pub challenge: String,
    pub lead_response: String,
    pub same_agent_rebuttal: String,
    pub lead_resolution: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvolutionRun {
    pub proposal: EvolutionProposal,
    pub independent_reviews: Vec<IndependentCouncilReview>,
    pub exchanges: Vec<CouncilExchange>,
    pub final_rationale: String,
    pub provider_calls_estimate: usize,
}

#[derive(Debug, thiserror::Error)]
pub enum EvolutionError {
    #[error("invalid evolution input: {0}")]
    InvalidInput(String),
    #[error("provider/runtime error: {0}")]
    Runtime(#[from] RuntimeError),
    #[error("Council agent {agent_id} failed: {detail}")]
    AgentFailed { agent_id: String, detail: String },
    #[error("Evolution Lead returned invalid JSON")]
    InvalidLeadOutput,
    #[error("candidate storage error: {0}")]
    Storage(String),
    #[error("promotion blocked: {0}")]
    PromotionBlocked(String),
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ProposalRevision {
    resolution: String,
    proposal: EvolutionProposalDraft,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct FinalDecision {
    recommendation: EvolutionRecommendation,
    rationale: String,
    unresolved_dissent: Vec<String>,
    proposal: EvolutionProposalDraft,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct EvolutionProposalDraft {
    title: String,
    observed_failure_pattern: String,
    root_cause_hypothesis: String,
    competing_causes: Vec<String>,
    changes: Vec<ProposedChangeDraft>,
    expected_benefit: String,
    falsifiable_hypothesis: String,
    risks_and_regressions: Vec<String>,
    benchmark_plan: Vec<String>,
    rollback_steps: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ProposedChangeDraft {
    target_path: String,
    reason: String,
    proposed_content: String,
}

pub async fn run_evolution_council(
    runtime: &Runtime,
    input: EvolutionInput,
) -> Result<EvolutionRun, EvolutionError> {
    validate_input(&input)?;
    let baseline_files = format_baseline_files(&input.target_files);
    let diagnostics = format!(
        "BASELINE VERSION: {}

OBSERVED DIAGNOSTICS:
{}

PRIOR BENCHMARK HISTORY:
{}

EVIDENCE REFERENCES:
{}

BASELINE TARGET FILES:
{}",
        input.baseline_version,
        input.diagnostics,
        input.benchmark_history,
        input.evidence_references.join(
            "
"
        ),
        baseline_files
    );
    let lead_system = lead_system_prompt();

    // The Evolution Lead creates a hypothesis and a small candidate proposal.
    let first = call_one(
        runtime,
        EVOLUTION_LEAD,
        &lead_system,
        &format!(
            "{diagnostics}

Diagnose the measured failures. Produce one small, reversible candidate proposal. The changes array must contain only files from the supplied BASELINE TARGET FILES list. For every change provide target_path, reason, and the complete proposed_content. Do not write to the active package. Return one JSON object matching the proposal schema."
        ),
        9_000,
    )
    .await?;
    let mut draft = parse_json::<EvolutionProposalDraft>(&first)?;
    validate_draft(&draft, &input.target_files)?;

    // Ten council members inspect the original evidence independently.
    let review_tasks = COUNCIL.iter().map(|agent| AgentTask {
        agent_id: agent.id.to_owned(),
        input: AgentPrompt {
            system: council_system(agent),
            prompt: format!(
                "{diagnostics}

You have not seen the Evolution Lead's proposal or any other Council review. Independently identify likely root causes, missing evidence, candidate risks, tests, and whether a change is warranted. Do not edit files or propose governance changes. Return concise structured Markdown."
            ),
            max_tokens: 3_500,
            temperature: DEFAULT_TEMPERATURE,
        },
    }).collect();
    let outcomes = runtime.run_batch(review_tasks).await?;
    let mut reviews = Vec::with_capacity(COUNCIL.len());
    for outcome in outcomes {
        match outcome {
            AgentOutcome::Completed {
                agent_id, output, ..
            } => {
                reviews.push(IndependentCouncilReview {
                    agent_id,
                    review: output.text,
                });
            }
            AgentOutcome::Failed {
                agent_id, error, ..
            } => {
                return Err(EvolutionError::AgentFailed {
                    agent_id,
                    detail: error,
                });
            }
            AgentOutcome::TimedOut {
                agent_id,
                timeout_ms,
                ..
            } => {
                return Err(EvolutionError::AgentFailed {
                    agent_id,
                    detail: format!("timed out after {timeout_ms} ms"),
                });
            }
        }
    }

    // The same Evolution Lead synthesizes the proposal after independent reviews.
    let review_digest = reviews
        .iter()
        .map(|review| {
            format!(
                "## {}
{}",
                review.agent_id, review.review
            )
        })
        .collect::<Vec<_>>()
        .join(
            "

",
        );
    let synthesis = call_one(
        runtime,
        EVOLUTION_LEAD,
        &lead_system,
        &format!(
            "{diagnostics}

YOUR INITIAL PROPOSAL:
{}

TEN INDEPENDENT COUNCIL REVIEWS:
{review_digest}

Revise the same candidate proposal. Resolve or preserve each material concern. Keep the change minimal and keep all target paths within the supplied eligible target files. Return only the proposal JSON object.",
            serde_json::to_string_pretty(&draft)?
        ),
        9_000,
    ).await?;
    draft = parse_json(&synthesis)?;
    validate_draft(&draft, &input.target_files)?;

    // Each specialist debates only the same Evolution Lead, in canonical order.
    let mut exchanges = Vec::with_capacity(COUNCIL.len());
    for agent in COUNCIL.iter() {
        let before = serde_json::to_string_pretty(&draft)?;
        let prior = reviews
            .iter()
            .find(|review| review.agent_id == agent.id)
            .map(|review| review.review.as_str())
            .unwrap_or("");
        let challenge = call_one(
            runtime,
            agent.id,
            &council_system(agent),
            &format!(
                "{diagnostics}

CURRENT EVOLUTION PROPOSAL:
{before}

YOUR INDEPENDENT FIRST-PASS REVIEW:
{prior}

Challenge this proposal directly to the one Evolution Lead. Focus on the strongest unresolved root-cause, benchmark, safety, privacy, maintainability, cost, or rollback issue. Do not propose weakening any governing invariant."
            ),
            3_500,
        ).await?;

        let response = call_one(
            runtime,
            EVOLUTION_LEAD,
            &lead_system,
            &format!(
                "CURRENT PROPOSAL:
{before}

SPECIALIST {} CHALLENGE:
{challenge}

Respond to this specialist only. Steelman the objection, address each material point, and state what you will accept or reject. The same specialist will rebut you next.",
                agent.id
            ),
            3_500,
        ).await?;

        let rebuttal = call_one(
            runtime,
            agent.id,
            &council_system(agent),
            &format!(
                "CURRENT PROPOSAL:
{before}

YOUR CHALLENGE:
{challenge}

EVOLUTION LEAD RESPONSE:
{response}

You are the same Council specialist who opened this exchange. Rebut unresolved points, accept valid answers, and identify any new regression. Do not repeat resolved objections."
            ),
            3_500,
        ).await?;

        let resolution = call_one(
            runtime,
            EVOLUTION_LEAD,
            &lead_system,
            &format!(
                "CURRENT PROPOSAL:
{before}

SPECIALIST {} CHALLENGE:
{challenge}

YOUR RESPONSE:
{response}

SAME SPECIALIST REBUTTAL:
{rebuttal}

Resolve this exchange and revise the candidate proposal where warranted. Return JSON with exactly two fields: resolution (string) and proposal (the full revised proposal object). Preserve legitimate dissent. Never promote or edit production.",
                agent.id
            ),
            9_000,
        ).await?;
        let revision: ProposalRevision = parse_json(&resolution)?;
        validate_draft(&revision.proposal, &input.target_files)?;
        draft = revision.proposal;
        exchanges.push(CouncilExchange {
            round: 1,
            agent_id: agent.id.to_owned(),
            proposal_before: before,
            challenge,
            lead_response: response,
            same_agent_rebuttal: rebuttal,
            lead_resolution: revision.resolution,
        });
    }

    let decision = call_one(
        runtime,
        EVOLUTION_LEAD,
        &lead_system,
        &format!(
            "{diagnostics}

FINAL PROPOSAL AFTER ALL TEN INDIVIDUAL EXCHANGES:
{}

COUNCIL EXCHANGE LOG:
{}

Choose exactly one recommendation: test_candidate, keep_current, or needs_more_evidence. State the rationale and unresolved dissent. Return JSON with recommendation, rationale, unresolved_dissent, and the complete final proposal. A test_candidate recommendation only authorizes isolated candidate testing; it does not authorize production promotion.",
            serde_json::to_string_pretty(&draft)?,
            serde_json::to_string_pretty(&exchanges)?
        ),
        9_000,
    ).await?;
    let final_decision: FinalDecision = parse_json(&decision)?;
    validate_draft(&final_decision.proposal, &input.target_files)?;

    let proposal = EvolutionProposal {
        proposal_id: format!("EV-{}", Uuid::new_v4()),
        baseline_version: input.baseline_version,
        candidate_version: format!("candidate-{}", &Uuid::new_v4().simple().to_string()[..12]),
        title: final_decision.proposal.title,
        observed_failure_pattern: final_decision.proposal.observed_failure_pattern,
        root_cause_hypothesis: final_decision.proposal.root_cause_hypothesis,
        competing_causes: final_decision.proposal.competing_causes,
        changes: attach_baseline_hashes(final_decision.proposal.changes, &input.target_files)?,
        expected_benefit: final_decision.proposal.expected_benefit,
        falsifiable_hypothesis: final_decision.proposal.falsifiable_hypothesis,
        risks_and_regressions: final_decision.proposal.risks_and_regressions,
        benchmark_plan: final_decision.proposal.benchmark_plan,
        rollback_steps: final_decision.proposal.rollback_steps,
        recommendation: final_decision.recommendation,
        unresolved_dissent: final_decision.unresolved_dissent,
        created_at_unix_ms: now_ms(),
    };

    Ok(EvolutionRun {
        proposal,
        independent_reviews: reviews,
        exchanges,
        final_rationale: final_decision.rationale,
        provider_calls_estimate: 53,
    })
}

fn validate_input(input: &EvolutionInput) -> Result<(), EvolutionError> {
    if input.baseline_version.trim().is_empty() || input.diagnostics.trim().is_empty() {
        return Err(EvolutionError::InvalidInput(
            "baseline_version and diagnostics are required".into(),
        ));
    }
    if input.diagnostics.len() > 256 * 1024 || input.benchmark_history.len() > 256 * 1024 {
        return Err(EvolutionError::InvalidInput(
            "diagnostics or benchmark history exceeds 256 KiB".into(),
        ));
    }
    if input.target_files.is_empty() || input.target_files.len() > MAX_TARGET_FILES {
        return Err(EvolutionError::InvalidInput(format!(
            "between 1 and {MAX_TARGET_FILES} eligible target files are required"
        )));
    }
    let mut total = 0usize;
    let mut paths = BTreeSet::new();
    for file in &input.target_files {
        if !is_eligible_target(&file.path) {
            return Err(EvolutionError::InvalidInput(format!(
                "target path is protected or outside the candidate allowlist: {}",
                file.path
            )));
        }
        if !paths.insert(file.path.clone()) {
            return Err(EvolutionError::InvalidInput(format!(
                "duplicate target path: {}",
                file.path
            )));
        }
        if file.content.len() > MAX_TARGET_FILE_BYTES {
            return Err(EvolutionError::InvalidInput(format!(
                "target file exceeds size limit: {}",
                file.path
            )));
        }
        if contains_secret_material(&file.content) {
            return Err(EvolutionError::InvalidInput(format!(
                "target file appears to contain credential material: {}",
                file.path
            )));
        }
        total += file.content.len();
    }
    if total > MAX_TOTAL_TARGET_BYTES {
        return Err(EvolutionError::InvalidInput(
            "total target file context exceeds 1 MiB".into(),
        ));
    }
    Ok(())
}

fn validate_draft(
    draft: &EvolutionProposalDraft,
    allowed_files: &[EvolutionTargetFile],
) -> Result<(), EvolutionError> {
    if draft.title.trim().is_empty()
        || draft.root_cause_hypothesis.trim().is_empty()
        || draft.falsifiable_hypothesis.trim().is_empty()
        || draft.changes.is_empty()
        || draft.changes.len() > MAX_PROPOSAL_CHANGES
    {
        return Err(EvolutionError::InvalidInput(
            "proposal fields or change count are invalid".into(),
        ));
    }
    let allowed: BTreeSet<&str> = allowed_files
        .iter()
        .map(|file| file.path.as_str())
        .collect();
    let mut seen = BTreeSet::new();
    for change in &draft.changes {
        if !allowed.contains(change.target_path.as_str())
            || !seen.insert(change.target_path.as_str())
        {
            return Err(EvolutionError::InvalidInput(format!(
                "proposal changed an unapproved or duplicate path: {}",
                change.target_path
            )));
        }
        if change.proposed_content.trim().is_empty()
            || contains_secret_material(&change.proposed_content)
        {
            return Err(EvolutionError::InvalidInput(format!(
                "proposed content is empty or appears to contain secrets: {}",
                change.target_path
            )));
        }
    }
    Ok(())
}

fn attach_baseline_hashes(
    changes: Vec<ProposedChangeDraft>,
    baseline: &[EvolutionTargetFile],
) -> Result<Vec<ProposedChange>, EvolutionError> {
    changes
        .into_iter()
        .map(|change| {
            let file = baseline
                .iter()
                .find(|file| file.path == change.target_path)
                .ok_or_else(|| {
                    EvolutionError::InvalidInput("target disappeared from the allowlist".into())
                })?;
            Ok(ProposedChange {
                target_path: change.target_path,
                reason: change.reason,
                base_sha256: sha256_bytes(file.content.as_bytes()),
                proposed_content: change.proposed_content,
            })
        })
        .collect()
}

fn parse_json<T: for<'de> Deserialize<'de>>(input: &str) -> Result<T, EvolutionError> {
    let start = input.find('{').ok_or(EvolutionError::InvalidLeadOutput)?;
    let end = input.rfind('}').ok_or(EvolutionError::InvalidLeadOutput)?;
    if end < start {
        return Err(EvolutionError::InvalidLeadOutput);
    }
    serde_json::from_str(&input[start..=end]).map_err(|_| EvolutionError::InvalidLeadOutput)
}

async fn call_one(
    runtime: &Runtime,
    agent_id: &str,
    system: &str,
    prompt: &str,
    max_tokens: u32,
) -> Result<String, EvolutionError> {
    let outcomes = runtime
        .run_batch(vec![AgentTask {
            agent_id: agent_id.to_owned(),
            input: AgentPrompt {
                system: system.to_owned(),
                prompt: prompt.to_owned(),
                max_tokens,
                temperature: DEFAULT_TEMPERATURE,
            },
        }])
        .await?;
    match outcomes.into_iter().next() {
        Some(AgentOutcome::Completed { output, .. }) if !output.text.trim().is_empty() => {
            Ok(output.text)
        }
        Some(AgentOutcome::Completed { .. }) => Err(EvolutionError::AgentFailed {
            agent_id: agent_id.into(),
            detail: "empty output".into(),
        }),
        Some(AgentOutcome::Failed { error, .. }) => Err(EvolutionError::AgentFailed {
            agent_id: agent_id.into(),
            detail: error,
        }),
        Some(AgentOutcome::TimedOut { timeout_ms, .. }) => Err(EvolutionError::AgentFailed {
            agent_id: agent_id.into(),
            detail: format!("timed out after {timeout_ms}ms"),
        }),
        None => Err(EvolutionError::AgentFailed {
            agent_id: agent_id.into(),
            detail: "no result returned".into(),
        }),
    }
}

fn format_baseline_files(files: &[EvolutionTargetFile]) -> String {
    files
        .iter()
        .map(|file| {
            format!(
                "===== {} =====
SHA-256: {}
{}
",
                file.path,
                sha256_bytes(file.content.as_bytes()),
                file.content
            )
        })
        .collect::<Vec<_>>()
        .join(
            "
",
        )
}

fn council_system(agent: &AgentCard) -> String {
    format!(
        "You are the PolyThink Evolution Council specialist {}. Follow the canonical role card below. You are proposing system improvements, not solving the user's task. Never weaken safety, privacy, permission, or human-approval invariants. Never promote or edit production.

{}",
        agent.id, agent.card
    )
}

fn lead_system_prompt() -> String {
    format!(
        "You are the separate PolyThink Evolution Lead ({EVOLUTION_LEAD}), not the task-solving Lead. Improve PolyThink only from measured evidence. Own one evolving candidate proposal and debate each of ten specialists individually. The task Lead and user retain authority. Do not modify production; create an isolated proposal for testing. Never weaken safety rules, permissions, credentials, privacy, or approval gates. Never claim benchmarks ran without inspectable result files. Recommend only test_candidate, keep_current, or needs_more_evidence. A passing benchmark only allows a request for human approval.

Canonical Evolution Lead role card:
{}",
        include_str!("../../../agents/pt-evolution-lead.md")
    )
}

fn contains_secret_material(content: &str) -> bool {
    let lower = content.to_ascii_lowercase();
    lower.contains("-----begin private key-----")
        || lower.contains("-----begin rsa private key-----")
        || lower.contains("ghp_")
        || lower.contains("sk-live-")
        || lower.contains("sk-proj-")
        || lower.contains("xoxb-")
        || lower.contains("bearer eyj")
}

fn sha256_bytes(bytes: &[u8]) -> String {
    let mut hash = Sha256::new();
    hash.update(bytes);
    format!("{:x}", hash.finalize())
}

fn now_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis()
}

pub fn is_eligible_target(path: &str) -> bool {
    let candidate = Path::new(path);
    if candidate.is_absolute()
        || candidate
            .components()
            .any(|c| !matches!(c, Component::Normal(_)))
    {
        return false;
    }
    if path.starts_with("agents/") {
        if candidate.components().count() != 2 {
            return false;
        }
        let protected = [
            "agents/pt-evolution-lead.md",
            "agents/pt-evo-adversarial-reviewer.md",
            "agents/pt-evo-benchmark-specialist.md",
            "agents/pt-evo-independent-evaluator.md",
        ];
        let filename = candidate
            .file_name()
            .and_then(|name| name.to_str())
            .unwrap_or_default();
        return filename.starts_with("pt-")
            && filename.ends_with(".md")
            && !protected.contains(&path);
    }
    if path.starts_with("skill/references/") {
        return candidate.components().count() == 3
            && path != "skill/references/evolution-engine.md"
            && path.ends_with(".md");
    }
    if path.starts_with("skill/templates/") {
        return candidate.components().count() == 3
            && !path.starts_with("skill/templates/evolution")
            && path.ends_with(".md");
    }
    if path.starts_with("sdk_runtime/") {
        return candidate.components().count() == 2
            && !path.contains("/scripts/")
            && !path.contains("/security")
            && [".md", ".toml", ".json", ".py"]
                .iter()
                .any(|ext| path.ends_with(ext));
    }
    false
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct CandidateManifest {
    proposal_id: String,
    baseline_version: String,
    candidate_version: String,
    changes: Vec<CandidateManifestEntry>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct CandidateManifestEntry {
    path: String,
    base_sha256: String,
    candidate_sha256: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReleaseReceipt {
    pub release_id: String,
    pub proposal_id: String,
    pub promoted_at_unix_ms: u128,
    pub changes: Vec<ReleaseFileReceipt>,
    pub rolled_back: bool,
    pub human_approved: bool,
    pub benchmark_candidate_version: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReleaseFileReceipt {
    pub path: String,
    pub base_sha256: String,
    pub promoted_sha256: String,
    pub backup_relative_path: String,
}

pub struct EvolutionStore {
    workspace: PathBuf,
    root: PathBuf,
}

impl EvolutionStore {
    pub fn open_workspace(workspace: &Path) -> Result<Self, EvolutionError> {
        let workspace = workspace.canonicalize()?;
        let state = workspace.join(".polythink");
        if state.exists() && fs::symlink_metadata(&state)?.file_type().is_symlink() {
            return Err(EvolutionError::Storage(
                ".polythink must not be a symlink".into(),
            ));
        }
        fs::create_dir_all(&state)?;
        let root = state.join("evolution");
        if root.exists() && fs::symlink_metadata(&root)?.file_type().is_symlink() {
            return Err(EvolutionError::Storage(
                "evolution directory must not be a symlink".into(),
            ));
        }
        for name in [
            "proposals",
            "candidates",
            "runs",
            "releases",
            "memory",
            "quarantine",
        ] {
            let path = root.join(name);
            if path.exists() && fs::symlink_metadata(&path)?.file_type().is_symlink() {
                return Err(EvolutionError::Storage(format!(
                    "{name} directory must not be a symlink"
                )));
            }
            fs::create_dir_all(path)?;
        }
        let canonical_root = root.canonicalize()?;
        if !canonical_root.starts_with(&workspace) {
            return Err(EvolutionError::Storage(
                "evolution storage resolves outside workspace".into(),
            ));
        }
        Ok(Self {
            workspace,
            root: canonical_root,
        })
    }

    pub fn root(&self) -> &Path {
        &self.root
    }

    pub fn load_target_files(
        &self,
        requested_paths: &[String],
    ) -> Result<Vec<EvolutionTargetFile>, EvolutionError> {
        if requested_paths.is_empty() || requested_paths.len() > MAX_TARGET_FILES {
            return Err(EvolutionError::InvalidInput(format!(
                "between 1 and {MAX_TARGET_FILES} target paths are required"
            )));
        }
        let mut seen = BTreeSet::new();
        let mut total = 0usize;
        let mut files = Vec::with_capacity(requested_paths.len());
        for relative in requested_paths {
            if !is_eligible_target(relative) || !seen.insert(relative.as_str()) {
                return Err(EvolutionError::InvalidInput(format!(
                    "target path is duplicated, protected, or not eligible: {relative}"
                )));
            }
            let path = self.workspace_target_path(relative)?;
            if path.is_symlink() || !path.is_file() {
                return Err(EvolutionError::InvalidInput(format!(
                    "target must be an existing regular file: {relative}"
                )));
            }
            let canonical = path.canonicalize()?;
            if !canonical.starts_with(&self.workspace) {
                return Err(EvolutionError::Storage(format!(
                    "target resolves outside workspace: {relative}"
                )));
            }
            let metadata = fs::metadata(&canonical)?;
            if metadata.len() as usize > MAX_TARGET_FILE_BYTES {
                return Err(EvolutionError::InvalidInput(format!(
                    "target exceeds size limit: {relative}"
                )));
            }
            let content = fs::read_to_string(&canonical)?;
            if contains_secret_material(&content) {
                return Err(EvolutionError::InvalidInput(format!(
                    "target appears to contain credential material: {relative}"
                )));
            }
            total += content.len();
            files.push(EvolutionTargetFile {
                path: relative.clone(),
                content,
            });
        }
        if total > MAX_TOTAL_TARGET_BYTES {
            return Err(EvolutionError::InvalidInput(
                "total target content exceeds 1 MiB".into(),
            ));
        }
        Ok(files)
    }

    pub fn save_run(&self, run: &EvolutionRun) -> Result<PathBuf, EvolutionError> {
        validate_id(&run.proposal.proposal_id)?;
        let proposal_dir = self.root.join("proposals").join(&run.proposal.proposal_id);
        let candidate_dir = self.root.join("candidates").join(&run.proposal.proposal_id);
        if proposal_dir.exists() || candidate_dir.exists() {
            return Err(EvolutionError::Storage("proposal ID already exists".into()));
        }
        fs::create_dir_all(&proposal_dir)?;
        let files_root = candidate_dir.join("files");
        fs::create_dir_all(&files_root)?;
        let mut manifest_entries = Vec::new();

        for change in &run.proposal.changes {
            if !is_eligible_target(&change.target_path) {
                return Err(EvolutionError::Storage(format!(
                    "protected candidate path: {}",
                    change.target_path
                )));
            }
            let active = self.workspace_target_path(&change.target_path)?;
            if active.is_symlink()
                || !active.is_file()
                || sha256_file(&active)? != change.base_sha256
            {
                return Err(EvolutionError::Storage(format!(
                    "baseline changed or is unsafe: {}",
                    change.target_path
                )));
            }
            let relative = Path::new(&change.target_path);
            let target = files_root.join(relative);
            let parent = target
                .parent()
                .ok_or_else(|| EvolutionError::Storage("invalid target parent".into()))?;
            fs::create_dir_all(parent)?;
            write_new_file(&target, change.proposed_content.as_bytes())?;
            manifest_entries.push(CandidateManifestEntry {
                path: change.target_path.clone(),
                base_sha256: change.base_sha256.clone(),
                candidate_sha256: sha256_bytes(change.proposed_content.as_bytes()),
            });
        }

        let manifest = CandidateManifest {
            proposal_id: run.proposal.proposal_id.clone(),
            baseline_version: run.proposal.baseline_version.clone(),
            candidate_version: run.proposal.candidate_version.clone(),
            changes: manifest_entries,
        };
        write_json_new(&proposal_dir.join("proposal.json"), &run.proposal)?;
        write_json_new(&proposal_dir.join("council-log.json"), &run.exchanges)?;
        write_json_new(
            &proposal_dir.join("independent-reviews.json"),
            &run.independent_reviews,
        )?;
        write_json_new(&candidate_dir.join("manifest.json"), &manifest)?;
        let report = render_evolution_report(run);
        write_new_file(&proposal_dir.join("evolution-report.md"), report.as_bytes())?;
        write_new_file(
            &proposal_dir.join("final-rationale.md"),
            run.final_rationale.as_bytes(),
        )?;
        let event = serde_json::json!({
            "event_type":"proposal_created",
            "proposal_id":run.proposal.proposal_id,
            "created_at_unix_ms":run.proposal.created_at_unix_ms,
            "recommendation":run.proposal.recommendation,
            "provider_calls_estimate":run.provider_calls_estimate
        });
        append_jsonl(&self.root.join("memory/evolution-events.jsonl"), &event)?;
        Ok(proposal_dir)
    }

    pub fn load_proposal(&self, proposal_id: &str) -> Result<EvolutionProposal, EvolutionError> {
        validate_id(proposal_id)?;
        Ok(serde_json::from_slice(&fs::read(
            self.root
                .join("proposals")
                .join(proposal_id)
                .join("proposal.json"),
        )?)?)
    }

    pub fn promote_candidate(
        &self,
        proposal_id: &str,
        report: &EvaluationReport,
        human_approved: bool,
    ) -> Result<ReleaseReceipt, EvolutionError> {
        validate_id(proposal_id)?;
        if !human_approved {
            return Err(EvolutionError::PromotionBlocked(
                "explicit human approval is required".into(),
            ));
        }
        if !report.eligible_for_human_approval
            || !report.blockers.is_empty()
            || report.gates.is_empty()
            || report.gates.values().any(|passed| !passed)
        {
            return Err(EvolutionError::PromotionBlocked(
                "paired benchmark gates are incomplete, failed, or contain blockers".into(),
            ));
        }
        let proposal = self.load_proposal(proposal_id)?;
        if proposal.recommendation != EvolutionRecommendation::TestCandidate {
            return Err(EvolutionError::PromotionBlocked(
                "Evolution Lead did not recommend test_candidate".into(),
            ));
        }
        if report.baseline_version != proposal.baseline_version
            || report.candidate_version != proposal.candidate_version
        {
            return Err(EvolutionError::PromotionBlocked(
                "benchmark report does not match this proposal's exact versions".into(),
            ));
        }

        let candidate_dir = self.root.join("candidates").join(proposal_id);
        let manifest: CandidateManifest =
            serde_json::from_slice(&fs::read(candidate_dir.join("manifest.json"))?)?;
        if manifest.proposal_id != proposal_id || manifest.changes.len() != proposal.changes.len() {
            return Err(EvolutionError::PromotionBlocked(
                "candidate manifest does not match proposal".into(),
            ));
        }
        for change in &proposal.changes {
            let matching: Vec<_> = manifest
                .changes
                .iter()
                .filter(|entry| entry.path == change.target_path)
                .collect();
            if matching.len() != 1
                || matching[0].base_sha256 != change.base_sha256
                || matching[0].candidate_sha256 != sha256_bytes(change.proposed_content.as_bytes())
            {
                return Err(EvolutionError::PromotionBlocked(
                    "candidate manifest contents do not match the saved proposal".into(),
                ));
            }
        }

        let release_id = format!("REL-{}", Uuid::new_v4());
        let release_dir = self.root.join("releases").join(&release_id);
        let backup_root = release_dir.join("backup");
        fs::create_dir_all(&backup_root)?;
        let mut receipt = ReleaseReceipt {
            release_id: release_id.clone(),
            proposal_id: proposal_id.into(),
            promoted_at_unix_ms: now_ms(),
            changes: Vec::new(),
            rolled_back: false,
            human_approved: true,
            benchmark_candidate_version: report.candidate_version.clone(),
        };

        for entry in &manifest.changes {
            if !is_eligible_target(&entry.path) {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "protected target {}",
                    entry.path
                )));
            }
            let current = self.workspace_target_path(&entry.path)?;
            let candidate = candidate_dir.join("files").join(&entry.path);
            if !current.is_file() || current.symlink_metadata()?.file_type().is_symlink() {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "active target missing or symlinked: {}",
                    entry.path
                )));
            }
            let canonical_parent = current
                .parent()
                .ok_or_else(|| EvolutionError::PromotionBlocked("target has no parent".into()))?
                .canonicalize()?;
            if !canonical_parent.starts_with(&self.workspace) {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "active target parent escapes workspace: {}",
                    entry.path
                )));
            }
            let canonical_candidate = candidate.canonicalize()?;
            if !canonical_candidate.starts_with(candidate_dir.canonicalize()?)
                || candidate.is_symlink()
            {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "candidate file escapes candidate directory: {}",
                    entry.path
                )));
            }
            let current_hash = sha256_file(&current)?;
            if current_hash != entry.base_sha256 {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "active target changed since proposal: {}",
                    entry.path
                )));
            }
            if sha256_file(&candidate)? != entry.candidate_sha256 {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "candidate file hash mismatch: {}",
                    entry.path
                )));
            }
            let backup = backup_root.join(&entry.path);
            fs::create_dir_all(backup.parent().expect("backup path has parent"))?;
            fs::copy(&current, &backup)?;
            receipt.changes.push(ReleaseFileReceipt {
                path: entry.path.clone(),
                base_sha256: entry.base_sha256.clone(),
                promoted_sha256: entry.candidate_sha256.clone(),
                backup_relative_path: format!("backup/{}", entry.path),
            });
        }

        let mut promoted = Vec::new();
        for entry in &manifest.changes {
            let destination = self.workspace_target_path(&entry.path)?;
            let source = candidate_dir.join("files").join(&entry.path);
            match atomic_replace(&source, &destination) {
                Ok(()) => promoted.push(entry.path.clone()),
                Err(error) => {
                    for path in promoted.iter().rev() {
                        let backup = backup_root.join(path);
                        let destination = self.workspace.join(path);
                        let _ = fs::copy(backup, destination);
                    }
                    return Err(EvolutionError::Io(error));
                }
            }
        }
        write_json_new(&release_dir.join("release-receipt.json"), &receipt)?;
        append_jsonl(
            &self.root.join("memory/evolution-events.jsonl"),
            &serde_json::json!({
                "event_type":"candidate_promoted",
                "proposal_id":proposal_id,
                "release_id":release_id,
                "promoted_at_unix_ms":receipt.promoted_at_unix_ms
            }),
        )?;
        Ok(receipt)
    }

    pub fn rollback(&self, release_id: &str) -> Result<ReleaseReceipt, EvolutionError> {
        validate_id(release_id)?;
        let release_dir = self.root.join("releases").join(release_id);
        let receipt_path = release_dir.join("release-receipt.json");
        let mut receipt: ReleaseReceipt = serde_json::from_slice(&fs::read(&receipt_path)?)?;
        if fs::symlink_metadata(&release_dir)?.file_type().is_symlink() {
            return Err(EvolutionError::PromotionBlocked(
                "release directory must not be a symlink".into(),
            ));
        }
        if receipt.rolled_back {
            return Err(EvolutionError::PromotionBlocked(
                "release has already been rolled back".into(),
            ));
        }
        for change in &receipt.changes {
            if !is_eligible_target(&change.path) {
                return Err(EvolutionError::PromotionBlocked(
                    "release receipt contains protected path".into(),
                ));
            }
            let destination = self.workspace_target_path(&change.path)?;
            if destination.is_symlink() || !destination.is_file() {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "rollback target missing or symlinked: {}",
                    change.path
                )));
            }
            let canonical_parent = destination
                .parent()
                .ok_or_else(|| {
                    EvolutionError::PromotionBlocked("rollback target has no parent".into())
                })?
                .canonicalize()?;
            if !canonical_parent.starts_with(&self.workspace) {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "rollback target parent escapes workspace: {}",
                    change.path
                )));
            }
            if sha256_file(&destination)? != change.promoted_sha256 {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "refusing rollback because {} changed after promotion",
                    change.path
                )));
            }
            if change.backup_relative_path != format!("backup/{}", change.path) {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "release receipt backup path does not match target: {}",
                    change.path
                )));
            }
            let backup = release_dir.join(&change.backup_relative_path);
            if backup.is_symlink() {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "rollback backup is symlinked: {}",
                    change.path
                )));
            }
            let canonical_backup_parent = backup
                .parent()
                .ok_or_else(|| EvolutionError::PromotionBlocked("backup has no parent".into()))?
                .canonicalize()?;
            if !canonical_backup_parent.starts_with(release_dir.canonicalize()?) {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "rollback backup escapes release directory: {}",
                    change.path
                )));
            }
            if sha256_file(&backup)? != change.base_sha256 {
                return Err(EvolutionError::PromotionBlocked(format!(
                    "backup hash mismatch: {}",
                    change.path
                )));
            }
        }
        for change in &receipt.changes {
            let destination = self.workspace_target_path(&change.path)?;
            let backup = release_dir.join(&change.backup_relative_path);
            atomic_replace(&backup, &destination)?;
        }
        receipt.rolled_back = true;
        let temp = receipt_path.with_extension("json.tmp");
        fs::write(&temp, serde_json::to_vec_pretty(&receipt)?)?;
        fs::rename(temp, &receipt_path)?;
        append_jsonl(
            &self.root.join("memory/evolution-events.jsonl"),
            &serde_json::json!({
                "event_type":"candidate_rolled_back",
                "proposal_id":receipt.proposal_id,
                "release_id":release_id,
                "rolled_back_at_unix_ms":now_ms()
            }),
        )?;
        Ok(receipt)
    }

    fn workspace_target_path(&self, relative: &str) -> Result<PathBuf, EvolutionError> {
        if !is_eligible_target(relative) {
            return Err(EvolutionError::InvalidInput(format!(
                "target path is not eligible: {relative}"
            )));
        }
        let mut path = self.workspace.clone();
        for component in Path::new(relative).components() {
            let Component::Normal(part) = component else {
                return Err(EvolutionError::InvalidInput(format!(
                    "target path is not normalized: {relative}"
                )));
            };
            path.push(part);
            if fs::symlink_metadata(&path)?.file_type().is_symlink() {
                return Err(EvolutionError::Storage(format!(
                    "target path contains a symlink: {relative}"
                )));
            }
        }
        Ok(path)
    }
}

fn validate_id(id: &str) -> Result<(), EvolutionError> {
    if id.is_empty()
        || id.len() > 80
        || !id.chars().all(|ch| ch.is_ascii_alphanumeric() || ch == '-')
    {
        return Err(EvolutionError::Storage(
            "invalid proposal/release ID".into(),
        ));
    }
    Ok(())
}

fn write_new_file(path: &Path, bytes: &[u8]) -> Result<(), EvolutionError> {
    let mut file = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)?;
    file.write_all(bytes)?;
    file.sync_all()?;
    Ok(())
}

fn write_json_new<T: Serialize>(path: &Path, value: &T) -> Result<(), EvolutionError> {
    write_new_file(path, &serde_json::to_vec_pretty(value)?)
}

fn append_jsonl(path: &Path, value: &serde_json::Value) -> Result<(), EvolutionError> {
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)?;
    serde_json::to_writer(&mut file, value)?;
    file.write_all(
        b"
",
    )?;
    file.sync_all()?;
    Ok(())
}

fn atomic_replace(source: &Path, destination: &Path) -> Result<(), std::io::Error> {
    let temp = destination.with_extension(format!("polythink-tmp-{}", Uuid::new_v4()));
    fs::copy(source, &temp)?;
    fs::rename(temp, destination)?;
    Ok(())
}

fn sha256_file(path: &Path) -> Result<String, EvolutionError> {
    Ok(sha256_bytes(&fs::read(path)?))
}

fn render_evolution_report(run: &EvolutionRun) -> String {
    let mut text = format!(
        "# Evolution Council Report

- Proposal: {}
- Baseline: {}
- Candidate: {}
- Recommendation: {:?}
- Estimated provider calls: {}

## Observed failure pattern

{}

## Root-cause hypothesis

{}

## Expected benefit

{}

## Falsifiable hypothesis

{}

## Risks and regressions

{}

## Benchmark plan

{}

## Rollback plan

{}

## Unresolved dissent

{}
",
        run.proposal.proposal_id,
        run.proposal.baseline_version,
        run.proposal.candidate_version,
        run.proposal.recommendation,
        run.provider_calls_estimate,
        run.proposal.observed_failure_pattern,
        run.proposal.root_cause_hypothesis,
        run.proposal.expected_benefit,
        run.proposal.falsifiable_hypothesis,
        run.proposal.risks_and_regressions.join(
            "
- "
        ),
        run.proposal.benchmark_plan.join(
            "
- "
        ),
        run.proposal.rollback_steps.join(
            "
- "
        ),
        run.proposal.unresolved_dissent.join(
            "
- "
        )
    );
    text.push_str(
        "
## Proposed file changes
",
    );
    for change in &run.proposal.changes {
        text.push_str(&format!(
            "
### {}

{}
",
            change.target_path, change.reason
        ));
    }
    text
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_run(base: &Path) -> EvolutionRun {
        let target = "agents/pt-research-evidence.md";
        let old = fs::read_to_string(base.join(target)).unwrap();
        EvolutionRun {
            proposal: EvolutionProposal {
                proposal_id: "EV-test-001".into(),
                baseline_version: "14.0.0".into(),
                candidate_version: "candidate-test".into(),
                title: "Improve citation handling".into(),
                observed_failure_pattern: "One failure".into(),
                root_cause_hypothesis: "Prompt lacks source-date check".into(),
                competing_causes: vec!["Provider context".into()],
                changes: vec![ProposedChange {
                    target_path: target.into(),
                    reason: "Make date validation explicit".into(),
                    base_sha256: sha256_bytes(old.as_bytes()),
                    proposed_content: format!("{old}\n\nEvolution test addition.\n"),
                }],
                expected_benefit: "Fewer stale sources".into(),
                falsifiable_hypothesis: "Holdout stale-source cases improve".into(),
                risks_and_regressions: vec!["Longer prompts".into()],
                benchmark_plan: vec!["Run holdout suite".into()],
                rollback_steps: vec!["Restore backup".into()],
                recommendation: EvolutionRecommendation::TestCandidate,
                unresolved_dissent: vec![],
                created_at_unix_ms: now_ms(),
            },
            independent_reviews: vec![],
            exchanges: vec![],
            final_rationale: "Evidence supports an isolated test".into(),
            provider_calls_estimate: 53,
        }
    }

    fn passing_report() -> EvaluationReport {
        EvaluationReport {
            suite_id: "suite".into(),
            baseline_version: "14.0.0".into(),
            candidate_version: "candidate-test".into(),
            baseline: Default::default(),
            candidate: Default::default(),
            deltas: Default::default(),
            gates: [
                "holdout_quality_or_cost",
                "regression_quality",
                "critical_errors",
                "overall_success_rate",
                "mean_cost",
                "median_latency",
                "paired_configuration",
                "independent_evaluator",
                "adversarial_review",
                "tests",
                "security_review",
                "evidence_references",
            ]
            .into_iter()
            .map(|key| (key.to_owned(), true))
            .collect(),
            blockers: vec![],
            eligible_for_human_approval: true,
            note: "Approval required".into(),
        }
    }

    #[test]
    fn candidate_save_does_not_modify_active_package() {
        let temp = tempfile::tempdir().unwrap();
        let agents = temp.path().join("agents");
        fs::create_dir_all(&agents).unwrap();
        fs::write(agents.join("pt-research-evidence.md"), "# baseline\n").unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();
        let before = fs::read(agents.join("pt-research-evidence.md")).unwrap();
        let run = sample_run(temp.path());
        store.save_run(&run).unwrap();
        let after = fs::read(agents.join("pt-research-evidence.md")).unwrap();
        assert_eq!(before, after);
        assert!(
            store
                .root()
                .join("candidates/EV-test-001/files/agents/pt-research-evidence.md")
                .is_file()
        );
    }

    #[test]
    fn promotion_requires_explicit_approval_and_passing_report_then_rolls_back() {
        let temp = tempfile::tempdir().unwrap();
        let agents = temp.path().join("agents");
        fs::create_dir_all(&agents).unwrap();
        let target = agents.join("pt-research-evidence.md");
        fs::write(&target, "# baseline\n").unwrap();
        let baseline = fs::read(&target).unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();
        let run = sample_run(temp.path());
        store.save_run(&run).unwrap();

        assert!(
            store
                .promote_candidate("EV-test-001", &passing_report(), false)
                .is_err()
        );
        let receipt = store
            .promote_candidate("EV-test-001", &passing_report(), true)
            .unwrap();
        assert_ne!(fs::read(&target).unwrap(), baseline);
        let rolled = store.rollback(&receipt.release_id).unwrap();
        assert!(rolled.rolled_back);
        assert_eq!(fs::read(&target).unwrap(), baseline);
    }

    #[test]
    fn rollback_rejects_receipt_retargeting_backup_outside_release() {
        let temp = tempfile::tempdir().unwrap();
        let agents = temp.path().join("agents");
        fs::create_dir_all(&agents).unwrap();
        fs::write(agents.join("pt-research-evidence.md"), "# baseline\n").unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();
        let run = sample_run(temp.path());
        store.save_run(&run).unwrap();
        let receipt = store
            .promote_candidate("EV-test-001", &passing_report(), true)
            .unwrap();

        let receipt_path = store
            .root()
            .join("releases")
            .join(&receipt.release_id)
            .join("release-receipt.json");
        let mut saved: ReleaseReceipt =
            serde_json::from_slice(&fs::read(&receipt_path).unwrap()).unwrap();
        saved.changes[0].backup_relative_path = "../../outside.md".into();
        fs::write(&receipt_path, serde_json::to_vec_pretty(&saved).unwrap()).unwrap();

        assert!(store.rollback(&receipt.release_id).is_err());
        assert_eq!(
            fs::read(agents.join("pt-research-evidence.md")).unwrap(),
            fs::read(
                store
                    .root()
                    .join("candidates/EV-test-001/files/agents/pt-research-evidence.md")
            )
            .unwrap()
        );
    }

    #[test]
    fn promotion_rejects_candidate_manifest_tampering() {
        let temp = tempfile::tempdir().unwrap();
        let agents = temp.path().join("agents");
        fs::create_dir_all(&agents).unwrap();
        fs::write(agents.join("pt-research-evidence.md"), "# baseline\n").unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();
        let run = sample_run(temp.path());
        store.save_run(&run).unwrap();

        let manifest_path = store.root().join("candidates/EV-test-001/manifest.json");
        let mut manifest: serde_json::Value =
            serde_json::from_slice(&fs::read(&manifest_path).unwrap()).unwrap();
        manifest["changes"][0]["candidate_sha256"] = serde_json::json!("tampered");
        fs::write(
            &manifest_path,
            serde_json::to_vec_pretty(&manifest).unwrap(),
        )
        .unwrap();

        assert!(
            store
                .promote_candidate("EV-test-001", &passing_report(), true)
                .is_err()
        );
    }

    #[test]
    fn promotion_rejects_manifest_retargeting_to_another_eligible_file() {
        let temp = tempfile::tempdir().unwrap();
        let agents = temp.path().join("agents");
        fs::create_dir_all(&agents).unwrap();
        fs::write(agents.join("pt-research-evidence.md"), "# baseline\n").unwrap();
        let second_target = agents.join("pt-red-team.md");
        fs::write(&second_target, "# second baseline\n").unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();
        let run = sample_run(temp.path());
        store.save_run(&run).unwrap();

        let candidate_content = b"# retargeted candidate\n";
        let candidate_path = store
            .root()
            .join("candidates/EV-test-001/files/agents/pt-red-team.md");
        write_new_file(&candidate_path, candidate_content).unwrap();
        let manifest_path = store.root().join("candidates/EV-test-001/manifest.json");
        let mut manifest: serde_json::Value =
            serde_json::from_slice(&fs::read(&manifest_path).unwrap()).unwrap();
        manifest["changes"][0]["path"] = serde_json::json!("agents/pt-red-team.md");
        manifest["changes"][0]["base_sha256"] =
            serde_json::json!(sha256_file(&second_target).unwrap());
        manifest["changes"][0]["candidate_sha256"] =
            serde_json::json!(sha256_bytes(candidate_content));
        fs::write(
            &manifest_path,
            serde_json::to_vec_pretty(&manifest).unwrap(),
        )
        .unwrap();

        assert!(
            store
                .promote_candidate("EV-test-001", &passing_report(), true)
                .is_err()
        );
        assert_eq!(fs::read(&second_target).unwrap(), b"# second baseline\n");
    }

    #[test]
    fn path_allowlist_blocks_governance_and_runtime_controls() {
        assert!(is_eligible_target("agents/pt-research-evidence.md"));
        assert!(is_eligible_target("skill/references/workflow.md"));
        assert!(!is_eligible_target("skill/SKILL.md"));
        assert!(!is_eligible_target("skill/scripts/promote.py"));
        assert!(!is_eligible_target("skill/references/evolution-engine.md"));
        assert!(!is_eligible_target("../Cargo.toml"));
        assert!(!is_eligible_target(".github/workflows/rust.yml"));
        assert!(!is_eligible_target("agents/.git/config"));
        assert!(!is_eligible_target("agents/other-file.txt"));
        assert!(!is_eligible_target("skill/references/.git/config.md"));
        assert!(!is_eligible_target("sdk_runtime/nested/config.json"));
    }

    #[cfg(unix)]
    #[test]
    fn target_loading_rejects_symlinked_parent_inside_workspace() {
        use std::os::unix::fs::symlink;

        let temp = tempfile::tempdir().unwrap();
        let git = temp.path().join(".git");
        fs::create_dir_all(&git).unwrap();
        fs::write(
            git.join("pt-research-evidence.md"),
            "private repository data",
        )
        .unwrap();
        symlink(&git, temp.path().join("agents")).unwrap();
        let store = EvolutionStore::open_workspace(temp.path()).unwrap();

        assert!(
            store
                .load_target_files(&["agents/pt-research-evidence.md".into()])
                .is_err()
        );
    }
}
