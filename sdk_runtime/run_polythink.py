#!/usr/bin/env python3
"""Run PolyThink V14 with the Google Antigravity Python SDK."""
from __future__ import annotations

import argparse
import asyncio
import csv
import io
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from polythink_contracts import normalize_task_spec


AGENTS = [
    ("pt-systems-architect", "Systems Architect", "Architecture, dependencies, interfaces, scalability, sequencing, and maintainability."),
    ("pt-research-evidence", "Research & Evidence Analyst", "Source quality, factual accuracy, current research, and evidence traceability."),
    ("pt-domain-specialist", "Domain Specialist", "Task-specific domain standards, mechanisms, constraints, and specialist knowledge."),
    ("pt-quantitative-analyst", "Quantitative Analyst", "Mathematics, statistics, costs, forecasts, sensitivity analysis, and quantified trade-offs."),
    ("pt-user-operator", "User & Operator Advocate", "User needs, adoption, usability, workflow friction, and operational constraints."),
    ("pt-red-team", "Red Team Adversary", "Premortems, edge cases, abuse cases, security, and failure pathways."),
    ("pt-contrarian", "Contrarian Strategist", "First principles, alternative strategies, hidden assumptions, and counterfactuals."),
    ("pt-experiment-designer", "Experiment Designer", "Falsifiable hypotheses, experiments, prototypes, simulations, and validation."),
    ("pt-risk-auditor", "Risk & Safety Auditor", "Safety, privacy, legal/compliance exposure, reversibility, and governance."),
    ("pt-simplicity-optimizer", "Simplicity & Optimization Specialist", "Simplicity, lifecycle efficiency, maintainability, and removal of unnecessary complexity."),
]

JUDGES = [
    ("pt-judge-logic", "Logic & Feasibility Auditor", "Logic, internal consistency, completeness, feasibility, dependencies, and implementation gaps."),
    ("pt-judge-evidence", "Evidence & Accuracy Auditor", "Factual accuracy, source quality, unsupported claims, calculations, freshness, and uncertainty."),
    ("pt-judge-risk", "Adversarial Risk Auditor", "Critical failure modes, safety, security, reversibility, external effects, and hidden risks."),
]

META_EVALUATOR = ("pt-meta-evaluator", "Process Quality Reviewer", "Coverage, debate quality, repetition, evidence handling, round-two value, and resource efficiency.")

EVOLUTION_LEAD = ("pt-evolution-lead", "Evolution Lead", "Root-cause analysis and candidate design for measured PolyThink system improvements.")
EVOLUTION_COUNCIL = [
    ("pt-evo-reasoning-optimizer", "Reasoning Optimizer", "Reasoning decomposition, search, anchoring, stopping rules, and debate efficiency."),
    ("pt-evo-memory-engineer", "Memory Engineer", "Memory provenance, retrieval quality, freshness, data integrity, privacy, and learning."),
    ("pt-evo-prompt-architect", "Prompt Architect", "Agent prompts, role boundaries, output schemas, instruction consistency, and prompt robustness."),
    ("pt-evo-benchmark-specialist", "Benchmark Specialist", "Paired comparisons, holdout validity, evaluator rubrics, sample adequacy, and benchmark leakage."),
    ("pt-evo-model-researcher", "Model Researcher", "Task-specific model quality, model diversity, routing, availability, latency, and cost."),
    ("pt-evo-architecture-optimizer", "Architecture Optimizer", "Runtime orchestration, state, concurrency, interfaces, idempotency, and compatibility."),
    ("pt-evo-performance-analyst", "Performance Analyst", "Domain-specific agent performance, contribution quality, calibration, cost, and latency."),
    ("pt-evo-adversarial-reviewer", "Adversarial Reviewer", "Reward hacking, benchmark overfit, permission escalation, unsafe regressions, and failure cases."),
    ("pt-evo-reliability-engineer", "Reliability Engineer", "Checkpointing, recovery, retries, migrations, observability, and rollback."),
    ("pt-evo-independent-evaluator", "Independent Evaluator", "Independent root-cause analysis, confounders, and evidentiary sufficiency."),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem", help="The objective or problem for the Lead to plan")
    parser.add_argument("--workspace", type=Path, default=Path.cwd(), help="Workspace available to Antigravity agents")
    parser.add_argument("--success-criteria", default="", help="Optional measurable success criteria")
    parser.add_argument("--constraints", default="", help="Optional constraints")
    parser.add_argument("--rounds", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--model-map", type=Path, default=None, help="JSON mapping of subagent names to model IDs supported by the configured endpoint")
    parser.add_argument("--resume", type=Path, default=None, help="Resume from a PolyThink session directory containing checkpoint.json")
    parser.add_argument("--evolution-review", action="store_true", help="Run the additional ten-member Evolution Council after task completion (higher cost/latency)")
    return parser.parse_args()


def slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")[:56] or "task"


def make_initial_session(workspace: Path, problem: str, rounds: int) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    session = workspace / ".polythink" / "sessions" / f"{stamp}-{slugify(problem)}"
    session.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema_version": "2.0",
        "session_id": session.name,
        "title": problem[:180],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "version": "14.0.0",
        "mode": "SDK PERSISTENT",
        "status": "running",
        "lead_identity": "Lead Thinker (single persistent workflow handle for this run)",
        "expected_agents": [name for name, _, _ in AGENTS],
        "agents_completed_by_round": {str(i): [] for i in range(1, rounds + 1)},
        "expected_judges": [name for name, _, _ in JUDGES],
        "judges_completed": [],
        "expected_meta_evaluator": META_EVALUATOR[0],
        "meta_evaluator_completed": False,
        "expected_evolution_lead": EVOLUTION_LEAD[0],
        "expected_evolution_agents": [name for name, _, _ in EVOLUTION_COUNCIL],
        "evolution_review_requested": False,
        "evolution_review_completed": False,
        "evolution_agents_completed": [],
        "rounds_planned": rounds,
        "plan_version": "v0",
        "context_continuity": "live_workflow_handles",
        "unresolved_high_severity": [],
    }
    (session / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (session / "final-plan.md").write_text("# Final Plan\n\n_Not finalized._\n", encoding="utf-8")
    (session / "run-report.md").write_text("# PolyThink V14 Run\n\nStatus: running\n", encoding="utf-8")
    return session


def load_model_map(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    payload = json.loads(path.expanduser().read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("--model-map must contain a JSON object")
    known = {name for name, _, _ in AGENTS + JUDGES + EVOLUTION_COUNCIL} | {META_EVALUATOR[0], EVOLUTION_LEAD[0]}
    unknown = sorted(set(payload) - known)
    if unknown:
        raise ValueError("Unknown model-map keys: " + ", ".join(unknown))
    clean = {}
    for name, model_id in payload.items():
        if not isinstance(model_id, str) or not model_id.strip() or "YOUR_SUPPORTED_MODEL_ID" in model_id:
            raise ValueError(f"Model ID for {name} must be a real, non-empty model identifier")
        clean[name] = model_id.strip()
    return clean



def load_evolution_memory(workspace: Path, max_records: int = 12) -> dict:
    """Load a bounded, low-sensitivity summary of prior Evolution Engine records."""
    root = workspace / ".polythink" / "evolution" / "memory"
    result = {}
    for name in ("lessons.jsonl", "agent-performance.jsonl", "evolution-events.jsonl", "task-outcomes.jsonl"):
        path = root / name
        records = []
        if path.is_file():
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-max_records:]:
                try:
                    item = json.loads(line)
                    if isinstance(item, dict):
                        # Avoid passing secrets or free-form personal records: keep bounded, task-relevant fields only.
                        allow = {key: item.get(key) for key in (
                            "record_id", "session_id", "source_session_id", "task_category", "record_type",
                            "statement", "observed_outcome", "measured_metrics", "evidence_status",
                            "confidence", "limitations", "process_improvements", "benchmark_suggestions",
                            "agent_id", "domain", "sample_count", "metrics", "proposal_id", "status"
                        ) if key in item}
                        records.append(allow)
                except json.JSONDecodeError:
                    continue
        result[name] = records
    return result


async def run(args: argparse.Namespace) -> Path:
    workspace = args.workspace.expanduser().resolve()
    if not workspace.exists() or not workspace.is_dir():
        raise ValueError(f"Workspace directory does not exist: {workspace}")

    try:
        from google.antigravity import Agent, BuiltinTools, LocalAgentConfig, types
    except ImportError as exc:
        raise RuntimeError(
            "Google Antigravity Python SDK is not installed in this Python environment. "
            "Install it with `python3 -m pip install --upgrade google-antigravity` and authenticate before running workflows."
        ) from exc

    model_map = load_model_map(args.model_map)
    resume_state = None
    if args.resume:
        session_dir = args.resume.expanduser().resolve()
        checkpoint_path = session_dir / "checkpoint.json"
        if not session_dir.is_dir() or not checkpoint_path.is_file():
            raise ValueError("--resume must point to a session directory containing checkpoint.json")
        resume_state = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if resume_state.get("status") == "completed":
            raise ValueError("This PolyThink session is already completed; create a new session instead of resuming it")
        manifest_path = session_dir / "manifest.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            problem = manifest.get("title") or resume_state.get("task") or args.problem or "resumed task"
            rounds = int(manifest.get("rounds_planned", args.rounds))
        else:
            problem = resume_state.get("task") or args.problem or "resumed task"
            rounds = args.rounds
    else:
        if not args.problem or not args.problem.strip():
            raise ValueError("--problem is required unless --resume is supplied")
        session_dir = make_initial_session(workspace, args.problem, args.rounds)
        problem = args.problem.strip()
        rounds = args.rounds

    criteria_value = args.success_criteria or (
        resume_state.get("success_criteria") if resume_state else
        "Infer measurable criteria; identify assumptions explicitly."
    )
    constraints_value = args.constraints or (
        resume_state.get("constraints") if resume_state else
        "No extra constraints provided; label assumptions."
    )
    criteria_values = [criteria_value] if isinstance(criteria_value, str) and criteria_value else (criteria_value or [])
    constraints_values = [constraints_value] if isinstance(constraints_value, str) and constraints_value else (constraints_value or [])
    task_spec = normalize_task_spec({
        "objective": problem,
        "success_criteria": criteria_values,
        "constraints": constraints_values,
    })
    problem = task_spec["objective"]
    criteria_value = "\n".join(task_spec["success_criteria"])
    constraints_value = "\n".join(task_spec["constraints"])

    subagents = []
    for name, title, focus in AGENTS:
        kwargs = {
            "name": name,
            "description": f"PolyThink V14 {title}. Independently challenge and improve the fixed Lead's same evolving plan. Focus: {focus}",
            "system_instructions": (
                f"You are the persistent PolyThink V14 specialist: {title}. Focus: {focus} "
                "Debate only the one fixed Lead Thinker, never other agents by default. Be specific, falsifiable, evidence-aware, "
                "and willing to revise your position. Never edit the Lead's plan directly."
            ),
        }
        if name in {"pt-research-evidence", "pt-domain-specialist", "pt-risk-auditor", "pt-user-operator"}:
            kwargs["capabilities"] = types.SubagentCapabilities(enabled_tools=[BuiltinTools.VIEW_FILE, BuiltinTools.SEARCH_WEB, BuiltinTools.READ_URL_CONTENT])
        elif name in {"pt-quantitative-analyst", "pt-experiment-designer", "pt-red-team"}:
            kwargs["capabilities"] = types.SubagentCapabilities(
                enabled_tools=[BuiltinTools.VIEW_FILE, BuiltinTools.RUN_COMMAND],
                run_command_config=types.RunCommandConfig(enable_sandbox=True),
            )
        if name in model_map:
            kwargs["model"] = model_map[name]
        subagents.append(types.SubagentConfig(**kwargs))

    for name, title, focus in JUDGES:
        kwargs = {
            "name": name,
            "description": f"Fresh blind PolyThink auditor: {title}. Focus: {focus}",
            "system_instructions": (
                f"You are a fresh independent PolyThink V14 judge: {title}. Focus: {focus}. "
                "You have not participated in the debate. Audit only the supplied task, plan, evidence, and experiment registers. "
                "Do not infer debate history, reward consensus, or rewrite the plan. Identify concrete blockers and corrections."
            ),
            "capabilities": types.SubagentCapabilities(enabled_tools=[]),
        }
        if name in model_map:
            kwargs["model"] = model_map[name]
        subagents.append(types.SubagentConfig(**kwargs))

    meta_name, meta_title, meta_focus = META_EVALUATOR
    meta_kwargs = {
        "name": meta_name,
        "description": f"PolyThink process-only reviewer: {meta_title}. Focus: {meta_focus}",
        "system_instructions": (
            "You review the PolyThink process only after the Lead has finalized the task decision. "
            "Do not change or re-decide the plan. Evaluate coverage, debate completeness, repetition, evidence use, "
            "round-two value, blind-judge isolation, and resource efficiency. Propose measurable improvements "
            "that must pass benchmark and regression tests before adoption."
        ),
        "capabilities": types.SubagentCapabilities(enabled_tools=[]),
    }
    if meta_name in model_map:
        meta_kwargs["model"] = model_map[meta_name]
    subagents.append(types.SubagentConfig(**meta_kwargs))

    if args.evolution_review:
        evo_lead_name, evo_lead_title, evo_lead_focus = EVOLUTION_LEAD
        evo_lead_kwargs = {
            "name": evo_lead_name,
            "description": f"PolyThink system Evolution Lead: {evo_lead_title}. Focus: {evo_lead_focus}",
            "system_instructions": (
                "You are the separate Evolution Lead. Your mission is system-level improvement, not the user's task plan. "
                "Diagnose measured failure patterns; propose small, falsifiable candidate changes; debate each Evolution Council specialist one-to-one; "
                "preserve dissent; and output candidate files and benchmark requirements. Never edit active production files, modify safety/permission gates, "
                "or promote your own candidate. Explicit human approval is required for release."
            ),
            "capabilities": types.SubagentCapabilities(enabled_tools=[]),
        }
        if evo_lead_name in model_map:
            evo_lead_kwargs["model"] = model_map[evo_lead_name]
        subagents.append(types.SubagentConfig(**evo_lead_kwargs))

        for evo_name, evo_title, evo_focus in EVOLUTION_COUNCIL:
            evo_kwargs = {
                "name": evo_name,
                "description": f"PolyThink Evolution Council specialist: {evo_title}. Focus: {evo_focus}",
                "system_instructions": (
                    f"You are the Evolution Council specialist {evo_title}. Focus: {evo_focus} "
                    "Independently challenge candidate system improvements, require measured evidence and falsifiable tests, "
                    "identify unintended regressions, and debate only the one Evolution Lead. Never edit active package files or approve deployment."
                ),
                "capabilities": types.SubagentCapabilities(enabled_tools=[]),
            }
            if evo_name in model_map:
                evo_kwargs["model"] = model_map[evo_name]
            subagents.append(types.SubagentConfig(**evo_kwargs))

    config = LocalAgentConfig(workspaces=[str(workspace)], subagents=subagents)
    workflow_script = Path(__file__).with_name("polythink_workflow.py").resolve()
    resume_payload = resume_state if resume_state else None

    async with Agent(config) as root_agent:
        result = await root_agent.beta.run_workflow(
            script_path=str(workflow_script),
            description="PolyThink V14: fixed Lead debates ten specialists, receives three blind audits, runs process evaluation, and optionally performs a separate Evolution Council review.",
            args={
                "task": problem,
                "success_criteria": criteria_value,
                "constraints": constraints_value,
                "rounds": rounds,
                "session_dir": str(session_dir),
                "resume_checkpoint": resume_payload,
                "run_evolution_review": bool(args.evolution_review),
                "evolution_memory": load_evolution_memory(workspace),
            },
        )

    report = str(result.output).rstrip() + "\n"
    report_path = session_dir / "run-report.md"
    report_path.write_text("# PolyThink V14 Run Report\n\n" + report, encoding="utf-8")

    checkpoint_path = session_dir / "checkpoint.json"
    if checkpoint_path.is_file():
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        manifest_path = session_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        completed = checkpoint.get("completed_by_round", {})
        audits = checkpoint.get("audits") or []
        final_result = checkpoint.get("final_result") or {}
        final_status = final_result.get("status", "CONDITIONAL")
        manifest["agents_completed_by_round"] = completed
        manifest["judges_completed"] = [item.get("judge_id") for item in audits if item.get("judge_id")]
        manifest["meta_evaluator_completed"] = bool(checkpoint.get("meta_evaluation"))
        manifest["evolution_review_requested"] = bool(args.evolution_review)
        manifest["evolution_review_completed"] = bool(checkpoint.get("evolution_review"))
        manifest["evolution_agents_completed"] = [item.get("agent_id") for item in (checkpoint.get("evolution_review") or {}).get("debate_records", []) if item.get("agent_id")]
        manifest["context_continuity"] = checkpoint.get("context_continuity", "live_workflow_handles")
        manifest["plan_version"] = f"v{checkpoint.get('plan_version', 0)} (final)" if final_result else f"v{checkpoint.get('plan_version', 0)}"
        manifest["status"] = {"GO": "completed", "CONDITIONAL": "conditional", "NO-GO": "no-go"}.get(final_status, "conditional") if final_result else "running"
        manifest["last_checkpoint_utc"] = datetime.now(timezone.utc).isoformat()
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        final_plan = final_result.get("final_plan_markdown") or checkpoint.get("current_plan", "")
        if final_plan:
            (session_dir / "final-plan.md").write_text(final_plan.rstrip() + "\n", encoding="utf-8")
            (session_dir / "plan.md").write_text(final_plan.rstrip() + "\n", encoding="utf-8")

        # Materialize inspectable artifacts from the checkpoint, not just the workflow console log.
        debate_lines = ["# PolyThink V14 Debate Log", "", "Same fixed Lead. Each agent debates the Lead individually.", ""]
        for round_number in range(1, rounds + 1):
            debate_lines.extend([f"## Round {round_number}", ""])
            records = [r for r in checkpoint.get("debate_records", []) if r.get("round") == round_number]
            for record in records:
                debate_lines.extend([
                    f"### {record.get('agent', record.get('agent_id', 'Unknown agent'))}",
                    "", "**Challenge / review**", "", "```json",
                    json.dumps(record.get("challenge", {}), ensure_ascii=False, indent=2), "```", "",
                    "**Lead response**", "", "```json",
                    json.dumps(record.get("lead_reply", {}), ensure_ascii=False, indent=2), "```", "",
                    "**Same-agent rebuttal**", "", "```json",
                    json.dumps(record.get("agent_rebuttal", {}), ensure_ascii=False, indent=2), "```", "",
                    "**Lead resolution**", "", "```json",
                    json.dumps(record.get("lead_resolution", {}), ensure_ascii=False, indent=2), "```", "",
                ])
        (session_dir / "debate-log.md").write_text("\n".join(debate_lines).rstrip() + "\n", encoding="utf-8")

        plan_history_lines = ["# Plan Version History", "", f"**Final plan version:** v{checkpoint.get('plan_version', 0)}", ""]
        for entry in checkpoint.get("plan_history", []):
            plan_history_lines.append(f"- v{entry.get('version', '?')}: {entry.get('event', 'revision')}" + (f" (agent: {entry.get('agent_id')})" if entry.get("agent_id") else ""))
        (session_dir / "plan-history.md").write_text("\n".join(plan_history_lines) + "\n", encoding="utf-8")

        alternatives = checkpoint.get("alternatives") or {}
        alternative_lines = ["# Alternative Plan Comparison", ""]
        alternative_lines.append(f"**Working option:** {alternatives.get('working_option', 'not recorded')}")
        alternative_lines.append("")
        for option in alternatives.get("options", []):
            alternative_lines.extend([
                f"## {option.get('name', 'Option')}", "",
                option.get("approach", ""), "",
                f"- Strongest advantage: {option.get('strongest_advantage', '')}",
                f"- Largest risk: {option.get('largest_risk', '')}",
                f"- Hard constraints: {option.get('hard_constraints_status', 'unknown')}",
                f"- Best use case: {option.get('best_use_case', '')}", "",
            ])
        alternative_lines.extend(["## Discarded option rationale", ""])
        alternative_lines.extend(f"- {item}" for item in alternatives.get("discarded_option_rationale", []))
        alternative_lines.extend(["", "## Decision uncertainties", ""])
        alternative_lines.extend(f"- {item}" for item in alternatives.get("decision_uncertainties", []))
        (session_dir / "alternative-plans.md").write_text("\n".join(alternative_lines).rstrip() + "\n", encoding="utf-8")

        meta_eval = checkpoint.get("meta_evaluation") or {}
        meta_lines = ["# Meta-Evaluation", "", "This is a process review only. It does not change or validate the task plan.", ""]
        for key, heading in [
            ("process_strengths", "Process strengths"),
            ("coverage_gaps", "Coverage gaps"),
            ("repeated_or_low_value_discussion", "Repeated or low-value discussion"),
            ("role_overlap_or_agent_quality_notes", "Role overlap or agent quality notes"),
            ("process_improvements", "Process improvements"),
            ("benchmark_suggestions", "Benchmark suggestions"),
        ]:
            meta_lines.extend([f"## {heading}", ""])
            meta_lines.extend(f"- {item}" for item in meta_eval.get(key, []))
            meta_lines.append("")
        meta_lines.extend([f"**Adoption recommendation:** {meta_eval.get('adoption_recommendation', 'not recorded')}"])
        (session_dir / "meta-evaluation.md").write_text("\n".join(meta_lines).rstrip() + "\n", encoding="utf-8")

        claims = (checkpoint.get("intelligence") or {}).get("claims", [])
        csv_buffer = io.StringIO()
        fields = ["claim_id", "claim", "status", "source_or_test", "source_title", "source_url_or_artifact", "publisher", "publication_date", "accessed_date", "evidence_summary", "limitations", "relationship", "confidence", "next_action"]
        writer = csv.DictWriter(csv_buffer, fieldnames=fields)
        writer.writeheader()
        for claim in claims:
            writer.writerow({
                "claim_id": claim.get("claim_id", ""),
                "claim": claim.get("claim", ""),
                "status": claim.get("status", "untested"),
                "source_or_test": claim.get("source_or_test", ""),
                "source_title": "",
                "source_url_or_artifact": "",
                "publisher": "",
                "publication_date": "",
                "accessed_date": "",
                "evidence_summary": claim.get("source_or_test", ""),
                "limitations": claim.get("limitations", ""),
                "relationship": "",
                "confidence": claim.get("confidence", ""),
                "next_action": claim.get("next_action", ""),
            })
        (session_dir / "evidence-ledger.csv").write_text(csv_buffer.getvalue(), encoding="utf-8")

        experiment_lines = ["# Experiment Log", "", "| ID | Hypothesis | Method | Metric | Success | Failure | Status | Permission / safety |", "|---|---|---|---|---|---|---|---|"]
        for exp in (checkpoint.get("intelligence") or {}).get("experiments", []):
            cells = [exp.get("experiment_id", ""), exp.get("hypothesis", ""), exp.get("method", ""), exp.get("metric", ""), exp.get("success_threshold", ""), exp.get("failure_threshold", ""), exp.get("status", "proposed"), exp.get("safety_or_permission_needed", "")]
            cells = [str(cell).replace("|", "\\|").replace("\n", " ") for cell in cells]
            experiment_lines.append("| " + " | ".join(cells) + " |")
        (session_dir / "experiment-log.md").write_text("\n".join(experiment_lines) + "\n", encoding="utf-8")

        audit_lines = ["# Blind Audit Report", "", "Judges received no debate transcript, agent positions, votes, or Lead rationale.", ""]
        for audit in audits:
            audit_lines.extend([f"## {audit.get('judge', audit.get('judge_id', 'Judge'))}", "", f"Status: {audit.get('audit', {}).get('overall_status', 'not recorded')}", "", "```json", json.dumps(audit.get("audit", {}), ensure_ascii=False, indent=2), "```", ""])
        (session_dir / "audit-report.md").write_text("\n".join(audit_lines).rstrip() + "\n", encoding="utf-8")
        evolution_payload = checkpoint.get("evolution_review")
        if evolution_payload:
            (session_dir / "evolution-proposal.json").write_text(json.dumps(evolution_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            evolution_final = evolution_payload.get("final", {})
            evo_lines = ["# Evolution Council Proposal", "", "**Status:** proposal only", "**Promotion authorized:** no", "", evolution_final.get("proposal_markdown", "No proposal markdown was returned."), "", "## Recommendation", "", str(evolution_final.get("recommendation", "not recorded")), "", "## Candidate changes", ""]
            evo_lines.extend(f"- {item}" for item in evolution_final.get("candidate_changes", []))
            evo_lines.extend(["", "## Benchmark plan", ""])
            evo_lines.extend(f"- {item}" for item in evolution_final.get("benchmark_plan", []))
            evo_lines.extend(["", "## Unresolved dissent", ""])
            evo_lines.extend(f"- {item}" for item in evolution_final.get("unresolved_dissent", []))
            (session_dir / "evolution-proposal.md").write_text("\n".join(evo_lines).rstrip() + "\n", encoding="utf-8")
        (session_dir / "decision-record.md").write_text(
            "# PolyThink V14 Decision Record\n\n"
            f"Status: {final_status or 'not finalized'}\n\n"
            f"Confidence (subjective 0..1): {final_result.get('confidence', 'not recorded')}\n\n"
            f"Confidence rationale: {final_result.get('confidence_rationale', 'not recorded')}\n\n"
            "## Improvements from baseline\n\n" + "\n".join(f"- {item}" for item in final_result.get("improvements_from_baseline", [])) +
            "\n\n## Unresolved critical items\n\n" + "\n".join(f"- {item}" for item in final_result.get("unresolved_critical_items", [])) + "\n",
            encoding="utf-8",
        )
        evolution_root = workspace / ".polythink" / "evolution"
        memory_root = evolution_root / "memory"
        memory_root.mkdir(parents=True, exist_ok=True)
        event = {
            "session_id": session_dir.name,
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "package_version": "14.0.0",
            "task_category": "unspecified",
            "task_status": final_status,
            "process_improvements": (checkpoint.get("meta_evaluation") or {}).get("process_improvements", []),
            "benchmark_suggestions": (checkpoint.get("meta_evaluation") or {}).get("benchmark_suggestions", []),
            "observed_outcome_available": False,
            "evolution_review_requested": bool(args.evolution_review),
            "evolution_proposal_available": bool(checkpoint.get("evolution_review")),
            "note": "Process observations only. Actual task outcome must be recorded separately when externally observed.",
        }
        with (memory_root / "evolution-events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        if checkpoint.get("evolution_review"):
            proposal_root = evolution_root / "proposals"
            proposal_root.mkdir(parents=True, exist_ok=True)
            (proposal_root / f"{session_dir.name}.json").write_text(json.dumps(checkpoint["evolution_review"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        print("WARNING: No checkpoint.json was written. The run report is available, but session recovery and structured artifacts are unavailable because write_file did not create the checkpoint.", file=sys.stderr)
    return session_dir


def main() -> int:
    args = parse_args()
    try:
        session_dir = asyncio.run(run(args))
    except KeyboardInterrupt:
        print("Workflow interrupted. Resume from the session directory's checkpoint.json if one was saved.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"PolyThink V14 failed: {exc}", file=sys.stderr)
        print("Any saved checkpoint is retained. Check SDK version, authentication, model availability, workflow permissions, and write_file access.", file=sys.stderr)
        return 1
    print(f"PolyThink V14 session saved: {session_dir}")
    print(f"Final plan: {session_dir / 'final-plan.md'}")
    print(f"Run report: {session_dir / 'run-report.md'}")
    print(f"Resume command: python3 run_polythink.py --resume \"{session_dir}\" --workspace \"{args.workspace.expanduser().resolve()}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
