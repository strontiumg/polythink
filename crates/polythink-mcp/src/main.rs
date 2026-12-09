use polythink_core::{Session, TaskSpec};
use polythink_memory::Store;
use rmcp::{
    ErrorData as McpError, ServiceExt,
    handler::server::wrapper::Parameters,
    schemars::JsonSchema,
    tool, tool_router,
    transport::stdio,
};
use serde::Deserialize;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

#[derive(Debug, Deserialize, JsonSchema)]
struct CreateSessionParams {
    objective: String,
    #[serde(default)]
    success_criteria: Vec<String>,
    #[serde(default)]
    constraints: Vec<String>,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct SessionIdParams { session_id: String }

#[derive(Debug, Deserialize, JsonSchema)]
struct SetPlanParams { session_id: String, content: String }

#[derive(Debug, Deserialize, JsonSchema)]
struct AssessmentParams { session_id: String, agent_id: String, content: String }

#[derive(Debug, Deserialize, JsonSchema)]
struct BeginExchangeParams {
    session_id: String,
    round: u8,
    agent_id: String,
    challenge: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct ExchangeResponseParams { session_id: String, exchange_id: String, content: String }

#[derive(Debug, Deserialize, JsonSchema)]
struct AgentRebuttalParams {
    session_id: String,
    exchange_id: String,
    agent_id: String,
    content: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct ResolveExchangeParams {
    session_id: String,
    exchange_id: String,
    resolution: String,
    revised_plan: Option<String>,
}

#[derive(Clone)]
struct PolyThinkServer { store: Arc<Mutex<Store>> }

impl PolyThinkServer {
    fn new(store: Store) -> Self { Self { store: Arc::new(Mutex::new(store)) } }

    fn load_session(&self, id: &str) -> Result<Session, McpError> {
        let store = self.store.lock()
            .map_err(|_| McpError::internal_error("session store lock is poisoned", None))?;
        store.get_session(id)
            .map_err(|e| McpError::internal_error(e.to_string(), None))?
            .ok_or_else(|| McpError::invalid_params("unknown PolyThink session_id", None))
    }

    fn save_session(&self, session: &Session) -> Result<(), McpError> {
        let mut store = self.store.lock()
            .map_err(|_| McpError::internal_error("session store lock is poisoned", None))?;
        store.save_session(session)
            .map_err(|e| McpError::internal_error(e.to_string(), None))
    }

    fn render(session: &Session) -> Result<String, McpError> {
        serde_json::to_string_pretty(session)
            .map_err(|e| McpError::internal_error(e.to_string(), None))
    }
}

#[tool_router(server_handler)]
impl PolyThinkServer {
    #[tool(description = "Create a persistent PolyThink task session. The host AI remains responsible for generating the plan and specialist responses.")]
    fn polythink_create_session(
        &self,
        Parameters(params): Parameters<CreateSessionParams>,
    ) -> Result<String, McpError> {
        let task = TaskSpec::new(params.objective, params.success_criteria, params.constraints)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        let session = Session::new(task);
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Retrieve the complete persisted state of a PolyThink session, including plan history and agent exchanges.")]
    fn polythink_get_session(
        &self,
        Parameters(params): Parameters<SessionIdParams>,
    ) -> Result<String, McpError> {
        Self::render(&self.load_session(&params.session_id)?)
    }

    #[tool(description = "Store the fixed Lead Thinker's initial Plan V0.")]
    fn polythink_set_initial_plan(
        &self,
        Parameters(params): Parameters<SetPlanParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.set_initial_plan(params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Record one specialist's independent assessment before debate begins.")]
    fn polythink_add_independent_assessment(
        &self,
        Parameters(params): Parameters<AssessmentParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.add_independent_assessment(params.agent_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Start one specialist's challenge against the latest Lead plan. Only one unresolved exchange is allowed at a time.")]
    fn polythink_begin_exchange(
        &self,
        Parameters(params): Parameters<BeginExchangeParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.begin_exchange(params.round, params.agent_id, params.challenge)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Record the fixed Lead Thinker's response to the active specialist challenge.")]
    fn polythink_record_lead_response(
        &self,
        Parameters(params): Parameters<ExchangeResponseParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.record_lead_response(&params.exchange_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Record the rebuttal from the same specialist who opened this exchange. A different agent identity is rejected.")]
    fn polythink_record_agent_rebuttal(
        &self,
        Parameters(params): Parameters<AgentRebuttalParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.record_agent_rebuttal(&params.exchange_id, &params.agent_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Resolve the exchange after the same agent's rebuttal. An optional changed plan creates a new plan version.")]
    fn polythink_resolve_exchange(
        &self,
        Parameters(params): Parameters<ResolveExchangeParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.resolve_exchange(&params.exchange_id, params.resolution, params.revised_plan)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(description = "Complete a PolyThink session. Every recorded Lead-agent exchange must already be resolved.")]
    fn polythink_finish_session(
        &self,
        Parameters(params): Parameters<SessionIdParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session.finish().map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let workspace: PathBuf = std::env::current_dir()?;
    let store = Store::open_workspace(&workspace)?;
    let service = PolyThinkServer::new(store).serve(stdio()).await?;
    service.waiting().await?;
    Ok(())
}
