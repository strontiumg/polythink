//! Platform-independent PolyThink domain model and debate state machine.
//! It defines workflow state; provider calls and host-specific agent launches live elsewhere.

use serde::{Deserialize, Serialize};
use std::time::{SystemTime, UNIX_EPOCH};
use thiserror::Error;
use uuid::Uuid;

pub const ENGINE_VERSION: &str = env!("CARGO_PKG_VERSION");

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct TaskSpec {
    pub objective: String,
    #[serde(default)]
    pub success_criteria: Vec<String>,
    #[serde(default)]
    pub constraints: Vec<String>,
}

impl TaskSpec {
    pub fn new(
        objective: impl Into<String>,
        success_criteria: Vec<String>,
        constraints: Vec<String>,
    ) -> Result<Self, CoreError> {
        let objective = objective.into().trim().to_owned();
        if objective.is_empty() {
            return Err(CoreError::InvalidInput(
                "objective must not be empty".into(),
            ));
        }
        Ok(Self {
            objective,
            success_criteria,
            constraints,
        })
    }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum SessionStatus {
    Planning,
    Debating,
    Completed,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ExchangeStage {
    AwaitingLeadResponse,
    AwaitingAgentRebuttal,
    AwaitingLeadResolution,
    Resolved,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct PlanVersion {
    pub version: u32,
    pub content: String,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct IndependentAssessment {
    pub agent_id: String,
    pub content: String,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct PeerChallenge {
    pub agent_a: String,
    pub agent_b: String,
    pub rationale: String,
    pub challenge: String,
    pub response: String,
    pub final_response: String,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct BlindAudit {
    pub judge_id: String,
    pub content: String,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct DebateExchange {
    pub id: String,
    pub round: u8,
    pub agent_id: String,
    pub plan_version: u32,
    pub challenge: String,
    pub lead_response: Option<String>,
    pub agent_rebuttal: Option<String>,
    pub lead_resolution: Option<String>,
    pub resolved_plan_version: Option<u32>,
    pub stage: ExchangeStage,
    pub created_at_unix_ms: u128,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Session {
    pub id: String,
    pub task: TaskSpec,
    pub status: SessionStatus,
    pub created_at_unix_ms: u128,
    pub updated_at_unix_ms: u128,
    pub current_plan: Option<PlanVersion>,
    pub plan_history: Vec<PlanVersion>,
    #[serde(default)]
    pub independent_assessments: Vec<IndependentAssessment>,
    #[serde(default)]
    pub peer_challenges: Vec<PeerChallenge>,
    #[serde(default)]
    pub exchanges: Vec<DebateExchange>,
    #[serde(default)]
    pub blind_audits: Vec<BlindAudit>,
    #[serde(default)]
    pub meta_evaluation: Option<String>,
}

#[derive(Debug, Error)]
pub enum CoreError {
    #[error("invalid input: {0}")]
    InvalidInput(String),
    #[error("invalid state transition: {0}")]
    InvalidTransition(&'static str),
    #[error("exchange not found: {0}")]
    ExchangeNotFound(String),
    #[error("agent identity mismatch: expected {expected}, received {received}")]
    AgentIdentityMismatch { expected: String, received: String },
}

impl Session {
    pub fn new(task: TaskSpec) -> Self {
        let now = now_ms();
        Self {
            id: Uuid::new_v4().to_string(),
            task,
            status: SessionStatus::Planning,
            created_at_unix_ms: now,
            updated_at_unix_ms: now,
            current_plan: None,
            plan_history: Vec::new(),
            independent_assessments: Vec::new(),
            peer_challenges: Vec::new(),
            exchanges: Vec::new(),
            blind_audits: Vec::new(),
            meta_evaluation: None,
        }
    }

    pub fn set_initial_plan(&mut self, content: impl Into<String>) -> Result<u32, CoreError> {
        if self.current_plan.is_some() || !self.exchanges.is_empty() {
            return Err(CoreError::InvalidTransition(
                "the initial plan can only be set once",
            ));
        }
        let plan = PlanVersion {
            version: 0,
            content: non_empty(content.into(), "plan content")?,
            created_at_unix_ms: now_ms(),
        };
        self.current_plan = Some(plan.clone());
        self.plan_history.push(plan);
        self.touch();
        Ok(0)
    }

    /// Record a material Lead plan revision outside an active agent exchange.
    /// This is used after alternative-plan synthesis and final blind-judge review.
    pub fn revise_plan(&mut self, content: impl Into<String>) -> Result<u32, CoreError> {
        if self.status == SessionStatus::Completed {
            return Err(CoreError::InvalidTransition(
                "completed sessions cannot revise the plan",
            ));
        }
        if self
            .exchanges
            .last()
            .is_some_and(|exchange| exchange.stage != ExchangeStage::Resolved)
        {
            return Err(CoreError::InvalidTransition(
                "resolve the active exchange before revising the plan",
            ));
        }
        let current = self
            .current_plan
            .as_ref()
            .ok_or(CoreError::InvalidTransition(
                "set the initial plan before revising it",
            ))?;
        let content = non_empty(content.into(), "revised plan")?;
        if content == current.content {
            return Ok(current.version);
        }
        let version = current.version + 1;
        let plan = PlanVersion {
            version,
            content,
            created_at_unix_ms: now_ms(),
        };
        self.current_plan = Some(plan.clone());
        self.plan_history.push(plan);
        self.touch();
        Ok(version)
    }

    pub fn add_independent_assessment(
        &mut self,
        agent_id: impl Into<String>,
        content: impl Into<String>,
    ) -> Result<(), CoreError> {
        if !self.exchanges.is_empty() || self.status != SessionStatus::Planning {
            return Err(CoreError::InvalidTransition(
                "independent assessments must precede debate",
            ));
        }
        let agent_id = non_empty(agent_id.into(), "agent id")?;
        let content = non_empty(content.into(), "assessment content")?;
        if self
            .independent_assessments
            .iter()
            .any(|a| a.agent_id == agent_id)
        {
            return Err(CoreError::InvalidInput(format!(
                "agent {agent_id} already submitted an assessment"
            )));
        }
        self.independent_assessments.push(IndependentAssessment {
            agent_id,
            content,
            created_at_unix_ms: now_ms(),
        });
        self.touch();
        Ok(())
    }

    pub fn add_peer_challenge(
        &mut self,
        agent_a: impl Into<String>,
        agent_b: impl Into<String>,
        rationale: impl Into<String>,
        challenge: impl Into<String>,
        response: impl Into<String>,
        final_response: impl Into<String>,
    ) -> Result<(), CoreError> {
        if self.status != SessionStatus::Planning || !self.exchanges.is_empty() {
            return Err(CoreError::InvalidTransition(
                "peer challenges must precede Lead debate",
            ));
        }
        let peer = PeerChallenge {
            agent_a: agent_a.into(),
            agent_b: agent_b.into(),
            rationale: rationale.into(),
            challenge: challenge.into(),
            response: response.into(),
            final_response: final_response.into(),
            created_at_unix_ms: now_ms(),
        };
        if peer.agent_a == peer.agent_b
            || peer.agent_a.trim().is_empty()
            || peer.agent_b.trim().is_empty()
        {
            return Err(CoreError::InvalidInput(
                "peer challenge requires two distinct agents".into(),
            ));
        }
        if self
            .independent_assessments
            .iter()
            .all(|a| a.agent_id != peer.agent_a)
            || self
                .independent_assessments
                .iter()
                .all(|a| a.agent_id != peer.agent_b)
        {
            return Err(CoreError::InvalidInput(
                "both peer agents must have independent assessments".into(),
            ));
        }
        if self.peer_challenges.len() >= 2
            || self.peer_challenges.iter().any(|p| {
                p.agent_a == peer.agent_a
                    || p.agent_b == peer.agent_a
                    || p.agent_a == peer.agent_b
                    || p.agent_b == peer.agent_b
            })
        {
            return Err(CoreError::InvalidInput(
                "peer challenge limit exceeded or agent already paired".into(),
            ));
        }
        if [
            &peer.rationale,
            &peer.challenge,
            &peer.response,
            &peer.final_response,
        ]
        .iter()
        .any(|s| s.trim().is_empty())
        {
            return Err(CoreError::InvalidInput(
                "peer challenge record fields must not be empty".into(),
            ));
        }
        self.peer_challenges.push(peer);
        self.touch();
        Ok(())
    }

    pub fn begin_exchange(
        &mut self,
        round: u8,
        agent_id: impl Into<String>,
        challenge: impl Into<String>,
    ) -> Result<String, CoreError> {
        if self.status == SessionStatus::Completed {
            return Err(CoreError::InvalidTransition(
                "completed sessions cannot accept new exchanges",
            ));
        }
        let plan = self
            .current_plan
            .as_ref()
            .ok_or(CoreError::InvalidTransition(
                "set the Lead's initial plan before starting a debate",
            ))?;
        if !(1..=3).contains(&round) {
            return Err(CoreError::InvalidInput(
                "debate round must be between 1 and 3".into(),
            ));
        }
        if self
            .exchanges
            .last()
            .is_some_and(|e| e.stage != ExchangeStage::Resolved)
        {
            return Err(CoreError::InvalidTransition(
                "resolve the previous exchange before starting another",
            ));
        }
        let agent_id = non_empty(agent_id.into(), "agent id")?;
        let challenge = non_empty(challenge.into(), "challenge")?;
        let id = Uuid::new_v4().to_string();
        self.exchanges.push(DebateExchange {
            id: id.clone(),
            round,
            agent_id,
            plan_version: plan.version,
            challenge,
            lead_response: None,
            agent_rebuttal: None,
            lead_resolution: None,
            resolved_plan_version: None,
            stage: ExchangeStage::AwaitingLeadResponse,
            created_at_unix_ms: now_ms(),
        });
        self.status = SessionStatus::Debating;
        self.touch();
        Ok(id)
    }

    pub fn record_lead_response(
        &mut self,
        exchange_id: &str,
        response: impl Into<String>,
    ) -> Result<(), CoreError> {
        let response = non_empty(response.into(), "Lead response")?;
        let exchange = self.exchange_mut(exchange_id)?;
        if exchange.stage != ExchangeStage::AwaitingLeadResponse {
            return Err(CoreError::InvalidTransition(
                "the Lead can respond only after an agent challenge",
            ));
        }
        exchange.lead_response = Some(response);
        exchange.stage = ExchangeStage::AwaitingAgentRebuttal;
        self.touch();
        Ok(())
    }

    pub fn record_agent_rebuttal(
        &mut self,
        exchange_id: &str,
        agent_id: &str,
        rebuttal: impl Into<String>,
    ) -> Result<(), CoreError> {
        let rebuttal = non_empty(rebuttal.into(), "agent rebuttal")?;
        let exchange = self.exchange_mut(exchange_id)?;
        if exchange.agent_id != agent_id {
            return Err(CoreError::AgentIdentityMismatch {
                expected: exchange.agent_id.clone(),
                received: agent_id.to_owned(),
            });
        }
        if exchange.stage != ExchangeStage::AwaitingAgentRebuttal {
            return Err(CoreError::InvalidTransition(
                "the same agent can rebut only after the Lead responds",
            ));
        }
        exchange.agent_rebuttal = Some(rebuttal);
        exchange.stage = ExchangeStage::AwaitingLeadResolution;
        self.touch();
        Ok(())
    }

    pub fn resolve_exchange(
        &mut self,
        exchange_id: &str,
        resolution: impl Into<String>,
        revised_plan: Option<String>,
    ) -> Result<u32, CoreError> {
        let resolution = non_empty(resolution.into(), "Lead resolution")?;
        let stage = self
            .exchanges
            .iter()
            .find(|e| e.id == exchange_id)
            .ok_or_else(|| CoreError::ExchangeNotFound(exchange_id.to_owned()))?
            .stage;
        if stage != ExchangeStage::AwaitingLeadResolution {
            return Err(CoreError::InvalidTransition(
                "the Lead can resolve only after the same agent rebuts",
            ));
        }

        let current = self
            .current_plan
            .as_ref()
            .ok_or(CoreError::InvalidTransition("session has no current plan"))?;
        let next_version = if let Some(content) = revised_plan {
            let content = non_empty(content, "revised plan")?;
            if content != current.content {
                let version = current.version + 1;
                let plan = PlanVersion {
                    version,
                    content,
                    created_at_unix_ms: now_ms(),
                };
                self.current_plan = Some(plan.clone());
                self.plan_history.push(plan);
                version
            } else {
                current.version
            }
        } else {
            current.version
        };

        let exchange = self.exchange_mut(exchange_id)?;
        exchange.lead_resolution = Some(resolution);
        exchange.resolved_plan_version = Some(next_version);
        exchange.stage = ExchangeStage::Resolved;
        self.touch();
        Ok(next_version)
    }

    /// Store a blind judge report. The caller must provide the judge's isolated
    /// review content; this method only validates ordering and uniqueness.
    pub fn add_blind_audit(
        &mut self,
        judge_id: impl Into<String>,
        content: impl Into<String>,
    ) -> Result<(), CoreError> {
        if self.status == SessionStatus::Completed {
            return Err(CoreError::InvalidTransition(
                "completed sessions cannot accept blind audits",
            ));
        }
        if self.current_plan.is_none() {
            return Err(CoreError::InvalidTransition(
                "a plan is required before blind review",
            ));
        }
        if self
            .exchanges
            .iter()
            .any(|exchange| exchange.stage != ExchangeStage::Resolved)
        {
            return Err(CoreError::InvalidTransition(
                "all debate exchanges must be resolved before blind review",
            ));
        }
        if self.meta_evaluation.is_some() {
            return Err(CoreError::InvalidTransition(
                "blind reviews cannot be added after meta-evaluation",
            ));
        }
        if self.blind_audits.len() >= 3 {
            return Err(CoreError::InvalidTransition(
                "exactly three blind judge reports are supported",
            ));
        }
        let judge_id = non_empty(judge_id.into(), "judge id")?;
        let content = non_empty(content.into(), "blind audit content")?;
        if self
            .blind_audits
            .iter()
            .any(|audit| audit.judge_id == judge_id)
        {
            return Err(CoreError::InvalidInput(format!(
                "judge {judge_id} already submitted an audit"
            )));
        }
        self.blind_audits.push(BlindAudit {
            judge_id,
            content,
            created_at_unix_ms: now_ms(),
        });
        self.touch();
        Ok(())
    }

    /// Record process-only evaluation after all three blind audits are present.
    pub fn set_meta_evaluation(&mut self, content: impl Into<String>) -> Result<(), CoreError> {
        if self.status == SessionStatus::Completed {
            return Err(CoreError::InvalidTransition(
                "completed sessions cannot accept meta-evaluation",
            ));
        }
        if self.blind_audits.len() != 3 {
            return Err(CoreError::InvalidTransition(
                "three blind judge reports are required before meta-evaluation",
            ));
        }
        if self.meta_evaluation.is_some() {
            return Err(CoreError::InvalidTransition(
                "meta-evaluation has already been recorded",
            ));
        }
        let content = non_empty(content.into(), "meta-evaluation")?;
        self.meta_evaluation = Some(content);
        self.touch();
        Ok(())
    }

    pub fn finish(&mut self) -> Result<(), CoreError> {
        if self.current_plan.is_none() {
            return Err(CoreError::InvalidTransition(
                "a session needs a plan before completion",
            ));
        }
        if self
            .exchanges
            .iter()
            .any(|e| e.stage != ExchangeStage::Resolved)
        {
            return Err(CoreError::InvalidTransition(
                "all Lead-agent exchanges must be resolved before completion",
            ));
        }
        if self.blind_audits.len() != 3 {
            return Err(CoreError::InvalidTransition(
                "exactly three blind judge reports are required before completion",
            ));
        }
        if self.meta_evaluation.is_none() {
            return Err(CoreError::InvalidTransition(
                "meta-evaluation is required before completion",
            ));
        }
        self.status = SessionStatus::Completed;
        self.touch();
        Ok(())
    }

    fn exchange_mut(&mut self, exchange_id: &str) -> Result<&mut DebateExchange, CoreError> {
        self.exchanges
            .iter_mut()
            .find(|e| e.id == exchange_id)
            .ok_or_else(|| CoreError::ExchangeNotFound(exchange_id.to_owned()))
    }

    fn touch(&mut self) {
        self.updated_at_unix_ms = now_ms();
    }
}

fn non_empty(value: String, field: &str) -> Result<String, CoreError> {
    let value = value.trim().to_owned();
    if value.is_empty() {
        Err(CoreError::InvalidInput(format!(
            "{field} must not be empty"
        )))
    } else {
        Ok(value)
    }
}

fn now_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> Session {
        let task = TaskSpec::new("Design a reliable system", vec![], vec![]).unwrap();
        let mut session = Session::new(task);
        session.set_initial_plan("Plan v0").unwrap();
        session
    }

    #[test]
    fn enforces_full_lead_agent_exchange() {
        let mut session = sample();
        let id = session
            .begin_exchange(1, "pt-red-team", "Retry loop is unbounded")
            .unwrap();
        assert!(
            session
                .record_agent_rebuttal(&id, "pt-red-team", "Add a circuit breaker")
                .is_err()
        );
        session
            .record_lead_response(&id, "Bound retries with backoff")
            .unwrap();
        session
            .record_agent_rebuttal(&id, "pt-red-team", "Also cap total elapsed time")
            .unwrap();
        assert_eq!(
            session
                .resolve_exchange(&id, "Accept the limits", Some("Plan v1".into()))
                .unwrap(),
            1
        );
        assert_eq!(session.current_plan.as_ref().unwrap().content, "Plan v1");
        assert_eq!(session.exchanges[0].stage, ExchangeStage::Resolved);
    }

    #[test]
    fn only_original_agent_can_rebut() {
        let mut session = sample();
        let id = session
            .begin_exchange(1, "pt-red-team", "Challenge")
            .unwrap();
        session.record_lead_response(&id, "Response").unwrap();
        assert!(matches!(
            session.record_agent_rebuttal(&id, "pt-contrarian", "Rebuttal"),
            Err(CoreError::AgentIdentityMismatch { .. })
        ));
    }

    #[test]
    fn requires_previous_exchange_to_resolve() {
        let mut session = sample();
        session.begin_exchange(1, "pt-red-team", "First").unwrap();
        assert!(
            session
                .begin_exchange(1, "pt-contrarian", "Second")
                .is_err()
        );
    }

    #[test]
    fn independent_assessments_are_unique_and_precede_debate() {
        let mut session = sample();
        session
            .add_independent_assessment("pt-red-team", "Independent view")
            .unwrap();
        assert!(
            session
                .add_independent_assessment("pt-red-team", "Duplicate")
                .is_err()
        );
        session
            .begin_exchange(1, "pt-red-team", "Challenge")
            .unwrap();
        assert!(
            session
                .add_independent_assessment("pt-contrarian", "Late view")
                .is_err()
        );
    }

    #[test]
    fn peer_challenges_are_bounded_disjoint_and_precede_lead_debate() {
        let mut session = sample();
        session
            .add_independent_assessment("pt-red-team", "Independent risk view")
            .unwrap();
        session
            .add_independent_assessment("pt-contrarian", "Independent alternative")
            .unwrap();
        session
            .add_independent_assessment("pt-systems-architect", "Architecture view")
            .unwrap();
        session
            .add_independent_assessment("pt-risk-auditor", "Risk view")
            .unwrap();
        session
            .add_independent_assessment("pt-experiment-designer", "Experiment view")
            .unwrap();
        session
            .add_independent_assessment("pt-domain-specialist", "Domain view")
            .unwrap();
        session
            .add_peer_challenge(
                "pt-red-team",
                "pt-contrarian",
                "Material disagreement",
                "Challenge",
                "Response",
                "Clarification",
            )
            .unwrap();
        assert_eq!(session.peer_challenges.len(), 1);
        session
            .add_peer_challenge(
                "pt-systems-architect",
                "pt-risk-auditor",
                "Complementary review",
                "Challenge two",
                "Response two",
                "Clarification two",
            )
            .unwrap();
        assert!(
            session
                .add_peer_challenge(
                    "pt-experiment-designer",
                    "pt-domain-specialist",
                    "Third pair is over the limit",
                    "Challenge three",
                    "Response three",
                    "Clarification three"
                )
                .is_err()
        );
        assert!(
            session
                .add_peer_challenge(
                    "pt-red-team",
                    "pt-contrarian",
                    "Repeated participant",
                    "Challenge",
                    "Response",
                    "Clarification"
                )
                .is_err()
        );
        session
            .begin_exchange(1, "pt-red-team", "Lead challenge")
            .unwrap();
        assert!(
            session
                .add_peer_challenge(
                    "pt-red-team",
                    "pt-contrarian",
                    "Late",
                    "Challenge",
                    "Response",
                    "Clarification"
                )
                .is_err()
        );
    }

    #[test]
    fn plan_revision_judges_and_meta_evaluation_are_ordered() {
        let mut session = sample();
        assert_eq!(session.revise_plan("Plan v1").unwrap(), 1);
        assert_eq!(session.current_plan.as_ref().unwrap().content, "Plan v1");

        session
            .add_blind_audit("pt-judge-logic", "Logic review")
            .unwrap();
        assert!(session.set_meta_evaluation("Process review").is_err());
        session
            .add_blind_audit("pt-judge-evidence", "Evidence review")
            .unwrap();
        session
            .add_blind_audit("pt-judge-risk", "Risk review")
            .unwrap();
        assert!(
            session
                .add_blind_audit("pt-judge-risk", "Duplicate")
                .is_err()
        );
        session
            .set_meta_evaluation("Two repeated objections found")
            .unwrap();
        assert_eq!(session.blind_audits.len(), 3);
        assert!(session.meta_evaluation.is_some());
    }

    #[test]
    fn legacy_session_json_defaults_new_review_fields() {
        let legacy = r#"{
          "id":"legacy",
          "task":{"objective":"Legacy task","success_criteria":[],"constraints":[]},
          "status":"planning",
          "created_at_unix_ms":1,
          "updated_at_unix_ms":1,
          "current_plan":null,
          "plan_history":[],
          "independent_assessments":[],
          "exchanges":[]
        }"#;
        let session: Session = serde_json::from_str(legacy).unwrap();
        assert!(session.blind_audits.is_empty());
        assert!(session.meta_evaluation.is_none());
    }

    #[test]
    fn completed_session_rejects_new_exchanges() {
        let mut session = sample();
        session.add_blind_audit("pt-judge-logic", "Logic").unwrap();
        session
            .add_blind_audit("pt-judge-evidence", "Evidence")
            .unwrap();
        session.add_blind_audit("pt-judge-risk", "Risk").unwrap();
        session.set_meta_evaluation("Process review").unwrap();
        session.finish().unwrap();
        assert!(
            session
                .begin_exchange(1, "pt-red-team", "Too late")
                .is_err()
        );
    }
    #[test]
    fn task_spec_constructor_matches_shared_python_contract_fixture() {
        let fixture: serde_json::Value =
            serde_json::from_str(include_str!("../../../contracts/v1/task-spec.json")).unwrap();
        let task = &fixture["task_spec"];
        let objective = task["objective"].as_str().unwrap();
        let success_criteria = task["success_criteria"]
            .as_array().unwrap().iter()
            .map(|value| value.as_str().unwrap().to_owned()).collect();
        let constraints = task["constraints"]
            .as_array().unwrap().iter()
            .map(|value| value.as_str().unwrap().to_owned()).collect();

        let actual = TaskSpec::new(objective, success_criteria, constraints).unwrap();
        assert_eq!(serde_json::to_value(actual).unwrap(), fixture["expected_normalized"]);
    }

    #[test]
    fn task_spec_constructor_rejects_blank_objectives_like_python_contract() {
        for objective in ["", "   ", " \n\t "] {
            assert!(TaskSpec::new(objective, Vec::new(), Vec::new()).is_err());
        }
    }

}
