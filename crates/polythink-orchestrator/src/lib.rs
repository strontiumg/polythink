//! Bounded, cancellation-aware concurrent execution for independent PolyThink agents.
//!
//! Work is polled concurrently without spawning unbounded detached tasks. Results
//! are returned in original roster order even when agents complete out of order.

use futures_util::stream::{self, StreamExt};
use std::{
    future::Future,
    num::NonZeroUsize,
    time::{Duration, Instant},
};

#[derive(Debug, Clone)]
pub struct AgentTask<I> {
    pub agent_id: String,
    pub input: I,
}

#[derive(Debug)]
pub enum AgentOutcome<O, E> {
    Completed {
        index: usize,
        agent_id: String,
        output: O,
        elapsed_ms: u128,
    },
    Failed {
        index: usize,
        agent_id: String,
        error: E,
        elapsed_ms: u128,
    },
    TimedOut {
        index: usize,
        agent_id: String,
        timeout_ms: u128,
    },
}

impl<O, E> AgentOutcome<O, E> {
    pub fn index(&self) -> usize {
        match self {
            Self::Completed { index, .. }
            | Self::Failed { index, .. }
            | Self::TimedOut { index, .. } => *index,
        }
    }

    pub fn agent_id(&self) -> &str {
        match self {
            Self::Completed { agent_id, .. }
            | Self::Failed { agent_id, .. }
            | Self::TimedOut { agent_id, .. } => agent_id,
        }
    }

    pub fn is_success(&self) -> bool {
        matches!(self, Self::Completed { .. })
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SchedulerError {
    EmptyAgentId,
    DuplicateAgentId(String),
    ZeroTimeout,
    TimeoutTooLong,
    TooManyTasks,
    ParallelismTooHigh,
}

pub const MAX_PARALLEL_AGENTS: usize = 64;
pub const MAX_AGENT_TASKS: usize = 256;
pub const MAX_AGENT_TIMEOUT_SECONDS: u64 = 600;

pub async fn execute_bounded<I, O, E, F, Fut>(
    tasks: Vec<AgentTask<I>>,
    max_parallel: NonZeroUsize,
    per_agent_timeout: Duration,
    handler: F,
) -> Result<Vec<AgentOutcome<O, E>>, SchedulerError>
where
    I: Send,
    O: Send,
    E: Send,
    F: Fn(String, I) -> Fut + Clone + Send + Sync,
    Fut: Future<Output = Result<O, E>> + Send,
{
    if tasks.len() > MAX_AGENT_TASKS {
        return Err(SchedulerError::TooManyTasks);
    }
    if max_parallel.get() > MAX_PARALLEL_AGENTS {
        return Err(SchedulerError::ParallelismTooHigh);
    }
    if per_agent_timeout.is_zero() {
        return Err(SchedulerError::ZeroTimeout);
    }
    if per_agent_timeout > Duration::from_secs(MAX_AGENT_TIMEOUT_SECONDS) {
        return Err(SchedulerError::TimeoutTooLong);
    }

    let mut seen = std::collections::HashSet::with_capacity(tasks.len());
    for task in &tasks {
        if task.agent_id.trim().is_empty() {
            return Err(SchedulerError::EmptyAgentId);
        }
        if !seen.insert(task.agent_id.clone()) {
            return Err(SchedulerError::DuplicateAgentId(task.agent_id.clone()));
        }
    }

    let timeout_ms = per_agent_timeout.as_millis();
    let mut outcomes = stream::iter(tasks.into_iter().enumerate().map(|(index, task)| {
        let handler = handler.clone();
        async move {
            let started = Instant::now();
            let agent_id = task.agent_id;
            match tokio::time::timeout(per_agent_timeout, handler(agent_id.clone(), task.input))
                .await
            {
                Ok(Ok(output)) => AgentOutcome::Completed {
                    index,
                    agent_id,
                    output,
                    elapsed_ms: started.elapsed().as_millis(),
                },
                Ok(Err(error)) => AgentOutcome::Failed {
                    index,
                    agent_id,
                    error,
                    elapsed_ms: started.elapsed().as_millis(),
                },
                Err(_) => AgentOutcome::TimedOut {
                    index,
                    agent_id,
                    timeout_ms,
                },
            }
        }
    }))
    .buffer_unordered(max_parallel.get())
    .collect::<Vec<_>>()
    .await;

    outcomes.sort_by_key(AgentOutcome::index);
    Ok(outcomes)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    };

    #[tokio::test]
    async fn bounds_parallelism_and_preserves_roster_order() {
        let active = Arc::new(AtomicUsize::new(0));
        let peak = Arc::new(AtomicUsize::new(0));
        let handler = {
            let active = Arc::clone(&active);
            let peak = Arc::clone(&peak);
            move |agent_id: String, input: u8| {
                let active = Arc::clone(&active);
                let peak = Arc::clone(&peak);
                async move {
                    let now = active.fetch_add(1, Ordering::SeqCst) + 1;
                    peak.fetch_max(now, Ordering::SeqCst);
                    // The first roster item finishes last to prove result ordering.
                    let delay = if input == 0 { 35 } else { 5 };
                    tokio::time::sleep(Duration::from_millis(delay)).await;
                    active.fetch_sub(1, Ordering::SeqCst);
                    Ok::<_, String>(agent_id)
                }
            }
        };

        let tasks = (0..6)
            .map(|index| AgentTask {
                agent_id: format!("pt-agent-{index}"),
                input: index,
            })
            .collect();

        let outcomes = execute_bounded(
            tasks,
            NonZeroUsize::new(2).unwrap(),
            Duration::from_secs(1),
            handler,
        )
        .await
        .unwrap();

        assert_eq!(peak.load(Ordering::SeqCst), 2);
        assert_eq!(outcomes.len(), 6);
        assert!(outcomes.iter().all(AgentOutcome::is_success));
        assert_eq!(outcomes[0].agent_id(), "pt-agent-0");
        assert_eq!(outcomes[5].agent_id(), "pt-agent-5");
    }

    #[tokio::test]
    async fn times_out_a_slow_agent_without_losing_other_results() {
        let handler = |agent_id: String, _input: ()| async move {
            if agent_id == "slow" {
                tokio::time::sleep(Duration::from_millis(100)).await;
            }
            Ok::<_, String>(agent_id)
        };
        let tasks = vec![
            AgentTask {
                agent_id: "slow".into(),
                input: (),
            },
            AgentTask {
                agent_id: "fast".into(),
                input: (),
            },
        ];

        let outcomes = execute_bounded(
            tasks,
            NonZeroUsize::new(2).unwrap(),
            Duration::from_millis(10),
            handler,
        )
        .await
        .unwrap();

        assert!(matches!(outcomes[0], AgentOutcome::TimedOut { .. }));
        assert!(matches!(outcomes[1], AgentOutcome::Completed { .. }));
    }

    #[tokio::test]
    async fn rejects_empty_and_duplicate_agent_ids() {
        let empty = execute_bounded::<(), (), String, _, _>(
            vec![AgentTask {
                agent_id: " ".into(),
                input: (),
            }],
            NonZeroUsize::new(1).unwrap(),
            Duration::from_secs(1),
            |_, _| async { Ok(()) },
        )
        .await;
        assert!(matches!(empty, Err(SchedulerError::EmptyAgentId)));

        let duplicate = execute_bounded(
            vec![
                AgentTask {
                    agent_id: "pt-one".into(),
                    input: (),
                },
                AgentTask {
                    agent_id: "pt-one".into(),
                    input: (),
                },
            ],
            NonZeroUsize::new(1).unwrap(),
            Duration::from_secs(1),
            |_, _| async { Ok::<_, String>(()) },
        )
        .await;
        assert_eq!(
            duplicate.unwrap_err(),
            SchedulerError::DuplicateAgentId("pt-one".into())
        );
    }
}
