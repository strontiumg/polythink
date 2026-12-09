//! Local SQLite persistence for PolyThink session snapshots.
//! Provider credentials are never accepted by this crate.

use polythink_core::Session;
use rusqlite::{Connection, OptionalExtension, params};
use std::fs;
use std::path::{Path, PathBuf};
use thiserror::Error;

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY NOT NULL,
    objective TEXT NOT NULL,
    status TEXT NOT NULL,
    updated_at_unix_ms INTEGER NOT NULL,
    snapshot_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_updated
    ON sessions(updated_at_unix_ms DESC);
";

#[derive(Debug, Error)]
pub enum StoreError {
    #[error("database error: {0}")]
    Database(#[from] rusqlite::Error),
    #[error("serialization error: {0}")]
    Serialization(#[from] serde_json::Error),
    #[error("filesystem error: {0}")]
    Filesystem(#[from] std::io::Error),
    #[error("unsafe PolyThink state path: {0}")]
    UnsafePath(String),
}

pub struct Store {
    connection: Connection,
    database_path: PathBuf,
}

impl Store {
    pub fn open_workspace(workspace: &Path) -> Result<Self, StoreError> {
        let workspace = workspace.canonicalize()?;
        let state_dir = workspace.join(".polythink");
        if state_dir.exists() && fs::symlink_metadata(&state_dir)?.file_type().is_symlink() {
            return Err(StoreError::UnsafePath(
                "workspace .polythink directory is a symlink".into(),
            ));
        }
        fs::create_dir_all(&state_dir)?;
        let canonical_state = state_dir.canonicalize()?;
        if !canonical_state.starts_with(&workspace) {
            return Err(StoreError::UnsafePath(
                "state directory resolves outside the workspace".into(),
            ));
        }
        Self::open(&canonical_state.join("engine.sqlite3"))
    }

    pub fn open(database_path: &Path) -> Result<Self, StoreError> {
        if database_path.exists()
            && fs::symlink_metadata(database_path)?
                .file_type()
                .is_symlink()
        {
            return Err(StoreError::UnsafePath(
                "database file must not be a symlink".into(),
            ));
        }
        if let Some(parent) = database_path.parent() {
            fs::create_dir_all(parent)?;
            if fs::symlink_metadata(parent)?.file_type().is_symlink() {
                return Err(StoreError::UnsafePath(
                    "database parent directory must not be a symlink".into(),
                ));
            }
        }
        let connection = Connection::open(database_path)?;
        connection.busy_timeout(std::time::Duration::from_secs(5))?;
        connection.execute_batch("PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;")?;
        connection.execute_batch(SCHEMA)?;
        Ok(Self {
            connection,
            database_path: database_path.to_path_buf(),
        })
    }

    pub fn database_path(&self) -> &Path {
        &self.database_path
    }

    pub fn save_session(&mut self, session: &Session) -> Result<(), StoreError> {
        let snapshot = serde_json::to_string(session)?;
        let status_value = serde_json::to_value(session.status)?;
        let status = status_value.as_str().unwrap_or("unknown");
        self.connection.execute(
            "INSERT INTO sessions (id, objective, status, updated_at_unix_ms, snapshot_json)
             VALUES (?1, ?2, ?3, ?4, ?5)
             ON CONFLICT(id) DO UPDATE SET objective=excluded.objective,
                 status=excluded.status, updated_at_unix_ms=excluded.updated_at_unix_ms,
                 snapshot_json=excluded.snapshot_json",
            params![
                session.id,
                session.task.objective,
                status,
                session.updated_at_unix_ms as i64,
                snapshot
            ],
        )?;
        Ok(())
    }

    pub fn get_session(&self, session_id: &str) -> Result<Option<Session>, StoreError> {
        let snapshot: Option<String> = self
            .connection
            .query_row(
                "SELECT snapshot_json FROM sessions WHERE id=?1",
                [session_id],
                |row| row.get(0),
            )
            .optional()?;
        snapshot
            .map(|json| serde_json::from_str(&json).map_err(StoreError::from))
            .transpose()
    }

    pub fn list_recent_sessions(&self, limit: u32) -> Result<Vec<Session>, StoreError> {
        let limit = i64::from(limit.clamp(1, 100));
        let mut statement = self.connection.prepare(
            "SELECT snapshot_json FROM sessions ORDER BY updated_at_unix_ms DESC LIMIT ?1",
        )?;
        let rows = statement.query_map([limit], |row| row.get::<_, String>(0))?;
        let mut sessions = Vec::new();
        for row in rows {
            sessions.push(serde_json::from_str(&row?)?);
        }
        Ok(sessions)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use polythink_core::{Session, TaskSpec};

    #[test]
    fn saves_and_restores_session_snapshot() {
        let temp = tempfile::tempdir().unwrap();
        let path = temp.path().join("engine.sqlite3");
        let mut store = Store::open(&path).unwrap();
        let task = TaskSpec::new("Test persistence", vec!["Pass".into()], vec![]).unwrap();
        let mut session = Session::new(task);
        session.set_initial_plan("Plan v0").unwrap();
        let id = session.id.clone();
        store.save_session(&session).unwrap();
        assert_eq!(store.get_session(&id).unwrap().unwrap(), session);
        assert_eq!(store.list_recent_sessions(10).unwrap().len(), 1);
    }

    #[cfg(unix)]
    #[test]
    fn rejects_database_symlinks() {
        use std::os::unix::fs::symlink;
        let temp = tempfile::tempdir().unwrap();
        let target = temp.path().join("target.sqlite3");
        let link = temp.path().join("link.sqlite3");
        fs::write(&target, b"not a database").unwrap();
        symlink(&target, &link).unwrap();
        assert!(matches!(Store::open(&link), Err(StoreError::UnsafePath(_))));
    }
}
