use anyhow::{Context, Result, bail};
use clap::{Parser, Subcommand};
use polythink_benchmark::{
    BenchmarkResults, BenchmarkSuite, ReviewAttestations, bundled_suite, evaluate_promotion,
    load_json,
};
use polythink_core::{Session, TaskSpec};
use polythink_evolution::EvolutionStore;
use polythink_hosts::{HOSTS, host_definition, install_mcp_bridge};
use polythink_memory::Store;
use std::{fs, path::PathBuf};

#[derive(Debug, Parser)]
#[command(name = "polythink", version, about = "PolyThink Rust engine")]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Debug, Subcommand)]
enum Commands {
    /// Initialize local PolyThink SQLite and Evolution state.
    Init {
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
    /// Create and persist a task session.
    CreateSession {
        objective: String,
        #[arg(long = "criterion")]
        success_criteria: Vec<String>,
        #[arg(long = "constraint")]
        constraints: Vec<String>,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
    /// Print a persisted task session as JSON.
    ShowSession {
        session_id: String,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
    /// List supported Rust MCP host bridges.
    HostList,
    /// Merge the PolyThink MCP server into a host's native config without deleting other MCP entries.
    HostInstall {
        host: String,
        /// Target project that receives the host MCP config. It may be a non-Rust project.
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
        /// PolyThink source checkout containing Cargo.toml and the MCP crate.
        #[arg(long, default_value = ".")]
        polythink_repo: PathBuf,
        #[arg(long, default_value = "cargo")]
        cargo_command: String,
    },
    /// Initialize the separate Evolution Council candidate store.
    EvolutionInit {
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
    /// Show a saved Evolution Council proposal.
    EvolutionShow {
        proposal_id: String,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
    /// Evaluate paired baseline/candidate benchmark results against core, holdout and regression gates.
    BenchmarkEvaluate {
        #[arg(long)]
        baseline: PathBuf,
        #[arg(long)]
        candidate: PathBuf,
        #[arg(long)]
        reviews: PathBuf,
        #[arg(long)]
        output: PathBuf,
        #[arg(long)]
        suite: Option<PathBuf>,
    },
    /// Promote a candidate only after passing benchmark gates and explicit human approval.
    PromoteCandidate {
        proposal_id: String,
        #[arg(long)]
        evaluation_report: PathBuf,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
        #[arg(long, default_value_t = false)]
        approve: bool,
    },
    /// Roll back a previously promoted release if the active files still match its receipt.
    Rollback {
        release_id: String,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Init { workspace } => {
            let store = Store::open_workspace(&workspace).with_context(|| {
                format!("could not initialize PolyThink in {}", workspace.display())
            })?;
            let evolution = EvolutionStore::open_workspace(&workspace)?;
            println!(
                "PolyThink SQLite state: {}",
                store.database_path().display()
            );
            println!("Evolution candidate store: {}", evolution.root().display());
        }
        Commands::CreateSession {
            objective,
            success_criteria,
            constraints,
            workspace,
        } => {
            let task = TaskSpec::new(objective, success_criteria, constraints)?;
            let session = Session::new(task);
            let mut store = Store::open_workspace(&workspace)?;
            store.save_session(&session)?;
            println!("{}", serde_json::to_string_pretty(&session)?);
        }
        Commands::ShowSession {
            session_id,
            workspace,
        } => {
            let store = Store::open_workspace(&workspace)?;
            let session = store
                .get_session(&session_id)?
                .with_context(|| format!("PolyThink session not found: {session_id}"))?;
            println!("{}", serde_json::to_string_pretty(&session)?);
        }
        Commands::HostList => {
            for host in HOSTS {
                println!(
                    "{}\t{}\t{}\t{}",
                    host.id,
                    host.name,
                    host.config_path.unwrap_or("manual/native adapter"),
                    host.documentation_url
                );
            }
        }
        Commands::HostInstall {
            host,
            workspace,
            polythink_repo,
            cargo_command,
        } => {
            let definition = host_definition(&host)?;
            if definition.config_path.is_none() {
                bail!(
                    "this host has no verified native MCP configuration; use its existing skill/subagent adapter"
                );
            }
            let installed = install_mcp_bridge(
                &workspace,
                &polythink_repo,
                &host,
                &cargo_command,
            )?;
            println!("Installed Rust MCP bridge for {}.", installed.host);
            println!("Target project config: {}", installed.config_path.display());
            println!("PolyThink source checkout: {}", polythink_repo.display());
            println!("Native role-agent directory: {}", installed.native_agent_path);
            println!("Use the existing V14 installer to install the native skill and role-card files.");
        }
        Commands::EvolutionInit { workspace } => {
            let store = EvolutionStore::open_workspace(&workspace)?;
            println!(
                "Evolution candidate store initialized: {}",
                store.root().display()
            );
        }
        Commands::EvolutionShow {
            proposal_id,
            workspace,
        } => {
            let store = EvolutionStore::open_workspace(&workspace)?;
            let proposal = store.load_proposal(&proposal_id)?;
            println!("{}", serde_json::to_string_pretty(&proposal)?);
        }
        Commands::BenchmarkEvaluate {
            baseline,
            candidate,
            reviews,
            output,
            suite,
        } => {
            let suite: BenchmarkSuite = match suite {
                Some(path) => load_json(&path)?,
                None => bundled_suite()?,
            };
            let baseline: BenchmarkResults = load_json(&baseline)?;
            let candidate: BenchmarkResults = load_json(&candidate)?;
            let reviews: ReviewAttestations = load_json(&reviews)?;
            let report =
                evaluate_promotion(&suite, &baseline, &candidate, &reviews, &Default::default())?;
            if let Some(parent) = output.parent().filter(|path| !path.as_os_str().is_empty()) {
                fs::create_dir_all(parent)?;
            }
            fs::write(&output, serde_json::to_vec_pretty(&report)?)?;
            println!("Evaluation report: {}", output.display());
            println!(
                "Eligible for human approval: {}",
                report.eligible_for_human_approval
            );
            for blocker in &report.blockers {
                println!("BLOCKER: {blocker}");
            }
            if !report.eligible_for_human_approval {
                println!("This report does not permit promotion.");
            }
        }
        Commands::PromoteCandidate {
            proposal_id,
            evaluation_report,
            workspace,
            approve,
        } => {
            let report: polythink_benchmark::EvaluationReport = load_json(&evaluation_report)?;
            let store = EvolutionStore::open_workspace(&workspace)?;
            let receipt = store.promote_candidate(&proposal_id, &report, approve)?;
            println!("Promoted release: {}", receipt.release_id);
            println!(
                "Backup and receipt directory: {}/releases/{}",
                store.root().display(),
                receipt.release_id
            );
        }
        Commands::Rollback {
            release_id,
            workspace,
        } => {
            let store = EvolutionStore::open_workspace(&workspace)?;
            let receipt = store.rollback(&release_id)?;
            println!("Rolled back release: {}", receipt.release_id);
        }
    }
    Ok(())
}
