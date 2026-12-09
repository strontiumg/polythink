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
            return Err(CoreError::InvalidInput("objective must not be empty".into()));
        }
        Ok(Self { objective, success_criteria, constraints })
    }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum SessionStatus { Planning, Debating, Completed }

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
    pub independent_assessments: Vec<IndependentAssessment>,
    pub exchanges: Vec<DebateExchange>,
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
            exchanges: Vec::new(),
        }
    }

    pub fn set_initial_plan(&mut self, content: impl Into<String>) -> Result<u32, CoreError> {
        if self.current_plan.is_some() || !self.exchanges.is_empty() {
            return Err(CoreError::InvalidTransition("the initial plan can only be set once"));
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

    pub fn add_independent_assessment(
        &mut self,
        agent_id: impl Into<String>,
        content: impl Into<String>,
    ) -> Result<(), CoreError> {
        if !self.exchanges.is_empty() || self.status != SessionStatus::Planning {
            return Err(CoreError::InvalidTransition("independent assessments must precede debate"));
        }
        let agent_id = non_empty(agent_id.into(), "agent id")?;
        let content = non_empty(content.into(), "assessment content")?;
        if self.independent_assessments.iter().any(|a| a.agent_id == agent_id) {
            return Err(CoreError::InvalidInput(format!("agent {agent_id} already submitted an assessment")));
        }
        self.independent_assessments.push(IndependentAssessment {
            agent_id, content, created_at_unix_ms: now_ms(),
        });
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
            return Err(CoreError::InvalidTransition("completed sessions cannot accept new exchanges"));
        }
        let plan = self.current_plan.as_ref().ok_or(CoreError::InvalidTransition(
            "set the Lead's initial plan before starting a debate",
        ))?;
        if !(1..=3).contains(&round) {
            return Err(CoreError::InvalidInput("debate round must be between 1 and 3".into()));
        }
        if self.exchanges.last().is_some_and(|e| e.stage != ExchangeStage::Resolved) {
            return Err(CoreError::InvalidTransition("resolve the previous exchange before starting another"));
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
            return Err(CoreError::InvalidTransition("the Lead can respond only after an agent challenge"));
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
            return Err(CoreError::InvalidTransition("the same agent can rebut only after the Lead responds"));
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
        let stage = self.exchanges.iter()
            .find(|e| e.id == exchange_id)
            .ok_or_else(|| CoreError::ExchangeNotFound(exchange_id.to_owned()))?
            .stage;
        if stage != ExchangeStage::AwaitingLeadResolution {
            return Err(CoreError::InvalidTransition("the Lead can resolve only after the same agent rebuts"));
        }

        let current = self.current_plan.as_ref()
            .ok_or(CoreError::InvalidTransition("session has no current plan"))?;
        let next_version = if let Some(content) = revised_plan {
            let content = non_empty(content, "revised plan")?;
            if content != current.content {
                let version = current.version + 1;
                let plan = PlanVersion { version, content, created_at_unix_ms: now_ms() };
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

    pub fn finish(&mut self) -> Result<(), CoreError> {
        if self.current_plan.is_none() {
            return Err(CoreError::InvalidTransition("a session needs a plan before completion"));
        }
        if self.exchanges.iter().any(|e| e.stage != ExchangeStage::Resolved) {
            return Err(CoreError::InvalidTransition("all Lead-agent exchanges must be resolved before completion"));
        }
        self.status = SessionStatus::Completed;
        self.touch();
        Ok(())
    }

    fn exchange_mut(&mut self, exchange_id: &str) -> Result<&mut DebateExchange, CoreError> {
        self.exchanges.iter_mut().find(|e| e.id == exchange_id)
            .ok_or_else(|| CoreError::ExchangeNotFound(exchange_id.to_owned()))
    }

    fn touch(&mut self) { self.updated_at_unix_ms = now_ms(); }
}

fn non_empty(value: String, field: &str) -> Result<String, CoreError> {
    let value = value.trim().to_owned();
    if value.is_empty() {
        Err(CoreError::InvalidInput(format!("{field} must not be empty")))
    } else {
        Ok(value)
    }
}

fn now_ms() -> u128 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_millis()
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
        let id = session.begin_exchange(1, "pt-red-team", "Retry loop is unbounded").unwrap();
        assert!(session.record_agent_rebuttal(&id, "pt-red-team", "Add a circuit breaker").is_err());
        session.record_lead_response(&id, "Bound retries with backoff").unwrap();
        session.record_agent_rebuttal(&id, "pt-red-team", "Also cap total elapsed time").unwrap();
        assert_eq!(session.resolve_exchange(&id, "Accept the limits", Some("Plan v1".into())).unwrap(), 1);
        assert_eq!(session.current_plan.as_ref().unwrap().content, "Plan v1");
        assert_eq!(session.exchanges[0].stage, ExchangeStage::Resolved);
    }

    #[test]
    fn only_original_agent_can_rebut() {
        let mut session = sample();
        let id = session.begin_exchange(1, "pt-red-team", "Challenge").unwrap();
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
        assert!(session.begin_exchange(1, "pt-contrarian", "Second").is_err());
    }

    #[test]
    fn independent_assessments_are_unique_and_precede_debate() {
        let mut session = sample();
        session.add_independent_assessment("pt-red-team", "Independent view").unwrap();
        assert!(session.add_independent_assessment("pt-red-team", "Duplicate").is_err());
        session.begin_exchange(1, "pt-red-team", "Challenge").unwrap();
        assert!(session.add_independent_assessment("pt-contrarian", "Late view").is_err());
    }

    #[test]
    fn completed_session_rejects_new_exchanges() {
        let mut session = sample();
        session.finish().unwrap();
        assert!(session.begin_exchange(1, "pt-red-team", "Too late").is_err());
    }
}
