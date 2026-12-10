"""PolyThink V14 Antigravity workflow.

Runs under the Antigravity SDK workflow runtime. The runtime injects:
args, phase, log, agent, parallel, call_tool, ToolError.

The Lead is one reusable handle. Ten specialists challenge that same Lead,
individually and sequentially. Three separate fresh Judge handles perform a
blind final audit. A separate Meta-Evaluator reviews process quality only after
the Lead finalizes. Checkpoints are written after every completed exchange.
"""

import json

AGENTS = [
    ("pt-systems-architect", "Agent 1 — Systems Architect", "architecture, dependencies, interfaces, scalability, sequencing, and maintainability"),
    ("pt-research-evidence", "Agent 2 — Research & Evidence Analyst", "source quality, factual accuracy, current research, and evidence traceability"),
    ("pt-domain-specialist", "Agent 3 — Domain Specialist", "the most relevant specialist domain, standards, mechanisms, and technical constraints"),
    ("pt-quantitative-analyst", "Agent 4 — Quantitative Analyst", "mathematics, statistics, costs, sensitivity, forecasts, and quantified trade-offs"),
    ("pt-user-operator", "Agent 5 — User & Operator Advocate", "real-world usability, user needs, adoption, operational friction, and maintenance"),
    ("pt-red-team", "Agent 6 — Red Team Adversary", "premortems, edge cases, abuse cases, security thinking, and failure pathways"),
    ("pt-contrarian", "Agent 7 — Contrarian Strategist", "first principles, strong alternatives, hidden assumptions, and counterfactuals"),
    ("pt-experiment-designer", "Agent 8 — Experiment Designer", "falsifiable hypotheses, experiments, prototypes, simulations, and validation"),
    ("pt-risk-auditor", "Agent 9 — Risk & Safety Auditor", "safety, legal/compliance exposure, privacy, reversibility, and governance"),
    ("pt-simplicity-optimizer", "Agent 10 — Simplicity & Optimization Specialist", "simplicity, lifecycle efficiency, maintainability, and removal of unnecessary complexity"),
]

JUDGES = [
    ("pt-judge-logic", "Judge Alpha — Logic & Feasibility Auditor", "logic, internal consistency, completeness, feasibility, dependencies, and implementation gaps"),
    ("pt-judge-evidence", "Judge Beta — Evidence & Accuracy Auditor", "factual accuracy, source quality, unsupported claims, calculations, freshness, and uncertainty"),
    ("pt-judge-risk", "Judge Gamma — Adversarial Risk Auditor", "critical failure modes, safety, security, reversibility, external effects, and hidden risks"),
]
META_EVALUATOR = ("pt-meta-evaluator", "Meta-Evaluator — Process Quality Reviewer", "coverage, debate quality, repetition, useful evidence, agent role overlap, cost/latency, and process improvements")
EVOLUTION_LEAD = ("pt-evolution-lead", "Evolution Lead", "measured root-cause analysis and candidate system changes")
EVOLUTION_COUNCIL = [
    ("pt-evo-reasoning-optimizer", "Reasoning Optimizer", "reasoning decomposition, search, anchoring, and debate efficiency"),
    ("pt-evo-memory-engineer", "Memory Engineer", "memory provenance, retrieval, freshness, data quality, privacy, and learning"),
    ("pt-evo-prompt-architect", "Prompt Architect", "agent prompts, role boundaries, output schemas, and instruction consistency"),
    ("pt-evo-benchmark-specialist", "Benchmark Specialist", "paired evaluation, holdout design, scoring consistency, sample adequacy, and leakage"),
    ("pt-evo-model-researcher", "Model Researcher", "task-specific model quality, diversity, routing, availability, latency, and cost"),
    ("pt-evo-architecture-optimizer", "Architecture Optimizer", "runtime orchestration, state, concurrency, interfaces, and idempotency"),
    ("pt-evo-performance-analyst", "Performance Analyst", "domain-specific contribution quality, calibration, cost, and latency"),
    ("pt-evo-adversarial-reviewer", "Adversarial Reviewer", "reward hacking, benchmark overfit, permission escalation, unsafe regressions, and failure cases"),
    ("pt-evo-reliability-engineer", "Reliability Engineer", "checkpointing, recovery, retries, migrations, observability, and rollback"),
    ("pt-evo-independent-evaluator", "Independent Evaluator", "independent root-cause analysis, confounders, and evidentiary sufficiency"),
]

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "plan_markdown": {"type": "string"},
        "key_assumptions": {"type": "array", "items": {"type": "string"}},
        "open_questions": {"type": "array", "items": {"type": "string"}},
        "known_risks": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "confidence_basis": {"type": "string"},
    },
    "required": ["plan_markdown", "key_assumptions", "open_questions", "known_risks", "confidence", "confidence_basis"],
    "additionalProperties": False,
}

INDEPENDENT_SCHEMA = {
    "type": "object",
    "properties": {
        "independent_approach": {"type": "string"},
        "best_alternative": {"type": "string"},
        "high_value_improvements": {"type": "array", "items": {"type": "string"}},
        "hidden_assumptions": {"type": "array", "items": {"type": "string"}},
        "failure_modes": {"type": "array", "items": {"type": "string"}},
        "recommended_specialist_gaps": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["independent_approach", "best_alternative", "high_value_improvements", "hidden_assumptions", "failure_modes", "recommended_specialist_gaps", "confidence"],
    "additionalProperties": False,
}

ALTERNATIVES_SCHEMA = {
    "type": "object",
    "properties": {
        "options": {
            "type": "array",
            "minItems": 2,
            "maxItems": 4,
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "approach": {"type": "string"},
                    "strongest_advantage": {"type": "string"},
                    "largest_risk": {"type": "string"},
                    "hard_constraints_status": {"type": "string", "enum": ["pass", "unknown", "fail"]},
                    "best_use_case": {"type": "string"},
                    "criterion_assessments": {
                        "type": "array",
                        "minItems": 7,
                        "maxItems": 7,
                        "items": {
                            "type": "object",
                            "properties": {
                                "criterion": {"type": "string", "enum": ["goal_fit", "evidence_quality", "feasibility", "risk_control", "cost_time_efficiency", "robustness", "simplicity"]},
                                "rating": {"type": "string", "enum": ["high", "medium", "low", "unknown"]},
                                "basis": {"type": "string"},
                            },
                            "required": ["criterion", "rating", "basis"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["name", "approach", "strongest_advantage", "largest_risk", "hard_constraints_status", "best_use_case", "criterion_assessments"],
                "additionalProperties": False,
            },
        },
        "working_option": {"type": "string"},
        "working_plan_markdown": {"type": "string"},
        "discarded_option_rationale": {"type": "array", "items": {"type": "string"}},
        "decision_uncertainties": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["options", "working_option", "working_plan_markdown", "discarded_option_rationale", "decision_uncertainties"],
    "additionalProperties": False,
}

CHALLENGE_SCHEMA = {
    "type": "object",
    "properties": {
        "position": {"type": "string", "enum": ["challenge", "support_with_changes", "support"]},
        "target": {"type": "string"},
        "strongest_argument": {"type": "string"},
        "supporting_evidence_or_reasoning": {"type": "string"},
        "proposed_improvement": {"type": "string"},
        "tradeoffs_and_new_risks": {"type": "string"},
        "falsifier": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["position", "target", "strongest_argument", "supporting_evidence_or_reasoning", "proposed_improvement", "tradeoffs_and_new_risks", "falsifier", "confidence"],
    "additionalProperties": False,
}

LEAD_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "steelman": {"type": "string"},
        "point_by_point_response": {"type": "array", "items": {"type": "string"}},
        "disposition": {"type": "string", "enum": ["accepted", "rejected", "partially_accepted", "deferred"]},
        "reason_for_disposition": {"type": "string"},
        "plan_markdown": {"type": "string"},
        "changes_made": {"type": "array", "items": {"type": "string"}},
        "remaining_uncertainties": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["steelman", "point_by_point_response", "disposition", "reason_for_disposition", "plan_markdown", "changes_made", "remaining_uncertainties", "confidence"],
    "additionalProperties": False,
}

REBUTTAL_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["resolved", "partially_resolved", "not_resolved", "new_regression"]},
        "assessment_of_lead_response": {"type": "string"},
        "remaining_objections": {"type": "array", "items": {"type": "string"}},
        "best_next_correction": {"type": "string"},
        "what_would_change_my_mind": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["status", "assessment_of_lead_response", "remaining_objections", "best_next_correction", "what_would_change_my_mind", "confidence"],
    "additionalProperties": False,
}

INTELLIGENCE_SCHEMA = {
    "type": "object",
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim_id": {"type": "string"},
                    "claim": {"type": "string"},
                    "status": {"type": "string", "enum": ["verified", "supported", "assumption", "disputed", "untested", "falsified"]},
                    "source_or_test": {"type": "string"},
                    "limitations": {"type": "string"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "next_action": {"type": "string"},
                },
                "required": ["claim_id", "claim", "status", "source_or_test", "limitations", "confidence", "next_action"],
                "additionalProperties": False,
            },
        },
        "experiments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "experiment_id": {"type": "string"},
                    "hypothesis": {"type": "string"},
                    "method": {"type": "string"},
                    "metric": {"type": "string"},
                    "success_threshold": {"type": "string"},
                    "failure_threshold": {"type": "string"},
                    "status": {"type": "string", "enum": ["proposed", "not_run", "executed", "passed", "failed", "inconclusive"]},
                    "safety_or_permission_needed": {"type": "string"},
                },
                "required": ["experiment_id", "hypothesis", "method", "metric", "success_threshold", "failure_threshold", "status", "safety_or_permission_needed"],
                "additionalProperties": False,
            },
        },
        "important_disagreements": {"type": "array", "items": {"type": "string"}},
        "evidence_gaps": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["claims", "experiments", "important_disagreements", "evidence_gaps"],
    "additionalProperties": False,
}

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "critical_blockers": {"type": "array", "items": {"type": "string"}},
        "material_weaknesses": {"type": "array", "items": {"type": "string"}},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
        "validation_gaps": {"type": "array", "items": {"type": "string"}},
        "hidden_assumptions": {"type": "array", "items": {"type": "string"}},
        "recommended_corrections": {"type": "array", "items": {"type": "string"}},
        "overall_status": {"type": "string", "enum": ["pass", "conditional", "fail"]},
    },
    "required": ["critical_blockers", "material_weaknesses", "unsupported_claims", "validation_gaps", "hidden_assumptions", "recommended_corrections", "overall_status"],
    "additionalProperties": False,
}

META_SCHEMA = {
    "type": "object",
    "properties": {
        "process_strengths": {"type": "array", "items": {"type": "string"}},
        "coverage_gaps": {"type": "array", "items": {"type": "string"}},
        "repeated_or_low_value_discussion": {"type": "array", "items": {"type": "string"}},
        "role_overlap_or_agent_quality_notes": {"type": "array", "items": {"type": "string"}},
        "process_improvements": {"type": "array", "items": {"type": "string"}},
        "benchmark_suggestions": {"type": "array", "items": {"type": "string"}},
        "adoption_recommendation": {"type": "string", "enum": ["keep_current", "test_proposal", "reject_proposal"]},
    },
    "required": ["process_strengths", "coverage_gaps", "repeated_or_low_value_discussion", "role_overlap_or_agent_quality_notes", "process_improvements", "benchmark_suggestions", "adoption_recommendation"],
    "additionalProperties": False,
}

EVOLUTION_DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "diagnosis_summary": {"type": "string"},
        "evidence_gaps": {"type": "array", "items": {"type": "string"}},
        "failure_patterns": {"type": "array", "items": {"type": "string"}},
        "competing_root_causes": {"type": "array", "items": {"type": "string"}},
        "candidate_changes": {
            "type": "array", "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "proposal_id": {"type": "string"},
                    "title": {"type": "string"},
                    "root_cause_hypothesis": {"type": "string"},
                    "target_files": {"type": "array", "items": {"type": "string"}},
                    "proposed_change": {"type": "string"},
                    "expected_benefit": {"type": "string"},
                    "affected_domains": {"type": "array", "items": {"type": "string"}},
                    "risks_and_regressions": {"type": "array", "items": {"type": "string"}},
                    "acceptance_criteria": {"type": "array", "items": {"type": "string"}},
                    "core_tests": {"type": "array", "items": {"type": "string"}},
                    "holdout_tests": {"type": "array", "items": {"type": "string"}},
                    "regression_tests": {"type": "array", "items": {"type": "string"}},
                    "rollback_plan": {"type": "string"},
                },
                "required": ["proposal_id", "title", "root_cause_hypothesis", "target_files", "proposed_change", "expected_benefit", "affected_domains", "risks_and_regressions", "acceptance_criteria", "core_tests", "holdout_tests", "regression_tests", "rollback_plan"],
                "additionalProperties": False,
            },
        },
        "recommendation": {"type": "string", "enum": ["test_candidate", "needs_more_evidence", "keep_current"]},
    },
    "required": ["diagnosis_summary", "evidence_gaps", "failure_patterns", "competing_root_causes", "candidate_changes", "recommendation"],
    "additionalProperties": False,
}

EVOLUTION_REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "position": {"type": "string", "enum": ["challenge", "support_with_changes", "support"]},
        "target": {"type": "string"},
        "strongest_argument": {"type": "string"},
        "evidence_or_reasoning": {"type": "string"},
        "proposed_improvement": {"type": "string"},
        "regression_risk": {"type": "string"},
        "falsifier": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["position", "target", "strongest_argument", "evidence_or_reasoning", "proposed_improvement", "regression_risk", "falsifier", "confidence"],
    "additionalProperties": False,
}

EVOLUTION_LEAD_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "steelman": {"type": "string"},
        "point_by_point_response": {"type": "array", "items": {"type": "string"}},
        "disposition": {"type": "string", "enum": ["accepted", "rejected", "partially_accepted", "deferred"]},
        "reason_for_disposition": {"type": "string"},
        "updated_proposal_markdown": {"type": "string"},
        "changes_made": {"type": "array", "items": {"type": "string"}},
        "remaining_uncertainties": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["steelman", "point_by_point_response", "disposition", "reason_for_disposition", "updated_proposal_markdown", "changes_made", "remaining_uncertainties"],
    "additionalProperties": False,
}

EVOLUTION_REBUTTAL_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["resolved", "partially_resolved", "not_resolved", "new_regression"]},
        "assessment_of_lead_response": {"type": "string"},
        "remaining_objections": {"type": "array", "items": {"type": "string"}},
        "best_next_correction": {"type": "string"},
        "what_would_change_my_mind": {"type": "string"},
    },
    "required": ["status", "assessment_of_lead_response", "remaining_objections", "best_next_correction", "what_would_change_my_mind"],
    "additionalProperties": False,
}

EVOLUTION_FINAL_SCHEMA = {
    "type": "object",
    "properties": {
        "proposal_markdown": {"type": "string"},
        "candidate_changes": {"type": "array", "items": {"type": "string"}},
        "benchmark_plan": {"type": "array", "items": {"type": "string"}},
        "unresolved_dissent": {"type": "array", "items": {"type": "string"}},
        "recommendation": {"type": "string", "enum": ["test_candidate", "needs_more_evidence", "keep_current"]},
        "promotion_authorized": {"type": "boolean"},
    },
    "required": ["proposal_markdown", "candidate_changes", "benchmark_plan", "unresolved_dissent", "recommendation", "promotion_authorized"],
    "additionalProperties": False,
}

FINAL_SCHEMA = {
    "type": "object",
    "properties": {
        "final_plan_markdown": {"type": "string"},
        "status": {"type": "string", "enum": ["GO", "CONDITIONAL", "NO-GO"]},
        "unresolved_critical_items": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "confidence_rationale": {"type": "string"},
        "improvements_from_baseline": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["final_plan_markdown", "status", "unresolved_critical_items", "confidence", "confidence_rationale", "improvements_from_baseline"],
    "additionalProperties": False,
}


def compact(value, max_chars=12000):
    text = json.dumps(value, ensure_ascii=False, indent=2)
    return text if len(text) <= max_chars else text[:max_chars] + "\n[truncated for context]"


task = str(args.get("task", "")).strip()
if not task:
    raise ValueError("Missing required workflow argument: task")
success_criteria = args.get("success_criteria", "Infer measurable criteria and state assumptions.")
constraints = args.get("constraints", "No additional constraints supplied. Label assumptions.")
rounds = max(1, min(3, int(args.get("rounds", 2))))
session_dir = str(args.get("session_dir", "")).strip()
resume_checkpoint = args.get("resume_checkpoint") or None
run_evolution_review = bool(args.get("run_evolution_review", False))
evolution_memory = args.get("evolution_memory", {}) or {}
evolution_review = None
peer_records = (resume_checkpoint or {}).get("peer_records", []) or []
peer_summary = (resume_checkpoint or {}).get("peer_summary")
peer_pairs = (resume_checkpoint or {}).get("peer_pairs", []) or []
peer_stage_complete = bool((resume_checkpoint or {}).get("peer_stage_complete", False))

checkpoint_state = {"disabled": False}

def make_state(status, round_number, current_plan, independent_results, debate_records,
               latest_round_records, completed_by_round, intelligence=None, audits=None,
               final_result=None):
    return {
        "schema_version": "2.0",
        "status": status,
        "task": task,
        "success_criteria": success_criteria,
        "constraints": constraints,
        "rounds_planned": rounds,
        "round_number": round_number,
        "current_plan": current_plan,
        "plan_version": plan_version,
        "plan_history": plan_history,
        "independent_results": independent_results,
        "debate_records": debate_records,
        "latest_round_records": latest_round_records,
        "completed_by_round": completed_by_round,
        "alternatives": alternatives,
        "intelligence": intelligence,
        "audits": audits,
        "final_result": final_result,
        "meta_evaluation": meta_evaluation,
        "evolution_review": evolution_review,
        "peer_pairs": peer_pairs,
        "peer_records": peer_records,
        "peer_summary": peer_summary,
        "peer_stage_complete": peer_stage_complete,
        "context_continuity": "reconstructed_from_checkpoint" if resume_checkpoint else "live_workflow_handles",
    }


async def save_checkpoint(state, label):
    if not session_dir or checkpoint_state["disabled"]:
        return
    path = session_dir.rstrip("/") + "/checkpoint.json"
    try:
        await call_tool("write_file", Path=path, Content=json.dumps(state, ensure_ascii=False, indent=2), Overwrite=True)
        log("Checkpoint saved: " + label)
    except ToolError as err:
        checkpoint_state["disabled"] = True
        log("WARNING: checkpoint write unavailable; continuing without disk recovery. " + str(err))


async def save_artifact(filename, content):
    if not session_dir:
        return
    path = session_dir.rstrip("/") + "/" + filename
    try:
        await call_tool("write_file", Path=path, Content=content, Overwrite=True)
    except ToolError as err:
        log("WARNING: could not write " + filename + ": " + str(err))


phase("Initialize persistent agents")
log("Creating one persistent Lead, ten persistent specialists, three fresh blind judges, and one process-only Meta-Evaluator.")
lead = agent(
    "You are the one fixed Lead Thinker for this entire task. Own one evolving plan and the final decision. "
    "Do not hand off your identity or final authority. Steelman every objection, answer point by point, record a disposition, "
    "and revise the same plan only when warranted. Never force consensus or claim evidence/tests that were not checked. "
    "Your confidence value is subjective 0..1 and must not be represented as a calibrated probability forecast.",
    role="Lead Thinker",
    type_name="self",
)

specialists = []
for agent_name, role_label, focus in AGENTS:
    specialists.append(agent(
        f"You are {role_label}. Permanent specialist focus: {focus}. You debate only the one persistent Lead Thinker. "
        "Do not debate other specialists by default. Be specific, evidence-aware, falsifiable, and willing to change your mind. "
        "Never edit the Lead's plan directly. Your handle persists during this workflow run.",
        role=role_label,
        type_name=agent_name,
    ))

judges = []
for judge_name, judge_label, focus in JUDGES:
    judges.append(agent(
        f"You are {judge_label}. You are a fresh independent auditor. Your focus is {focus}. "
        "You have not participated in the debate and must not infer or invent debate history. "
        "Audit only the supplied task, success criteria, constraints, evidence ledger, experiment log, and candidate plan. "
        "Do not reward consensus or polished writing. Identify material blockers, unsupported claims, missing tests, and actionable corrections. "
        "Do not change the candidate plan yourself.",
        role=judge_label,
        type_name=judge_name,
    ))

meta_evaluator = agent(
    "You are the PolyThink Meta-Evaluator. You are not a task-plan judge and must not change the final decision. "
    "Review the quality of the reasoning process itself: role coverage, argument quality, repetition, evidence use, "
    "Lead treatment of dissent, completeness of rebuttal cycles, resource efficiency, and measurable process improvements. "
    "Treat proposed changes as hypotheses that must pass benchmark and regression tests before adoption.",
    role=META_EVALUATOR[1],
    type_name=META_EVALUATOR[0],
)

evolution_lead = None
evolution_agents = []
if run_evolution_review:
    evolution_lead = agent(
        "You are the separate Evolution Lead. You improve the PolyThink system, not the user's task plan. "
        "Diagnose evidence-backed failure patterns; keep changes minimal and falsifiable; debate each Evolution Council specialist one-to-one; "
        "preserve dissent; and produce a candidate proposal only. Never edit active production files, change safety or permission rules, "
        "or promote your own candidate. Human approval is required for promotion.",
        role=EVOLUTION_LEAD[1],
        type_name=EVOLUTION_LEAD[0],
    )
    for evo_name, evo_label, evo_focus in EVOLUTION_COUNCIL:
        evolution_agents.append(agent(
            f"You are {evo_label} on the Evolution Council. Focus: {evo_focus}. "
            "Independently challenge the system-improvement proposal, require measurable evidence, identify regressions, "
            "and debate only the one Evolution Lead. Never edit active package files or approve deployment.",
            role=evo_label,
            type_name=evo_name,
        ))

# Restore state when resuming. Agent conversations are new; context is explicitly reconstructed.
alternatives = {}
meta_evaluation = None
plan_version = 0
plan_history = []
if resume_checkpoint:
    current_plan = str(resume_checkpoint.get("current_plan", ""))
    if not current_plan:
        raise ValueError("Resume checkpoint has no current_plan")
    independent_results = resume_checkpoint.get("independent_results", {}) or {}
    debate_records = resume_checkpoint.get("debate_records", []) or []
    latest_round_records = resume_checkpoint.get("latest_round_records", []) or []
    completed_by_round = resume_checkpoint.get("completed_by_round", {}) or {}
    alternatives = resume_checkpoint.get("alternatives", {}) or {}
    meta_evaluation = resume_checkpoint.get("meta_evaluation")
    evolution_review = resume_checkpoint.get("evolution_review")
    plan_version = int(resume_checkpoint.get("plan_version", 0))
    plan_history = resume_checkpoint.get("plan_history", []) or []
    if not plan_history:
        plan_history = [{"version": plan_version, "event": "Resume baseline", "agent_id": None}]
    start_round = int(resume_checkpoint.get("round_number", 1))
    if start_round > rounds:
        start_round = rounds
    await lead(
        "RESUME CONTEXT — this is a new runtime process, so prior conversation handles do not persist. "
        "Reconstruct continuity from this saved checkpoint. You remain the one Lead for this resumed run. "
        "Treat the following current plan as authoritative and continue from it. Do not claim exact restoration of old hidden context.\n\n"
        + compact({"task": task, "current_plan": current_plan, "debate_records": debate_records[-20:]}, 16000),
        schema={"type": "object", "properties": {"acknowledged": {"type": "boolean"}, "continuity_note": {"type": "string"}}, "required": ["acknowledged", "continuity_note"], "additionalProperties": False},
    )
    log("Resuming from saved checkpoint. Conversation continuity is reconstructed from recorded artifacts.")
else:
    start_round = 1
    independent_results = {}
    debate_records = []
    latest_round_records = []
    completed_by_round = {}
    phase("Lead creates Plan v0")
    baseline = await lead(
        "USER TASK:\n" + task + "\n\nSUCCESS CRITERIA:\n" + str(success_criteria) +
        "\n\nCONSTRAINTS:\n" + str(constraints) +
        "\n\nCreate Plan v0 independently before seeing specialist opinions. Include measurable success criteria, ordered steps, "
        "assumptions, evidence vs hypotheses, risks, trade-offs, dependencies, validation, open questions, and confidence rationale. "
        "Do not present unknowns as facts. Confidence must be 0..1 and is subjective, not a calibrated event forecast.",
        schema=PLAN_SCHEMA,
    )
    current_plan = baseline["plan_markdown"]
    plan_version = 0
    plan_history = [{"version": 0, "event": "Lead created Plan v0", "agent_id": None}]
    latest_round_records = []
    log("Plan v0 created by the fixed Lead.")
    await save_checkpoint(make_state("running", 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), "baseline")

if not independent_results:
    phase("Independent specialist thinking")
    independent_prompt = (
        "Original user task:\n" + task + "\n\nSuccess criteria:\n" + str(success_criteria) +
        "\n\nConstraints:\n" + str(constraints) +
        "\n\nDo NOT ask for or infer the Lead's plan. Independently create your own approach, best alternative, high-value improvements, "
        "hidden assumptions, failure modes, and any specialist knowledge gap that may justify one additional specialist. "
        "The purpose is to reduce anchoring before seeing the Lead's proposal. Confidence is subjective 0..1, not a calibrated probability."
    )
    independent_list = await parallel(specialists, lambda handle: handle(independent_prompt, schema=INDEPENDENT_SCHEMA))
    independent_results = {spec[0]: result for spec, result in zip(AGENTS, independent_list)}
    for _, role_label, _ in AGENTS:
        log("Independent position received from " + role_label + ".")
    await save_checkpoint(make_state("running", 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), "independent-thinking")
else:
    log("Loaded independent specialist assessments from checkpoint.")

# Select at most two useful pairs after independent thinking. Pair agents by
# meaningful disagreement or complementary coverage; do not create an all-to-all debate.
if not peer_stage_complete:
    phase("Bounded specialist cross-challenge")
    pair_selection = {"pairs": peer_pairs}
    if not peer_pairs:
        pair_selection = await lead(
        "You are the fixed Lead. Review the independent assessments and select zero, one, or two pairs for a bounded peer challenge. "
        "Choose only pairs with a material disagreement or complementary expertise likely to change the plan. Do not select an agent twice. "
        "If no pairing has clear value, return no pairs and explain why. The specialists must not see Plan v0 in this phase.\n\n"
        "Task:\n" + task + "\n\nAssessments:\n" + compact(independent_results, 16000),
        schema={"type":"object","properties":{"pairs":{"type":"array","maxItems":2,"items":{"type":"object","properties":{"agent_a":{"type":"string","enum":[a[0] for a in AGENTS]},"agent_b":{"type":"string","enum":[a[0] for a in AGENTS]},"rationale":{"type":"string"}},"required":["agent_a","agent_b","rationale"],"additionalProperties":False}},"omission_reason":{"type":"string"}},"required":["pairs","omission_reason"],"additionalProperties":False},
        )
    pairs = pair_selection["pairs"]
    peer_pairs = pairs
    seen = set()
    for p in pairs:
        if any(r.get("agent_a") == p["agent_a"] and r.get("agent_b") == p["agent_b"] for r in peer_records):
            continue
        if p["agent_a"] == p["agent_b"] or p["agent_a"] in seen or p["agent_b"] in seen:
            raise ValueError("Peer pairs must use distinct specialists")
        seen.update((p["agent_a"],p["agent_b"]))
        a_handle = next(h for spec,h in zip(AGENTS,specialists) if spec[0] == p["agent_a"])
        b_handle = next(h for spec,h in zip(AGENTS,specialists) if spec[0] == p["agent_b"])
        a_assessment, b_assessment = independent_results[p["agent_a"]], independent_results[p["agent_b"]]
        peer_schema = {"type":"object","properties":{"position":{"type":"string","enum":["revise","maintain","uncertain"]},"reasoning":{"type":"string"},"evidence_or_falsifier":{"type":"string"},"remaining_disagreement":{"type":"string"}},"required":["position","reasoning","evidence_or_falsifier","remaining_disagreement"],"additionalProperties":False}
        a_challenge = await a_handle("Bounded peer challenge. Do not see or infer the Lead's plan. Review only the original task and the other specialist's independent assessment. Identify one concrete disagreement or overlooked issue, supporting reasoning, and what could falsify it.\n\nTask: " + task + "\nOther assessment:\n" + compact(b_assessment), schema=peer_schema)
        b_response = await b_handle("Respond once to this specialist's specific challenge. Reconsider your independent position, address evidence and trade-offs, and state remaining uncertainty. Do not defer to authority or force consensus.\n\nTask: " + task + "\nYour assessment:\n" + compact(b_assessment) + "\nChallenge:\n" + compact(a_challenge), schema=peer_schema)
        a_response = await a_handle("Respond once to the peer's reply. State what you revise, maintain, or leave unresolved, with reasons. No further debate.\n\nYour assessment:\n" + compact(a_assessment) + "\nPeer response:\n" + compact(b_response), schema=peer_schema)
        peer_records.append({**p,"challenge":a_challenge,"peer_response":b_response,"final_response":a_response})
        await save_checkpoint(make_state("running", 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), "peer-cross-challenge-pair")
    peer_stage_complete = True
    await save_checkpoint(make_state("running", 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), "peer-cross-challenge")
    peer_summary = await lead("Summarize these bounded peer exchanges as advisory evidence. Do not treat agreement as proof or change the plan without reasons. Preserve unresolved disagreement and use useful points during alternative-plan comparison.\n\n" + compact(peer_records), schema={"type":"object","properties":{"summary":{"type":"string"},"plan_adjustment":{"type":"string"},"unresolved_disagreement":{"type":"array","items":{"type":"string"}}},"required":["summary","plan_adjustment","unresolved_disagreement"],"additionalProperties":False})

if not alternatives:
    phase("Alternative plan competition")
    alternatives = await lead(
        "You are the same Lead. Before sequential debate begins, compare the baseline plan with genuinely distinct approaches suggested by the ten independent specialists. "
        "Create 2 to 4 coherent options, including the baseline where still viable. Compare them against the same success criteria and hard constraints. "
        "For each option, assess the same seven criteria: goal_fit, evidence_quality, feasibility, risk_control, cost_time_efficiency, robustness, simplicity. Rate each high/medium/low/unknown and explain the basis; do not invent precise numeric scores. "
        "Also state its main advantage, largest risk, hard-constraint status (pass/unknown/fail), and best use case. "
        "Select one working approach or a reasoned hybrid for the debates. Do not decide by majority vote. Preserve why the other options were not selected and what evidence could change the choice. "
        "Return a complete revised working plan.\n\nTask:\n" + task +
        "\n\nSuccess criteria:\n" + str(success_criteria) +
        "\n\nConstraints:\n" + str(constraints) +
        "\n\nPlan v0:\n" + current_plan +
        "\n\nIndependent specialist positions:\n" + compact(independent_results, 16000) + "\n\nBounded peer challenges:\n" + compact({"records": peer_records, "synthesis": peer_summary}),
        schema=ALTERNATIVES_SCHEMA,
    )
    previous_plan = current_plan
    current_plan = alternatives["working_plan_markdown"]
    if current_plan != previous_plan:
        plan_version += 1
        plan_history.append({"version": plan_version, "event": "Alternative-plan competition selected " + alternatives["working_option"], "agent_id": None})
    log("Compared alternative plans and selected a working option for the Lead-versus-agent debates: " + alternatives["working_option"])
    await save_checkpoint(make_state("running", 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), "alternative-plan-competition")
else:
    log("Loaded alternative-plan comparison from checkpoint.")

for round_number in range(start_round, rounds + 1):
    if round_number == 1:
        phase("Round 1 — one-to-one Lead versus specialist debates")
    else:
        phase(f"Round {round_number} — same agents re-challenge the revised plan")

    completed_ids = set(completed_by_round.get(str(round_number), []))
    this_round_records = [r for r in debate_records if r.get("round") == round_number]

    for index, ((agent_name, role_label, focus), handle) in enumerate(zip(AGENTS, specialists), 1):
        if agent_name in completed_ids:
            log(f"Skipping completed Agent {index} in Round {round_number}.")
            continue

        if round_number == 1:
            prior_context = independent_results.get(agent_name, {})
            challenge_prompt = (
                f"ROUND 1 — AGENT {index}: debate directly with the one fixed Lead.\n\nOriginal task:\n{task}\n"
                f"\nYour independent assessment:\n{compact(prior_context)}\n\nCurrent evolving plan:\n{current_plan}\n\n"
                "Challenge the current plan directly. Identify one or more exact targets, strongest argument, evidence or reasoning, "
                "a concrete better alternative, trade-offs/new risks, a falsifier, and confidence 0..1. "
                "Do not debate another agent or merely give generic feedback."
            )
        else:
            first_record = next((r for r in debate_records if r.get("round") == 1 and r.get("agent_id") == agent_name), {})
            prior_round_record = next((r for r in reversed(debate_records) if r.get("round") == round_number - 1 and r.get("agent_id") == agent_name), {})
            prior_context = {
                "original_independent_assessment": independent_results.get(agent_name, {}),
                "first_round_exchange": first_record,
                "immediately_previous_round_exchange": prior_round_record,
            }
            challenge_prompt = (
                f"ROUND {round_number} — AGENT {index}: continue your direct debate with the same Lead.\n\nOriginal task:\n{task}\n"
                f"\nYour previous context (reconstructed only if this workflow was resumed):\n{compact(prior_context)}\n\n"
                f"Latest evolving plan:\n{current_plan}\n\n"
                "Re-examine the latest plan, not an obsolete version. Verify whether your earlier concern was truly fixed. "
                "Look for regressions from later edits, new failure modes, missing evidence, and only material new improvements. "
                "Use position='support' and explain what was validated if no material objection remains. Confidence is 0..1."
            )

        plan_version_before_exchange = plan_version
        challenge = await handle(challenge_prompt, schema=CHALLENGE_SCHEMA)
        lead_reply = await lead(
            f"Round {round_number}: Agent {index} ({role_label}) has challenged your current plan. You are still the same Lead.\n\n"
            "Current plan:\n" + current_plan +
            "\n\nAgent challenge/review:\n" + compact(challenge) +
            "\n\nFirst steelman the strongest version of the objection. Then answer every material point. Decide accepted/rejected/partially accepted/deferred "
            "and justify the decision. Revise the same plan if warranted. Return the complete revised plan, not just a patch. "
            "Do not automatically accept or defend your prior version.",
            schema=LEAD_RESPONSE_SCHEMA,
        )
        previous_plan = current_plan
        current_plan = lead_reply["plan_markdown"]
        if current_plan != previous_plan:
            plan_version += 1
            plan_history.append({"version": plan_version, "event": f"Round {round_number} Agent {index} Lead response", "agent_id": agent_name})
        rebuttal = await handle(
            f"Round {round_number}: the same Lead has answered and revised the same plan. Continue your original one-to-one debate.\n\n"
            "Your challenge/review:\n" + compact(challenge) +
            "\n\nLead response:\n" + compact(lead_reply) +
            "\n\nUpdated plan:\n" + current_plan +
            "\n\nAssess whether the Lead actually resolved your point. Identify residual objections or a regression caused by the revision. "
            "Do not repeat a resolved argument. If the issue is resolved, say why. State the best next correction or what evidence would change your mind.",
            schema=REBUTTAL_SCHEMA,
        )
        lead_resolution = await lead(
            f"Round {round_number}: Agent {index} ({role_label}) has rebutted. Continue as the same Lead.\n\n"
            "Current plan:\n" + current_plan +
            "\n\nAgent rebuttal:\n" + compact(rebuttal) +
            "\n\nResolve the rebuttal. Record disposition and rationale, make any material correction, and return the complete next version of the same plan. "
            "If you reject the rebuttal, explain exactly why. Carry unresolved issues forward. Do not force agreement.",
            schema=LEAD_RESPONSE_SCHEMA,
        )
        previous_plan = current_plan
        current_plan = lead_resolution["plan_markdown"]
        if current_plan != previous_plan:
            plan_version += 1
            plan_history.append({"version": plan_version, "event": f"Round {round_number} Agent {index} Lead resolution", "agent_id": agent_name})

        record = {
            "round": round_number,
            "plan_version_before": plan_version_before_exchange,
            "plan_version_after": plan_version,
            "agent_id": agent_name,
            "agent": role_label,
            "focus": focus,
            "independent_assessment": independent_results.get(agent_name, {}) if round_number == 1 else None,
            "previous_round_context": prior_context if round_number > 1 else None,
            "challenge": challenge,
            "lead_reply": lead_reply,
            "agent_rebuttal": rebuttal,
            "lead_resolution": lead_resolution,
        }
        debate_records.append(record)
        this_round_records.append(record)
        completed_ids.add(agent_name)
        completed_by_round[str(round_number)] = [name for name, _, _ in AGENTS if name in completed_ids]
        log(f"Round {round_number}: Agent {index} complete. Lead updated the same plan to the latest version.")
        await save_checkpoint(make_state("running", round_number, current_plan, independent_results, debate_records, this_round_records, completed_by_round), f"round-{round_number}-agent-{index}")

    latest_round_records = this_round_records
    if round_number < rounds:
        completed_by_round.setdefault(str(round_number + 1), [])
        await save_checkpoint(make_state("running", round_number + 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round), f"round-{round_number}-completed")

phase("Evidence, claims, and experiment design")
intelligence = await lead(
    "You are the same Lead. Before final audit, create a structured evidence and experiment register for the current candidate plan. "
    "Split factual claims from assumptions, forecasts, and untested hypotheses. Only mark a claim verified when specific evidence was actually checked. "
    "For each material uncertainty, design the smallest safe experiment or validation. Do not claim tests were run. "
    "Probability/confidence values are subjective 0..1; they are not calibrated forecasts.\n\n"
    "Task:\n" + task + "\n\nCandidate plan:\n" + current_plan + "\n\nDebate records:\n" + compact(debate_records, 18000),
    schema=INTELLIGENCE_SCHEMA,
)
await save_checkpoint(make_state("evidence_and_experiment_review", rounds + 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round, intelligence=intelligence), "evidence-and-experiment-register")

phase("Three blind independent audits")
audit_prompt = (
    "BLIND FINAL AUDIT. You are a new, independent judge who did not participate in planning or debate. "
    "You receive no prior debate transcript. Audit only the original task, success criteria, constraints, candidate plan, and its evidence/experiment registers. "
    "Do not infer that consensus means correctness. Find material blockers, unsupported claims, hidden assumptions, missing validation, and specific corrections. "
    "Do not rewrite the plan.\n\nTask:\n" + task +
    "\n\nSuccess criteria:\n" + str(success_criteria) +
    "\n\nConstraints:\n" + str(constraints) +
    "\n\nCandidate plan:\n" + current_plan +
    "\n\nEvidence register:\n" + compact(intelligence.get("claims", []), 9000) +
    "\n\nExperiment register:\n" + compact(intelligence.get("experiments", []), 9000)
)
audits = await parallel(judges, lambda handle: handle(audit_prompt, schema=AUDIT_SCHEMA))
audit_results = [{"judge_id": spec[0], "judge": spec[1], "focus": spec[2], "audit": result} for spec, result in zip(JUDGES, audits)]
log("Three fresh blind judge reports received.")
await save_checkpoint(make_state("blind_audit_complete", rounds + 1, current_plan, independent_results, debate_records, latest_round_records, completed_by_round, intelligence=intelligence, audits=audit_results), "blind-audit-complete")

phase("Lead final decision and synthesis")
final_result = await lead(
    "You are still the one Lead Thinker and retain final decision authority. Resolve each blind judge finding. If a critical finding cannot be resolved, "
    "make the result CONDITIONAL or NO-GO and preserve the issue. Do not conceal dissent, inflate confidence, or claim tests ran if they did not. "
    "Produce an executable decision-ready plan. Include recommendation/status, ordered steps, changes from Plan v0, agent-by-agent debate outcomes, "
    "evidence and experiment status, judge findings and dispositions, remaining risks/disagreements, confidence rationale, next actions, and rollback/stop criteria.\n\n"
    "Original task:\n" + task +
    "\n\nCurrent candidate plan:\n" + current_plan +
    "\n\nEvidence and experiment register:\n" + compact(intelligence, 18000) +
    "\n\nBlind judge reports:\n" + compact(audit_results, 18000) +
    "\n\nFull debate records:\n" + compact(debate_records, 22000),
    schema=FINAL_SCHEMA,
)

phase("Meta-Evaluation — review the process, not the decision")
meta_evaluation = await meta_evaluator(
    "Review this completed PolyThink run as a process auditor. Do not change or re-decide the final plan. "
    "Assess whether specialist coverage was distinct, arguments substantive rather than repetitive, the Lead steelmanned dissent, "
    "Round 2 found regressions or new evidence, blind judges remained isolated from debate history, and resource use was proportionate. "
    "Propose measurable improvements to future runs. These are proposals only and require benchmark testing before adoption.\n\n"
    "Task:\n" + task +
    "\n\nFinal decision status:\n" + final_result["status"] +
    "\n\nAlternative plan comparison:\n" + compact(alternatives, 8000) +
    "\n\nPlan version history:\n" + compact(plan_history, 6000) +
    "\n\nDebate records:\n" + compact(debate_records, 20000) +
    "\n\nBlind audits:\n" + compact(audit_results, 10000) +
    "\n\nFinal plan (for process comparison only):\n" + final_result["final_plan_markdown"] +
    "\n\nEvidence and experiment register:\n" + compact(intelligence, 10000),
    schema=META_SCHEMA,
)

if run_evolution_review:
    phase("Evolution Council — separate system-improvement review")
    diagnosis = await evolution_lead(
        "You are the separate Evolution Lead. The user's task decision is already complete and must not be changed. "
        "Analyze the PolyThink process and measured historical outcomes. Distinguish observed failures from hypotheses; "
        "identify competing root causes; propose at most three small candidate changes with exact target files, expected benefits, "
        "risks, acceptance criteria, core/holdout/regression tests, and rollback plans. Do not claim actual task outcomes if they were not recorded. "
        "Do not modify safety, permissions, governance, promotion gates, or rollback tools. Do not deploy.\n\n"
        "Current package version: 14.0.0\n\nTask process Meta-Evaluation:\n" + compact(meta_evaluation, 10000) +
        "\n\nPrior Evolution Memory (may be incomplete; check provenance):\n" + compact(evolution_memory, 10000) +
        "\n\nCurrent task outcome status: The system has a process decision but no externally measured outcome unless explicitly supplied in memory.\n\n"
        "Produce a diagnosis and candidate proposal hypothesis.",
        schema=EVOLUTION_DIAGNOSIS_SCHEMA,
    )
    initial_reviews = await parallel(
        evolution_agents,
        lambda handle: handle(
            "Independently inspect this proposed PolyThink system improvement. Do not assume the root-cause diagnosis is correct. "
            "Identify the most important missing evidence, alternative explanation, or likely regression in your specialty. "
            "Your first review is independent; do not coordinate with other Evolution Council agents.\n\n"
            "Diagnosis and proposed changes:\n" + compact(diagnosis, 15000) +
            "\n\nPrior memory summary:\n" + compact(evolution_memory, 5000),
            schema=EVOLUTION_REVIEW_SCHEMA,
        ),
    )
    proposal_markdown = (
        "# Evolution Candidate Proposal\n\n" + diagnosis["diagnosis_summary"] + "\n\n" +
        "## Candidate changes\n\n" + compact(diagnosis["candidate_changes"], 16000) + "\n\n" +
        "## Evidence gaps\n\n" + compact(diagnosis["evidence_gaps"], 5000)
    )
    evolution_debate_records = []
    for index, ((evo_name, evo_label, evo_focus), handle, independent_review) in enumerate(zip(EVOLUTION_COUNCIL, evolution_agents, initial_reviews), start=1):
        challenge = await handle(
            "Now challenge the current Evolution Lead's candidate directly. You are in a one-to-one debate with the same Evolution Lead. "
            "Make one specific, high-value challenge, cite evidence or explain why evidence is missing, suggest a safer/better design, "
            "and state a falsifier. Do not repeat your independent review verbatim.\n\nCurrent candidate proposal:\n" + proposal_markdown +
            "\n\nYour independent review:\n" + compact(independent_review),
            schema=EVOLUTION_REVIEW_SCHEMA,
        )
        lead_reply = await evolution_lead(
            f"Evolution Council Agent {index} ({evo_label}) has challenged your candidate. You are the same Evolution Lead. "
            "Steelman its strongest argument, respond point by point, and revise the candidate proposal only where justified. "
            "Do not defend the baseline reflexively. Do not change governance or safety gates.\n\nCandidate proposal:\n" + proposal_markdown +
            "\n\nAgent's independent review:\n" + compact(independent_review) +
            "\n\nAgent's challenge:\n" + compact(challenge),
            schema=EVOLUTION_LEAD_RESPONSE_SCHEMA,
        )
        proposal_markdown = lead_reply["updated_proposal_markdown"]
        rebuttal = await handle(
            "The Evolution Lead has answered and revised the candidate. Assess whether the response genuinely resolves your challenge. "
            "Identify residual objections, regressions, or the evidence that would change your mind. Do not repeat resolved points.\n\nYour challenge:\n" + compact(challenge) +
            "\n\nLead response:\n" + compact(lead_reply) +
            "\n\nUpdated candidate proposal:\n" + proposal_markdown,
            schema=EVOLUTION_REBUTTAL_SCHEMA,
        )
        lead_resolution = await evolution_lead(
            f"Evolution Council Agent {index} ({evo_label}) has rebutted. Resolve the rebuttal as the same Evolution Lead. "
            "Record what is accepted, rejected, or deferred; revise the same proposal where warranted; preserve unresolved dissent.\n\nCurrent candidate proposal:\n" + proposal_markdown +
            "\n\nAgent rebuttal:\n" + compact(rebuttal),
            schema=EVOLUTION_LEAD_RESPONSE_SCHEMA,
        )
        proposal_markdown = lead_resolution["updated_proposal_markdown"]
        evolution_debate_records.append({
            "agent_id": evo_name,
            "agent": evo_label,
            "focus": evo_focus,
            "independent_review": independent_review,
            "challenge": challenge,
            "lead_reply": lead_reply,
            "agent_rebuttal": rebuttal,
            "lead_resolution": lead_resolution,
        })
        log(f"Evolution Council {index}/10 completed: {evo_label}; candidate remains isolated and undeployed.")
    evolution_final = await evolution_lead(
        "Consolidate the Evolution Council debate into a precise system-improvement proposal. The task decision is already complete. "
        "Separate measured evidence from hypotheses. Include exact proposed file changes, benchmark requirements, risks, dissent, and rollback. "
        "Recommend test_candidate only if a falsifiable candidate can be tested; otherwise use needs_more_evidence or keep_current. "
        "Set promotion_authorized to false unconditionally. Do not claim benchmarks were run.\n\nDiagnosis:\n" + compact(diagnosis, 12000) +
        "\n\nIndependent reviews:\n" + compact(initial_reviews, 14000) +
        "\n\nOne-to-one debate records:\n" + compact(evolution_debate_records, 20000) +
        "\n\nFinal proposal draft:\n" + proposal_markdown,
        schema=EVOLUTION_FINAL_SCHEMA,
    )
    evolution_review = {
        "version": "14.0.0",
        "status": "proposal_only",
        "promotion_authorized": False,
        "diagnosis": diagnosis,
        "initial_reviews": [{"agent_id": spec[0], "agent": spec[1], "review": review} for spec, review in zip(EVOLUTION_COUNCIL, initial_reviews)],
        "debate_records": evolution_debate_records,
        "final": evolution_final,
        "prior_memory_context": evolution_memory,
        "note": "Evolution proposal only. No benchmark has run unless separately recorded. Promotion requires paired benchmark PASS and explicit human approval.",
    }
    await save_artifact("evolution-proposal.json", json.dumps(evolution_review, ensure_ascii=False, indent=2))
    await save_artifact("evolution-proposal.md", evolution_final["proposal_markdown"])
    await save_checkpoint(make_state("evolution_proposal_complete", rounds + 1, final_result["final_plan_markdown"], independent_results, debate_records, latest_round_records, completed_by_round, intelligence=intelligence, audits=audit_results, final_result=final_result), "evolution-council-proposal")
else:
    log("Full Evolution Council skipped. Continuous light process learning will be recorded by the host runner.")

final_state = make_state("completed", rounds + 1, final_result["final_plan_markdown"], independent_results, debate_records, latest_round_records, completed_by_round, intelligence=intelligence, audits=audit_results, final_result=final_result)
await save_checkpoint(final_state, "final")
await save_artifact("final-plan.md", final_result["final_plan_markdown"])
await save_artifact("evidence-register.json", json.dumps(intelligence.get("claims", []), ensure_ascii=False, indent=2))
await save_artifact("experiment-register.json", json.dumps(intelligence.get("experiments", []), ensure_ascii=False, indent=2))
await save_artifact("blind-audit-report.json", json.dumps(audit_results, ensure_ascii=False, indent=2))
await save_artifact("meta-evaluation.json", json.dumps(meta_evaluation, ensure_ascii=False, indent=2))
await save_artifact("decision-record.json", json.dumps({"status": final_result["status"], "confidence": final_result["confidence"], "confidence_rationale": final_result["confidence_rationale"], "unresolved_critical_items": final_result["unresolved_critical_items"], "improvements_from_baseline": final_result["improvements_from_baseline"]}, ensure_ascii=False, indent=2))

phase("Final result")
log("POLYTHINK V14 — FINAL REPORT")
log("Status: " + final_result["status"])
log("Confidence (subjective 0..1): " + str(final_result["confidence"]) + " — " + final_result["confidence_rationale"])
log("Unresolved critical items: " + compact(final_result["unresolved_critical_items"]))
log("Independent judges: " + compact([{ "judge": item["judge"], "status": item["audit"]["overall_status"], "blockers": item["audit"]["critical_blockers"] } for item in audit_results]))
log("Meta-evaluation process improvements: " + compact(meta_evaluation.get("process_improvements", [])))
if evolution_review:
    log("Evolution Council recommendation (proposal only): " + str(evolution_review.get("final", {}).get("recommendation")))
    log("Evolution proposal saved separately; production promotion is not authorized.")
log(final_result["final_plan_markdown"])
