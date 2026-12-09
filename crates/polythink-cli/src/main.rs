use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use polythink_core::{Session, TaskSpec};
use polythink_memory::Store;
use std::path::PathBuf;

#[derive(Debug, Parser)]
#[command(name = "polythink", version, about = "PolyThink Rust engine — local task and debate state")]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Debug, Subcommand)]
enum Commands {
    /// Initialize the local PolyThink SQLite state store.
    Init { #[arg(long, default_value = ".")] workspace: PathBuf },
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
    /// Print a persisted session as JSON.
    ShowSession {
        session_id: String,
        #[arg(long, default_value = ".")]
        workspace: PathBuf,
    },
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Init { workspace } => {
            let store = Store::open_workspace(&workspace)
                .with_context(|| format!("could not initialize PolyThink in {}", workspace.display()))?;
            println!("PolyThink state initialized at {}", store.database_path().display());
        }
        Commands::CreateSession { objective, success_criteria, constraints, workspace } => {
            let task = TaskSpec::new(objective, success_criteria, constraints)?;
            let session = Session::new(task);
            let mut store = Store::open_workspace(&workspace)?;
            store.save_session(&session)?;
            println!("{}", serde_json::to_string_pretty(&session)?);
        }
        Commands::ShowSession { session_id, workspace } => {
            let store = Store::open_workspace(&workspace)?;
            let session = store.get_session(&session_id)?
                .with_context(|| format!("PolyThink session not found: {session_id}"))?;
            println!("{}", serde_json::to_string_pretty(&session)?);
        }
    }
    Ok(())
}
