use polythink_core::{Session, TaskSpec};
use polythink_evolution::{EvolutionInput, EvolutionStore, run_evolution_council};
use polythink_memory::Store;
use polythink_orchestrator::{AgentOutcome, AgentTask};
use polythink_runtime::{AgentPrompt, Runtime};

use rmcp::{
    ErrorData as McpError, ServiceExt, handler::server::wrapper::Parameters, schemars::JsonSchema,
    tool, tool_router, transport::stdio,
};
use serde::Deserialize;
use serde_json::{Value, json};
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
struct SessionIdParams {
    session_id: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct SetPlanParams {
    session_id: String,
    content: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct AssessmentParams {
    session_id: String,
    agent_id: String,
    content: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct BeginExchangeParams {
    session_id: String,
    round: u8,
    agent_id: String,
    challenge: String,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct ExchangeResponseParams {
    session_id: String,
    exchange_id: String,
    content: String,
}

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

fn default_max_tokens() -> u32 {
    5000
}
fn default_temperature() -> f64 {
    0.2
}

#[derive(Debug, Deserialize, JsonSchema)]
struct AgentPromptInput {
    agent_id: String,
    system: String,
    prompt: String,
    #[serde(default = "default_max_tokens")]
    max_tokens: u32,
    #[serde(default = "default_temperature")]
    temperature: f64,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct RunAgentBatchParams {
    tasks: Vec<AgentPromptInput>,
    /// Must be true only after the user explicitly authorizes provider API charges.
    cost_authorized: bool,
}

fn default_rounds() -> u8 {
    2
}

#[derive(Debug, Deserialize, JsonSchema)]
struct RunFullWorkflowParams {
    objective: String,
    #[serde(default)]
    success_criteria: Vec<String>,
    #[serde(default)]
    constraints: Vec<String>,
    #[serde(default = "default_rounds")]
    rounds: u8,
    /// Must be true only after the user explicitly authorizes the multi-call workflow cost.
    cost_authorized: bool,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct RunEvolutionCouncilParams {
    baseline_version: String,
    diagnostics: String,
    #[serde(default)]
    benchmark_history: String,
    #[serde(default)]
    evidence_references: Vec<String>,
    target_paths: Vec<String>,
    /// Must be true only after explicit approval for approximately 53 API calls.
    cost_authorized: bool,
}

#[derive(Debug, Deserialize, JsonSchema)]
struct EvolutionProposalParams {
    proposal_id: String,
}

#[derive(Clone)]
struct PolyThinkServer {
    store: Arc<Mutex<Store>>,
    runtime: Option<Arc<Runtime>>,
    workspace: Arc<PathBuf>,
}

impl PolyThinkServer {
    fn workflow_summary(session: &Session, status: &str, error: Option<&str>) -> Value {
        let plan = session.current_plan.as_ref();
        let unresolved = session
            .exchanges
            .iter()
            .find(|exchange| exchange.stage != polythink_core::ExchangeStage::Resolved)
            .map(|exchange| {
                json!({
                    "exchange_id": exchange.id,
                    "round": exchange.round,
                    "agent_id": exchange.agent_id,
                    "stage": format!("{:?}", exchange.stage)
                })
            });
        let mut summary = json!({
            "status": status,
            "session_id": session.id,
            "session_status": session.status,
            "plan_version": plan.map(|value| value.version),
            "current_plan": plan.map(|value| value.content.as_str()),
            "independent_assessments_completed": session.independent_assessments.len(),
            "debate_exchanges_total": session.exchanges.len(),
            "debate_exchanges_resolved": session.exchanges.iter()
                .filter(|exchange| exchange.stage == polythink_core::ExchangeStage::Resolved)
                .count(),
            "rounds_reached": session.exchanges.iter().map(|exchange| exchange.round).max().unwrap_or(0),
            "blind_judges_completed": session.blind_audits.iter().map(|audit| audit.judge_id.as_str()).collect::<Vec<_>>(),
            "meta_evaluation_completed": session.meta_evaluation.is_some(),
            "unresolved_exchange": unresolved,
            "full_record_tool": "polythink_get_session"
        });
        if let Some(error) = error {
            summary["error"] = json!(error);
        }
        summary
    }

    fn new(store: Store, runtime: Option<Arc<Runtime>>, workspace: PathBuf) -> Self {
        Self {
            store: Arc::new(Mutex::new(store)),
            runtime,
            workspace: Arc::new(workspace),
        }
    }

    fn load_session(&self, id: &str) -> Result<Session, McpError> {
        let store = self
            .store
            .lock()
            .map_err(|_| McpError::internal_error("session store lock is poisoned", None))?;
        store
            .get_session(id)
            .map_err(|e| McpError::internal_error(e.to_string(), None))?
            .ok_or_else(|| McpError::invalid_params("unknown PolyThink session_id", None))
    }

    fn save_session(&self, session: &Session) -> Result<(), McpError> {
        let mut store = self
            .store
            .lock()
            .map_err(|_| McpError::internal_error("session store lock is poisoned", None))?;
        store
            .save_session(session)
            .map_err(|e| McpError::internal_error(e.to_string(), None))
    }

    fn render(session: &Session) -> Result<String, McpError> {
        serde_json::to_string_pretty(session)
            .map_err(|e| McpError::internal_error(e.to_string(), None))
    }
}

#[tool_router(server_handler)]
impl PolyThinkServer {
    #[tool(
        description = "Create a persistent PolyThink task session. The host AI remains responsible for generating the plan and specialist responses."
    )]
    fn polythink_create_session(
        &self,
        Parameters(params): Parameters<CreateSessionParams>,
    ) -> Result<String, McpError> {
        let task = TaskSpec::new(
            params.objective,
            params.success_criteria,
            params.constraints,
        )
        .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        let session = Session::new(task);
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Retrieve the complete persisted state of a PolyThink session, including plan history and agent exchanges."
    )]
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
        session
            .set_initial_plan(params.content)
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
        session
            .add_independent_assessment(params.agent_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Start one specialist's challenge against the latest Lead plan. Only one unresolved exchange is allowed at a time."
    )]
    fn polythink_begin_exchange(
        &self,
        Parameters(params): Parameters<BeginExchangeParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session
            .begin_exchange(params.round, params.agent_id, params.challenge)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Record the fixed Lead Thinker's response to the active specialist challenge."
    )]
    fn polythink_record_lead_response(
        &self,
        Parameters(params): Parameters<ExchangeResponseParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session
            .record_lead_response(&params.exchange_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Record the rebuttal from the same specialist who opened this exchange. A different agent identity is rejected."
    )]
    fn polythink_record_agent_rebuttal(
        &self,
        Parameters(params): Parameters<AgentRebuttalParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session
            .record_agent_rebuttal(&params.exchange_id, &params.agent_id, params.content)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Resolve the exchange after the same agent's rebuttal. An optional changed plan creates a new plan version."
    )]
    fn polythink_resolve_exchange(
        &self,
        Parameters(params): Parameters<ResolveExchangeParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session
            .resolve_exchange(&params.exchange_id, params.resolution, params.revised_plan)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }

    #[tool(
        description = "Run a bounded batch of role-routed model calls using .polythink/runtime.json. Each task's agent_id selects its configured provider and model. The caller supplies prompts; this tool does not launch host-native subagent sessions."
    )]
    async fn polythink_run_agent_batch(
        &self,
        Parameters(params): Parameters<RunAgentBatchParams>,
    ) -> Result<String, McpError> {
        if !params.cost_authorized {
            return Err(McpError::invalid_params(
                "Set cost_authorized=true only after the user has explicitly approved the provider API call cost.",
                None,
            ));
        }
        let runtime = self.runtime.as_ref().ok_or_else(|| {
            McpError::invalid_params(
                "PolyThink API runtime is not configured. Add .polythink/runtime.json, set the referenced provider environment variables, and restart the MCP server.",
                None,
            )
        })?;
        let tasks = params
            .tasks
            .into_iter()
            .map(|task| AgentTask {
                agent_id: task.agent_id,
                input: AgentPrompt {
                    system: task.system,
                    prompt: task.prompt,
                    max_tokens: task.max_tokens,
                    temperature: task.temperature,
                },
            })
            .collect();

        let outcomes = runtime
            .run_batch(tasks)
            .await
            .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        let results: Vec<Value> = outcomes
            .into_iter()
            .map(|outcome| match outcome {
                AgentOutcome::Completed {
                    index,
                    agent_id,
                    output,
                    elapsed_ms,
                } => json!({
                    "index": index,
                    "agent_id": agent_id,
                    "status": "completed",
                    "text": output.text,
                    "model": output.model,
                    "usage": output.usage,
                    "elapsed_ms": elapsed_ms
                }),
                AgentOutcome::Failed {
                    index,
                    agent_id,
                    error,
                    elapsed_ms,
                } => json!({
                    "index": index,
                    "agent_id": agent_id,
                    "status": "failed",
                    "error": error,
                    "elapsed_ms": elapsed_ms
                }),
                AgentOutcome::TimedOut {
                    index,
                    agent_id,
                    timeout_ms,
                } => json!({
                    "index": index,
                    "agent_id": agent_id,
                    "status": "timed_out",
                    "timeout_ms": timeout_ms
                }),
            })
            .collect();
        serde_json::to_string_pretty(&results)
            .map_err(|error| McpError::internal_error(error.to_string(), None))
    }

    #[tool(
        description = "Run the complete PolyThink task workflow: Lead Plan V0, ten independent specialists, up to two selected peer-challenge pairs, alternative-plan synthesis, sequential two-way debate rounds against the same Lead, three fresh blind judges, final Lead synthesis, and Meta-Evaluator. Requires .polythink/runtime.json and explicit user approval for provider API costs. Two rounds make approximately 97 calls before peer review, up to 104 total."
    )]
    async fn polythink_run_full_workflow(
        &self,
        Parameters(params): Parameters<RunFullWorkflowParams>,
    ) -> Result<String, McpError> {
        if !params.cost_authorized {
            return Err(McpError::invalid_params(
                "Set cost_authorized=true only after the user has explicitly approved the full workflow's provider API cost.",
                None,
            ));
        }
        let runtime = self.runtime.clone().ok_or_else(|| {
            McpError::invalid_params(
                "PolyThink API runtime is not configured. Add .polythink/runtime.json, set the referenced provider environment variables, and restart the MCP server.",
                None,
            )
        })?;
        let task = TaskSpec::new(
            params.objective,
            params.success_criteria,
            params.constraints,
        )
        .map_err(|error| McpError::invalid_params(error.to_string(), None))?;

        let store = Arc::clone(&self.store);
        let checkpoint = move |session: &Session| -> Result<(), String> {
            let mut database = store
                .lock()
                .map_err(|_| "PolyThink session store lock is poisoned".to_owned())?;
            database
                .save_session(session)
                .map_err(|error| error.to_string())
        };

        match polythink_workflow::run_full_workflow(
            runtime.as_ref(),
            task,
            params.rounds,
            checkpoint,
        )
        .await
        {
            Ok(session) => {
                self.save_session(&session)?;
                let summary = Self::workflow_summary(&session, "completed", None);
                serde_json::to_string_pretty(&summary)
                    .map_err(|error| McpError::internal_error(error.to_string(), None))
            }
            Err(failure) => {
                // Every successful stage is checkpointed. Save the final partial state too.
                self.save_session(&failure.partial_session)?;
                let error = failure.error.to_string();
                let summary =
                    Self::workflow_summary(&failure.partial_session, "incomplete", Some(&error));
                serde_json::to_string_pretty(&summary)
                    .map_err(|error| McpError::internal_error(error.to_string(), None))
            }
        }
    }

    #[tool(
        description = "Run the separate PolyThink Evolution Lead and ten-specialist Council. Generates an isolated candidate proposal and debate record; it never edits production. Requires .polythink/runtime.json and explicit user approval for approximately 53 model calls."
    )]
    async fn polythink_run_evolution_council(
        &self,
        Parameters(params): Parameters<RunEvolutionCouncilParams>,
    ) -> Result<String, McpError> {
        if !params.cost_authorized {
            return Err(McpError::invalid_params(
                "Set cost_authorized=true only after the user has explicitly approved the Evolution Council API cost.",
                None,
            ));
        }
        let runtime = self.runtime.as_ref().ok_or_else(|| {
            McpError::invalid_params(
                "PolyThink API runtime is not configured. Add .polythink/runtime.json and restart MCP.",
                None,
            )
        })?;
        let store = EvolutionStore::open_workspace(self.workspace.as_ref())
            .map_err(|error| McpError::internal_error(error.to_string(), None))?;
        let target_files = store
            .load_target_files(&params.target_paths)
            .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        let input = EvolutionInput {
            baseline_version: params.baseline_version,
            diagnostics: params.diagnostics,
            benchmark_history: params.benchmark_history,
            evidence_references: params.evidence_references,
            target_files,
        };
        let run = run_evolution_council(runtime.as_ref(), input)
            .await
            .map_err(|error| McpError::internal_error(error.to_string(), None))?;
        let proposal_id = run.proposal.proposal_id.clone();
        let recommendation = run.proposal.recommendation;
        let title = run.proposal.title.clone();
        let targets: Vec<String> = run
            .proposal
            .changes
            .iter()
            .map(|change| change.target_path.clone())
            .collect();
        let calls = run.provider_calls_estimate;
        let proposal_path = store
            .save_run(&run)
            .map_err(|error| McpError::internal_error(error.to_string(), None))?;
        serde_json::to_string_pretty(&json!({
            "status": "candidate_proposed",
            "proposal_id": proposal_id,
            "title": title,
            "recommendation": recommendation,
            "target_files": targets,
            "proposal_directory": proposal_path,
            "estimated_provider_calls": calls,
            "production_modified": false,
            "next_step": "run paired baseline/candidate benchmarks; promotion requires all gates and explicit human approval"
        })).map_err(|error| McpError::internal_error(error.to_string(), None))
    }

    #[tool(
        description = "Retrieve a saved Evolution Council proposal, including its recommendation and target file changes."
    )]
    fn polythink_evolution_get_proposal(
        &self,
        Parameters(params): Parameters<EvolutionProposalParams>,
    ) -> Result<String, McpError> {
        let store = EvolutionStore::open_workspace(self.workspace.as_ref())
            .map_err(|error| McpError::internal_error(error.to_string(), None))?;
        let proposal = store
            .load_proposal(&params.proposal_id)
            .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        serde_json::to_string_pretty(&proposal)
            .map_err(|error| McpError::internal_error(error.to_string(), None))
    }

    #[tool(
        description = "Complete a PolyThink session. Every recorded Lead-agent exchange must already be resolved."
    )]
    fn polythink_finish_session(
        &self,
        Parameters(params): Parameters<SessionIdParams>,
    ) -> Result<String, McpError> {
        let mut session = self.load_session(&params.session_id)?;
        session
            .finish()
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        self.save_session(&session)?;
        Self::render(&session)
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let workspace: PathBuf = std::env::var_os("POLYTHINK_WORKSPACE")
        .map(PathBuf::from)
        .unwrap_or(std::env::current_dir()?);
    let workspace = workspace.canonicalize()?;
    let store = Store::open_workspace(&workspace)?;
    let runtime_path = workspace.join(".polythink").join("runtime.json");
    let runtime = if runtime_path.exists() {
        Some(Arc::new(Runtime::from_file(&runtime_path)?))
    } else {
        None
    };
    let service = PolyThinkServer::new(store, runtime, workspace)
        .serve(stdio())
        .await?;
    service.waiting().await?;
    Ok(())
}
