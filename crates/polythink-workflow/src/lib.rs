//! Full PolyThink task workflow.
//!
//! Uses one fixed Lead role for the complete plan lifecycle, ten canonical
//! specialists for independent assessments and sequential bilateral debate,
//! three fresh blind judges, and a process-only Meta-Evaluator. Provider calls
//! are stateless; each call receives the transcript needed to reconstruct the
//! same logical Lead and specialist context.

use polythink_core::{CoreError, Session, TaskSpec};
use polythink_orchestrator::{AgentOutcome, AgentTask};
use polythink_runtime::{AgentPrompt, Runtime, RuntimeError};
use serde::Deserialize;
use std::fmt::Write as _;
use thiserror::Error;

#[derive(Debug, Clone, Copy)]
struct AgentCard {
    id: &'static str,
    content: &'static str,
}

const LEAD_ID: &str = "lead";
const TASK_AGENTS: [AgentCard; 10] = [
    AgentCard {
        id: "pt-systems-architect",
        content: include_str!("../../../agents/pt-systems-architect.md"),
    },
    AgentCard {
        id: "pt-research-evidence",
        content: include_str!("../../../agents/pt-research-evidence.md"),
    },
    AgentCard {
        id: "pt-domain-specialist",
        content: include_str!("../../../agents/pt-domain-specialist.md"),
    },
    AgentCard {
        id: "pt-quantitative-analyst",
        content: include_str!("../../../agents/pt-quantitative-analyst.md"),
    },
    AgentCard {
        id: "pt-user-operator",
        content: include_str!("../../../agents/pt-user-operator.md"),
    },
    AgentCard {
        id: "pt-red-team",
        content: include_str!("../../../agents/pt-red-team.md"),
    },
    AgentCard {
        id: "pt-contrarian",
        content: include_str!("../../../agents/pt-contrarian.md"),
    },
    AgentCard {
        id: "pt-experiment-designer",
        content: include_str!("../../../agents/pt-experiment-designer.md"),
    },
    AgentCard {
        id: "pt-risk-auditor",
        content: include_str!("../../../agents/pt-risk-auditor.md"),
    },
    AgentCard {
        id: "pt-simplicity-optimizer",
        content: include_str!("../../../agents/pt-simplicity-optimizer.md"),
    },
];

const JUDGES: [AgentCard; 3] = [
    AgentCard {
        id: "pt-judge-logic",
        content: include_str!("../../../agents/pt-judge-logic.md"),
    },
    AgentCard {
        id: "pt-judge-evidence",
        content: include_str!("../../../agents/pt-judge-evidence.md"),
    },
    AgentCard {
        id: "pt-judge-risk",
        content: include_str!("../../../agents/pt-judge-risk.md"),
    },
];

const META_EVALUATOR: AgentCard = AgentCard {
    id: "pt-meta-evaluator",
    content: include_str!("../../../agents/pt-meta-evaluator.md"),
};

const DEFAULT_TEMPERATURE: f64 = 0.2;

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct LeadResolution {
    resolution: String,
    revised_plan: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct PeerSelection {
    pairs: Vec<PeerPair>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct PeerPair {
    agent_a: String,
    agent_b: String,
    rationale: String,
}

#[derive(Debug, Error)]
pub enum WorkflowError {
    #[error("invalid workflow configuration: {0}")]
    InvalidConfig(String),
    #[error(transparent)]
    Core(#[from] CoreError),
    #[error(transparent)]
    Runtime(#[from] RuntimeError),
    #[error("agent {agent_id} failed: {detail}")]
    AgentFailed { agent_id: String, detail: String },
    #[error("Lead resolution response was not valid JSON with resolution and revised_plan fields")]
    InvalidLeadResolution,
    #[error("session checkpoint failed: {0}")]
    Checkpoint(String),
}

#[derive(Debug)]
pub struct WorkflowFailure {
    pub error: WorkflowError,
    pub partial_session: Box<Session>,
}

pub async fn run_full_workflow<F>(
    runtime: &Runtime,
    task: TaskSpec,
    rounds: u8,
    mut checkpoint: F,
) -> Result<Session, WorkflowFailure>
where
    F: FnMut(&Session) -> Result<(), String>,
{
    let mut session = Session::new(task);
    let result = run_into(runtime, &mut session, rounds, &mut checkpoint).await;
    match result {
        Ok(()) => Ok(session),
        Err(error) => Err(WorkflowFailure {
            error,
            partial_session: Box::new(session),
        }),
    }
}

async fn run_into<F>(
    runtime: &Runtime,
    session: &mut Session,
    rounds: u8,
    checkpoint: &mut F,
) -> Result<(), WorkflowError>
where
    F: FnMut(&Session) -> Result<(), String>,
{
    if !(1..=2).contains(&rounds) {
        return Err(WorkflowError::InvalidConfig("rounds must be 1 or 2".into()));
    }

    let task_context = task_context(&session.task);
    let lead_system = lead_system();

    // Phase 1: the one Lead creates Plan V0 before seeing specialist output.
    let plan_v0 = call_one(
        runtime,
        LEAD_ID,
        &lead_system,
        &format!(
            "{task_context}

Create Plan V0 independently. Include the objective, measurable success criteria, hard constraints, ordered actions, assumptions, dependencies, risks, alternatives, validation, rollback/stop conditions, and unresolved questions. Return the complete plan as Markdown. Do not provide private chain-of-thought."
        ),
        6_000,
    )
    .await?;
    session.set_initial_plan(plan_v0)?;
    checkpoint(session).map_err(WorkflowError::Checkpoint)?;

    // Phase 2: all ten specialists think independently without seeing Plan V0.
    let independent_tasks = TASK_AGENTS
        .iter()
        .map(|agent| AgentTask {
            agent_id: agent.id.to_owned(),
            input: AgentPrompt {
                system: specialist_system(agent),
                prompt: format!(
                    "{task_context}

This is an independent first-pass assessment. You have not seen the Lead's plan or any other agent's answer. Propose your own approach, strongest alternative, high-value improvements, hidden assumptions, likely failure modes, evidence needs, and confidence rationale. Do not assume or invent the Lead's plan. Return concise, actionable Markdown."
                ),
                max_tokens: 3_500,
                temperature: DEFAULT_TEMPERATURE,
            },
        })
        .collect();
    let independent_results = runtime.run_batch(independent_tasks).await?;
    let mut independent_digest = String::new();
    for outcome in independent_results {
        match outcome {
            AgentOutcome::Completed {
                agent_id, output, ..
            } => {
                session.add_independent_assessment(&agent_id, output.text.clone())?;
                writeln!(
                    &mut independent_digest,
                    "## {agent_id}
{}",
                    output.text
                )
                .expect("writing to String cannot fail");
                checkpoint(session).map_err(WorkflowError::Checkpoint)?;
            }
            AgentOutcome::Failed {
                agent_id, error, ..
            } => {
                return Err(WorkflowError::AgentFailed {
                    agent_id,
                    detail: error,
                });
            }
            AgentOutcome::TimedOut {
                agent_id,
                timeout_ms,
                ..
            } => {
                return Err(WorkflowError::AgentFailed {
                    agent_id,
                    detail: format!("timed out after {timeout_ms} ms"),
                });
            }
        }
    }

    // Phase 3: at most two bounded peer challenges, selected only when useful.
    let selection_text = call_one(
        runtime, LEAD_ID, &lead_system,
        &format!("{task_context}\n\nIndependent assessments:\n{independent_digest}\n\nSelect zero, one, or two disjoint specialist pairs for a peer challenge. Pair only material disagreements or complementary expertise likely to improve the plan. Specialists must not see Plan V0 in this phase. Return JSON only: {{\"pairs\":[{{\"agent_a\":\"registered-id\",\"agent_b\":\"registered-id\",\"rationale\":\"why this pairing matters\"}}]}}. Do not invent agent IDs; if no useful pair, return an empty array.")
        ,1_500
    ).await?;
    let selection: PeerSelection =
        serde_json::from_str(&selection_text).map_err(|_| WorkflowError::InvalidLeadResolution)?;
    if selection.pairs.len() > 2 {
        return Err(WorkflowError::InvalidConfig(
            "peer challenges are limited to two pairs".into(),
        ));
    }
    let mut paired = std::collections::HashSet::new();
    let mut peer_digest = String::new();
    for pair in selection.pairs {
        if pair.agent_a == pair.agent_b
            || !paired.insert(pair.agent_a.clone())
            || !paired.insert(pair.agent_b.clone())
        {
            return Err(WorkflowError::InvalidConfig(
                "peer pairs must use distinct agents".into(),
            ));
        }
        let card_a = TASK_AGENTS
            .iter()
            .find(|a| a.id == pair.agent_a)
            .ok_or_else(|| WorkflowError::InvalidConfig("unknown peer agent".into()))?;
        let card_b = TASK_AGENTS
            .iter()
            .find(|a| a.id == pair.agent_b)
            .ok_or_else(|| WorkflowError::InvalidConfig("unknown peer agent".into()))?;
        let assessment_a = session
            .independent_assessments
            .iter()
            .find(|a| a.agent_id == pair.agent_a)
            .ok_or_else(|| {
                WorkflowError::InvalidConfig("peer has no independent assessment".into())
            })?
            .content
            .clone();
        let assessment_b = session
            .independent_assessments
            .iter()
            .find(|a| a.agent_id == pair.agent_b)
            .ok_or_else(|| {
                WorkflowError::InvalidConfig("peer has no independent assessment".into())
            })?
            .content
            .clone();
        let challenge = call_one(runtime, card_a.id, &specialist_system(card_a), &format!("{task_context}\n\nYour independent assessment:\n{assessment_a}\n\nPeer assessment:\n{assessment_b}\n\nChallenge one specific disagreement or overlooked risk. Give reasoning/evidence and what would change your view. Do not see or infer the Lead's plan."), 2_000).await?;
        let response = call_one(runtime, card_b.id, &specialist_system(card_b), &format!("{task_context}\n\nYour independent assessment:\n{assessment_b}\n\nPeer challenge:\n{challenge}\n\nRespond once: address the reasoning, revise or defend your view, and state uncertainty. No forced consensus."), 2_000).await?;
        let final_response = call_one(runtime, card_a.id, &specialist_system(card_a), &format!("Your independent assessment:\n{assessment_a}\n\nPeer response:\n{response}\n\nState what you revise, maintain, or leave unresolved, and why."), 1_500).await?;
        session.add_peer_challenge(
            &pair.agent_a,
            &pair.agent_b,
            &pair.rationale,
            &challenge,
            &response,
            &final_response,
        )?;
        writeln!(
            &mut peer_digest,
            "## {} ↔ {}\nRationale: {}\nChallenge: {}\nResponse: {}\nFollow-up: {}",
            pair.agent_a, pair.agent_b, pair.rationale, challenge, response, final_response
        )
        .expect("String write cannot fail");
        checkpoint(session).map_err(WorkflowError::Checkpoint)?;
    }
    if peer_digest.is_empty() {
        peer_digest.push_str(
            "No peer pair selected; no material complementary/disagreeing pair was identified.",
        );
    }

    // Phase 4: Lead compares genuinely different approaches and revises the plan.
    let current_plan = session
        .current_plan
        .as_ref()
        .expect("Plan V0 was set")
        .content
        .clone();
    let plan_after_alternatives = call_one(
        runtime,
        LEAD_ID,
        &lead_system,
        &format!(
            "{task_context}

YOUR PLAN V0:
{current_plan}

TEN INDEPENDENT SPECIALIST APPROACHES:
{independent_digest}

BOUNDED PEER CHALLENGE NOTES:
{peer_digest}

Compare 2–4 genuinely distinct approaches against the same success criteria and hard constraints. Preserve the strongest ideas and create one improved working plan. Return only the complete revised plan as Markdown; do not expose private chain-of-thought."
        ),
        6_000,
    )
    .await?;
    session.revise_plan(plan_after_alternatives)?;
    checkpoint(session).map_err(WorkflowError::Checkpoint)?;

    // Phases 4–5: two sequential rounds. Each specialist debates only the same Lead.
    for round in 1..=rounds {
        for agent in TASK_AGENTS.iter() {
            let current_plan = session
                .current_plan
                .as_ref()
                .expect("plan exists")
                .content
                .clone();
            let prior_own_exchanges = session
                .exchanges
                .iter()
                .filter(|exchange| exchange.agent_id == agent.id)
                .map(|exchange| {
                    format!(
                        "Round {} challenge:
{}
Lead response:
{}
Your rebuttal:
{}
Lead resolution:
{}",
                        exchange.round,
                        exchange.challenge,
                        exchange.lead_response.as_deref().unwrap_or(""),
                        exchange.agent_rebuttal.as_deref().unwrap_or(""),
                        exchange.lead_resolution.as_deref().unwrap_or("")
                    )
                })
                .collect::<Vec<_>>()
                .join(
                    "

",
                );
            let continuity = if prior_own_exchanges.is_empty() {
                "There is no earlier exchange from you in this session.".to_owned()
            } else {
                format!(
                    "Your previous exchange(s):
{prior_own_exchanges}"
                )
            };

            // Agent challenges the latest Lead-owned plan.
            let challenge = call_one(
                runtime,
                agent.id,
                &specialist_system(agent),
                &format!(
                    "{task_context}

LATEST LEAD PLAN:
{current_plan}

{continuity}

This is debate round {round}. Challenge the current plan directly to the one fixed Lead. Identify concrete weaknesses, missing evidence, hidden assumptions, failure modes, and a better alternative. In round 2, prioritize new issues, unresolved objections, and regressions rather than repeating round 1. Return a concise, specific challenge."
                ),
                3_500,
            )
            .await?;
            let exchange_id = session.begin_exchange(round, agent.id, challenge.clone())?;
            checkpoint(session).map_err(WorkflowError::Checkpoint)?;

            // The same Lead responds to this specific agent.
            let lead_response = call_one(
                runtime,
                LEAD_ID,
                &lead_system,
                &format!(
                    "{task_context}

CURRENT PLAN:
{current_plan}

SPECIALIST {} CHALLENGE:
{challenge}

Respond to this specialist only. First state the strongest fair version of the objection, then answer each material point. Accept valid improvements; explain evidence or constraints for rejecting others. Do not make a final resolution yet; the same agent must rebut your response.",
                    agent.id
                ),
                3_500,
            )
            .await?;
            session.record_lead_response(&exchange_id, lead_response.clone())?;
            checkpoint(session).map_err(WorkflowError::Checkpoint)?;

            // The exact same agent identity receives the Lead's response and rebuts it.
            let rebuttal = call_one(
                runtime,
                agent.id,
                &specialist_system(agent),
                &format!(
                    "{task_context}

CURRENT LEAD PLAN:
{current_plan}

YOUR CHALLENGE:
{challenge}

LEAD RESPONSE:
{lead_response}

You are the same specialist who opened this exchange. Evaluate the Lead's response. Accept valid answers, but rebut unresolved or newly created weaknesses. Add evidence or a better alternative; do not repeat points already resolved."
                ),
                3_500,
            )
            .await?;
            session.record_agent_rebuttal(&exchange_id, agent.id, rebuttal.clone())?;
            checkpoint(session).map_err(WorkflowError::Checkpoint)?;

            // The Lead resolves the exchange and issues the next plan version.
            let raw_resolution = call_one(
                runtime,
                LEAD_ID,
                &lead_system,
                &format!(
                r#"{task_context}

PLAN BEFORE THIS EXCHANGE:
{current_plan}

SPECIALIST {} CHALLENGE:
{challenge}

YOUR RESPONSE:
{lead_response}

SAME SPECIALIST REBUTTAL:
{rebuttal}

Resolve the exchange. Decide what to accept, reject, or leave disputed. Produce a complete revised plan incorporating valid improvements. Return ONLY one valid JSON object with exactly these string fields: {{"resolution":"brief reasoned disposition","revised_plan":"complete revised plan in Markdown"}}. No Markdown code fence and no text outside JSON."#,
                agent.id
            ),
                6_000,
            )
            .await?;
            let resolution = parse_lead_resolution(&raw_resolution)?;
            session.resolve_exchange(
                &exchange_id,
                resolution.resolution,
                Some(resolution.revised_plan),
            )?;
            checkpoint(session).map_err(WorkflowError::Checkpoint)?;
        }
    }

    // Phase 6: three fresh blind judges. They receive no debate transcript or peer reports.
    let candidate_plan = session
        .current_plan
        .as_ref()
        .expect("plan exists")
        .content
        .clone();
    let audit_tasks = JUDGES
        .iter()
        .map(|judge| AgentTask {
            agent_id: judge.id.to_owned(),
            input: AgentPrompt {
                system: judge_system(judge),
                prompt: format!(
                    "{task_context}

CANDIDATE PLAN TO AUDIT:
{candidate_plan}

You are a fresh blind judge. You have not participated in the debate. Do not request or infer prior agent opinions. Audit only this task, its constraints, and this candidate plan. Identify blockers, material weaknesses, missing evidence, and specific corrective tests. Return concise structured findings."
                ),
                max_tokens: 3_500,
                temperature: DEFAULT_TEMPERATURE,
            },
        })
        .collect();
    let audit_results = runtime.run_batch(audit_tasks).await?;
    let mut audit_digest = String::new();
    for outcome in audit_results {
        match outcome {
            AgentOutcome::Completed {
                agent_id, output, ..
            } => {
                session.add_blind_audit(&agent_id, output.text.clone())?;
                writeln!(
                    &mut audit_digest,
                    "## {agent_id}
{}",
                    output.text
                )
                .expect("writing to String cannot fail");
                checkpoint(session).map_err(WorkflowError::Checkpoint)?;
            }
            AgentOutcome::Failed {
                agent_id, error, ..
            } => {
                return Err(WorkflowError::AgentFailed {
                    agent_id,
                    detail: error,
                });
            }
            AgentOutcome::TimedOut {
                agent_id,
                timeout_ms,
                ..
            } => {
                return Err(WorkflowError::AgentFailed {
                    agent_id,
                    detail: format!("timed out after {timeout_ms} ms"),
                });
            }
        }
    }

    // Phase 7: same Lead considers blind findings and finalizes.
    let debate_record = serde_json::to_string_pretty(&session)
        .map_err(|error| WorkflowError::InvalidConfig(error.to_string()))?;
    let final_plan = call_one(
        runtime,
        LEAD_ID,
        &lead_system,
        &format!(
            "{task_context}

CURRENT CANDIDATE PLAN:
{candidate_plan}

THREE BLIND JUDGE REPORTS:
{audit_digest}

FULL SESSION RECORD FOR TRACEABILITY:
{debate_record}

Resolve each material judge finding, preserve justified dissent, and produce the final complete actionable plan. Do not claim to have performed tests that are not recorded. Return only the final plan as Markdown."
        ),
        6_000,
    )
    .await?;
    session.revise_plan(final_plan)?;
    checkpoint(session).map_err(WorkflowError::Checkpoint)?;

    // Phase 8: process-only Meta-Evaluator can inspect the debate, but cannot change the plan.
    let process_record = serde_json::to_string_pretty(&session)
        .map_err(|error| WorkflowError::InvalidConfig(error.to_string()))?;
    let meta = call_one(
        runtime,
        META_EVALUATOR.id,
        &judge_system(&META_EVALUATOR),
        &format!(
            "{task_context}

POLYTHINK SESSION RECORD:
{process_record}

Evaluate process quality only: coverage, debate quality, repeated arguments, evidence handling, round-two value, blind-review isolation, and cost/efficiency. Do not modify the task plan or decide the user's task. Return strengths, gaps, measurable process improvements, and an adoption recommendation."
        ),
        3_500,
    )
    .await?;
    session.set_meta_evaluation(meta)?;
    checkpoint(session).map_err(WorkflowError::Checkpoint)?;

    session.finish()?;
    checkpoint(session).map_err(WorkflowError::Checkpoint)?;
    Ok(())
}

async fn call_one(
    runtime: &Runtime,
    agent_id: &str,
    system: &str,
    prompt: &str,
    max_tokens: u32,
) -> Result<String, WorkflowError> {
    let tasks = vec![AgentTask {
        agent_id: agent_id.to_owned(),
        input: AgentPrompt {
            system: system.to_owned(),
            prompt: prompt.to_owned(),
            max_tokens,
            temperature: DEFAULT_TEMPERATURE,
        },
    }];
    let outcomes = runtime.run_batch(tasks).await?;
    let outcome = outcomes
        .into_iter()
        .next()
        .ok_or_else(|| WorkflowError::AgentFailed {
            agent_id: agent_id.to_owned(),
            detail: "runtime returned no result".into(),
        })?;
    match outcome {
        AgentOutcome::Completed { output, .. } => {
            if output.text.trim().is_empty() {
                Err(WorkflowError::AgentFailed {
                    agent_id: agent_id.to_owned(),
                    detail: "provider returned an empty response".into(),
                })
            } else {
                Ok(output.text)
            }
        }
        AgentOutcome::Failed { error, .. } => Err(WorkflowError::AgentFailed {
            agent_id: agent_id.to_owned(),
            detail: error,
        }),
        AgentOutcome::TimedOut { timeout_ms, .. } => Err(WorkflowError::AgentFailed {
            agent_id: agent_id.to_owned(),
            detail: format!("timed out after {timeout_ms} ms"),
        }),
    }
}

fn task_context(task: &TaskSpec) -> String {
    let criteria = if task.success_criteria.is_empty() {
        "Not separately specified; derive measurable criteria from the objective.".to_owned()
    } else {
        task.success_criteria.join(
            "
- ",
        )
    };
    let constraints = if task.constraints.is_empty() {
        "No additional hard constraints supplied.".to_owned()
    } else {
        task.constraints.join(
            "
- ",
        )
    };
    format!(
        "OBJECTIVE:
{}

SUCCESS CRITERIA:
- {}

CONSTRAINTS:
- {}",
        task.objective, criteria, constraints
    )
}

fn lead_system() -> String {
    "You are PolyThink's one fixed Lead Thinker. Own one evolving plan and make all final decisions. Address each specialist individually; do not let agents debate one another by default. Steelman objections before answering, preserve justified disagreement, and distinguish verified facts, supported claims, assumptions, hypotheses, and untested proposals. Do not claim tools, sources, tests, or agents ran unless results are provided. Return actionable plans and concise rationale, not private chain-of-thought.".into()
}

fn specialist_system(agent: &AgentCard) -> String {
    format!(
        "You are the persistent PolyThink specialist {}. Follow this canonical role card:

{}",
        agent.id, agent.content
    )
}

fn judge_system(judge: &AgentCard) -> String {
    format!(
        "You are PolyThink's independent reviewer {}. Follow this canonical role card:

{}",
        judge.id, judge.content
    )
}

fn parse_lead_resolution(input: &str) -> Result<LeadResolution, WorkflowError> {
    let input = input.trim();
    let start = input
        .find('{')
        .ok_or(WorkflowError::InvalidLeadResolution)?;
    let end = input
        .rfind('}')
        .ok_or(WorkflowError::InvalidLeadResolution)?;
    if end < start {
        return Err(WorkflowError::InvalidLeadResolution);
    }
    let value: LeadResolution = serde_json::from_str(&input[start..=end])
        .map_err(|_| WorkflowError::InvalidLeadResolution)?;
    if value.resolution.trim().is_empty() || value.revised_plan.trim().is_empty() {
        return Err(WorkflowError::InvalidLeadResolution);
    }
    Ok(value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resolution_parser_accepts_json_and_rejects_invalid_responses() {
        let parsed = parse_lead_resolution(
            r##"{"resolution":"accept one, reject one","revised_plan":"# Final plan"}"##,
        )
        .unwrap();
        assert_eq!(parsed.resolution, "accept one, reject one");
        assert_eq!(parsed.revised_plan, "# Final plan");
        assert!(parse_lead_resolution("I think this is the best plan").is_err());
        assert!(parse_lead_resolution(r#"{"resolution":"","revised_plan":"x"}"#).is_err());
    }

    #[test]
    fn canonical_roster_has_ten_specialists_and_three_judges() {
        assert_eq!(TASK_AGENTS.len(), 10);
        assert_eq!(JUDGES.len(), 3);
        assert_eq!(META_EVALUATOR.id, "pt-meta-evaluator");
    }

    #[test]
    fn all_role_cards_are_embedded() {
        assert!(
            TASK_AGENTS
                .iter()
                .all(|agent| agent.content.contains("# Identity"))
        );
        assert!(
            JUDGES
                .iter()
                .all(|agent| agent.content.contains("# Identity"))
        );
        assert!(META_EVALUATOR.content.contains("# Identity"));
    }
    #[test]
    fn rust_workflow_roster_matches_shared_python_contract_fixture() {
        let fixture: serde_json::Value =
            serde_json::from_str(include_str!("../../../contracts/v1/agent-roster.json")).unwrap();
        let task_agents: Vec<&str> = TASK_AGENTS.iter().map(|agent| agent.id).collect();
        let judges: Vec<&str> = JUDGES.iter().map(|agent| agent.id).collect();
        assert_eq!(serde_json::to_value(task_agents).unwrap(), fixture["task_agents"]);
        assert_eq!(serde_json::to_value(judges).unwrap(), fixture["judges"]);
        assert_eq!(META_EVALUATOR.id, fixture["meta_evaluator"].as_str().unwrap());
    }

}
