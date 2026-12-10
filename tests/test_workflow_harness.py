from __future__ import annotations

import ast
import asyncio
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "sdk_runtime" / "polythink_workflow.py"


class FakeToolError(Exception):
    pass


class FakeHandle:
    def __init__(self, name: str, role: str, registry: dict):
        self.name = name
        self.role = role
        self.registry = registry
        self.calls: list[dict] = []
        registry.setdefault(name, self)

    async def __call__(self, prompt: str, schema: dict):
        self.calls.append({"prompt": prompt, "schema": schema})
        props = set(schema.get("properties", {}))
        if "pairs" in props:
            return {"pairs": [{"agent_a": "pt-systems-architect", "agent_b": "pt-contrarian", "rationale": "Mocked material disagreement."}], "omission_reason": ""}
        if "remaining_disagreement" in props:
            return {"position": "revise", "reasoning": "Peer challenged the assumption.", "evidence_or_falsifier": "Verify the assumption.", "remaining_disagreement": "None."}
        if "plan_adjustment" in props:
            return {"summary": "The peer challenge exposed an assumption.", "plan_adjustment": "Add validation.", "unresolved_disagreement": []}
        if "confidence_basis" in props:
            return {
                "plan_markdown": "# Plan v0\n\nInitial plan with success criteria and validation gates.",
                "key_assumptions": ["Assumption A"],
                "open_questions": ["Question A"],
                "known_risks": ["Risk A"],
                "confidence": 0.55,
                "confidence_basis": "Mocked baseline reasoning.",
            }
        if "working_plan_markdown" in props:
            return {
                "options": [
                    {"name": "Baseline", "approach": "Original approach", "strongest_advantage": "Known starting point", "largest_risk": "Unvalidated", "hard_constraints_status": "unknown", "best_use_case": "Reference", "criterion_assessments": [
                        {"criterion": key, "rating": "medium", "basis": "Mocked assessment."} for key in ["goal_fit", "evidence_quality", "feasibility", "risk_control", "cost_time_efficiency", "robustness", "simplicity"]]},
                    {"name": "Improved", "approach": "Alternative approach", "strongest_advantage": "Better validation", "largest_risk": "More work", "hard_constraints_status": "pass", "best_use_case": "Selected route", "criterion_assessments": [
                        {"criterion": key, "rating": "high", "basis": "Mocked assessment."} for key in ["goal_fit", "evidence_quality", "feasibility", "risk_control", "cost_time_efficiency", "robustness", "simplicity"]]},
                ],
                "working_option": "Improved",
                "working_plan_markdown": "# Alternative Working Plan\n\nSelected improved plan with measurable gates.",
                "discarded_option_rationale": ["Baseline had weaker validation."],
                "decision_uncertainties": ["Real benchmark not yet run."],
            }
        if "diagnosis_summary" in props:
            return {
                "diagnosis_summary": "The process may be missing measured outcome feedback.",
                "evidence_gaps": ["No external outcomes in this mocked run."],
                "failure_patterns": ["Process-only learning can overfit self-evaluation."],
                "competing_root_causes": ["Outcome data is not collected."],
                "candidate_changes": [{
                    "proposal_id": "EV-001", "title": "Outcome provenance", "root_cause_hypothesis": "Observed outcomes are not consistently recorded.",
                    "target_files": ["skill/references/evolution-engine.md"], "proposed_change": "Clarify outcome capture.",
                    "expected_benefit": "Better evidence for system evolution.", "affected_domains": ["all"], "risks_and_regressions": [],
                    "acceptance_criteria": ["All outcome records have sources."], "core_tests": ["outcome schema"],
                    "holdout_tests": ["missing evidence test"], "regression_tests": ["memory integrity"], "rollback_plan": "Restore previous reference file."
                }],
                "recommendation": "test_candidate",
            }
        if "regression_risk" in props:
            return {
                "position": "challenge", "target": "Outcome storage", "strongest_argument": "Self-reported outcome may be confused with external data.",
                "evidence_or_reasoning": "The memory model must distinguish evidence types.", "proposed_improvement": "Require source references.",
                "regression_risk": "Could increase recording friction.", "falsifier": "Existing schema already prevents confusion.", "confidence": 0.7,
            }
        if "updated_proposal_markdown" in props:
            return {
                "steelman": "The concern is valid.", "point_by_point_response": ["Added source requirements."],
                "disposition": "accepted", "reason_for_disposition": "Improves provenance.",
                "updated_proposal_markdown": "# Revised Evolution Proposal\n\nRequire provenance.",
                "changes_made": ["Added provenance acceptance criterion."], "remaining_uncertainties": [],
            }
        if "promotion_authorized" in props:
            return {
                "proposal_markdown": "# Evolution Proposal\n\nCandidate requires benchmark testing.",
                "candidate_changes": ["Update outcome-recording instructions."],
                "benchmark_plan": ["Run paired core, holdout, and regression cases."],
                "unresolved_dissent": ["Potential recording overhead."],
                "recommendation": "test_candidate", "promotion_authorized": False,
            }
        if "point_by_point_response" in props:
            current = "# Revised Plan\n\nPlan improved after this exchange."
            return {
                "steelman": "The strongest version of the specialist's point is valid to examine.",
                "point_by_point_response": ["Addressed point one."],
                "disposition": "partially_accepted",
                "reason_for_disposition": "The proposal is useful but needs validation.",
                "plan_markdown": current,
                "changes_made": ["Added validation gate."],
                "remaining_uncertainties": ["Mock uncertainty."],
                "confidence": 0.6,
            }
        if "independent_approach" in props:
            return {
                "independent_approach": f"Independent approach from {self.role}",
                "best_alternative": "Alternative approach",
                "high_value_improvements": ["Improve validation"],
                "hidden_assumptions": ["Hidden assumption"],
                "failure_modes": ["Failure mode"],
                "recommended_specialist_gaps": [],
                "confidence": 0.5,
            }
        if "strongest_argument" in props:
            return {
                "position": "challenge",
                "target": "Plan validation step",
                "strongest_argument": "The validation step is underspecified.",
                "supporting_evidence_or_reasoning": "A defined metric is needed.",
                "proposed_improvement": "Add explicit pass/fail thresholds.",
                "tradeoffs_and_new_risks": "Slightly more implementation cost.",
                "falsifier": "A test plan already defines thresholds.",
                "confidence": 0.7,
            }
        if "assessment_of_lead_response" in props:
            return {
                "status": "partially_resolved",
                "assessment_of_lead_response": "The response added a gate but left a threshold open.",
                "remaining_objections": ["Threshold needs a concrete value."],
                "best_next_correction": "Set a measurable threshold.",
                "what_would_change_my_mind": "A benchmark result showing the threshold is unnecessary.",
                "confidence": 0.65,
            }
        if "claims" in props:
            return {
                "claims": [{
                    "claim_id": "C-001",
                    "claim": "The proposed approach meets the objective.",
                    "status": "untested",
                    "source_or_test": "No test run in mocked harness.",
                    "limitations": "Mock only.",
                    "confidence": 0.5,
                    "next_action": "Run the validation test.",
                }],
                "experiments": [{
                    "experiment_id": "E-001",
                    "hypothesis": "The revised plan meets the stated metric.",
                    "method": "Run a controlled benchmark.",
                    "metric": "Pass rate.",
                    "success_threshold": "At least 95%.",
                    "failure_threshold": "Below 90%.",
                    "status": "proposed",
                    "safety_or_permission_needed": "Use a sandbox; no production changes.",
                }],
                "important_disagreements": ["Threshold remains open."],
                "evidence_gaps": ["No live experiment has run."],
            }
        if "overall_status" in props:
            return {
                "critical_blockers": [],
                "material_weaknesses": ["Benchmark has not yet run."],
                "unsupported_claims": ["Efficiency claim remains untested."],
                "validation_gaps": ["No live benchmark."],
                "hidden_assumptions": ["Benchmark environment is representative."],
                "recommended_corrections": ["Run the benchmark before deployment."],
                "overall_status": "conditional",
            }
        if "final_plan_markdown" in props:
            return {
                "final_plan_markdown": "# Final Plan\n\nConditional recommendation with measurable validation and rollback gates.",
                "status": "CONDITIONAL",
                "unresolved_critical_items": [],
                "confidence": 0.72,
                "confidence_rationale": "Mocked result; requires real validation.",
                "improvements_from_baseline": ["Added alternative comparison.", "Added second debate round.", "Added blind audit."],
            }
        if "process_strengths" in props:
            return {
                "process_strengths": ["Every specialist completed full bilateral exchanges."],
                "coverage_gaps": [],
                "repeated_or_low_value_discussion": [],
                "role_overlap_or_agent_quality_notes": [],
                "process_improvements": ["Measure debate value per unit cost."],
                "benchmark_suggestions": ["Run a fixed set of benchmark planning tasks."],
                "adoption_recommendation": "test_proposal",
            }
        raise AssertionError(f"Unknown schema for {self.name}: {props}")


class WorkflowHarnessTests(unittest.TestCase):
    def test_two_rounds_complete_full_lead_agent_exchange_and_blind_judges(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        module = ast.parse(source, filename=str(WORKFLOW))
        workflow_fn = ast.AsyncFunctionDef(
            name="_run_workflow",
            args=ast.arguments(posonlyargs=[], args=[], vararg=None, kwonlyargs=[], kw_defaults=[], kwarg=None, defaults=[]),
            body=module.body,
            decorator_list=[],
        )
        wrapped = ast.fix_missing_locations(ast.Module(body=[workflow_fn], type_ignores=[]))

        registry = {}
        logs = []
        files = {}
        args = {
            "task": "Design a mocked system for testing PolyThink workflow control flow.",
            "success_criteria": "Complete all full exchange steps and blind audits.",
            "constraints": "No live side effects.",
            "rounds": 2,
            "session_dir": "/mock/session",
            "resume_checkpoint": None,
            "run_evolution_review": True,
            "evolution_memory": {"task-outcomes.jsonl": [], "lessons.jsonl": []},
        }

        def fake_agent(prompt=None, schema=None, role=None, type_name="self", workspace="inherit"):
            name = type_name if type_name != "self" else "lead"
            return FakeHandle(name, role or name, registry)

        async def fake_parallel(items, fn):
            return await asyncio.gather(*(fn(item) for item in items))

        async def fake_call_tool(name, **kwargs):
            if name != "write_file":
                raise FakeToolError(f"Unexpected tool: {name}")
            files[kwargs["Path"]] = kwargs["Content"]
            return "written"

        namespace = {
            "args": args,
            "agent": fake_agent,
            "parallel": fake_parallel,
            "phase": lambda name: logs.append(f"PHASE: {name}"),
            "log": lambda *values: logs.append(" ".join(map(str, values))),
            "call_tool": fake_call_tool,
            "ToolError": FakeToolError,
        }
        exec(compile(wrapped, str(WORKFLOW), "exec"), namespace)
        asyncio.run(namespace["_run_workflow"]())

        core_handles = [registry[name] for name in [
            "pt-systems-architect", "pt-research-evidence", "pt-domain-specialist",
            "pt-quantitative-analyst", "pt-user-operator", "pt-red-team",
            "pt-contrarian", "pt-experiment-designer", "pt-risk-auditor",
            "pt-simplicity-optimizer",
        ]]
        self.assertEqual(len(core_handles), 10)
        self.assertEqual([len(handle.calls) for handle in core_handles], [7, 5, 5, 5, 5, 5, 6, 5, 5, 5], "Selected pair gets bounded peer review; all specialists retain independent and Lead rebuttal cycles")
        self.assertEqual(len(registry["lead"].calls), 1 + 1 + 2 + (10 * 2 * 2) + 1 + 1)
        judge_handles = [registry[name] for name in ["pt-judge-logic", "pt-judge-evidence", "pt-judge-risk"]]
        self.assertEqual(len(judge_handles), 3)
        self.assertTrue(all(len(handle.calls) == 1 for handle in judge_handles))
        self.assertEqual(len(registry["pt-meta-evaluator"].calls), 1)
        evolution_names = [
            "pt-evo-reasoning-optimizer", "pt-evo-memory-engineer", "pt-evo-prompt-architect",
            "pt-evo-benchmark-specialist", "pt-evo-model-researcher", "pt-evo-architecture-optimizer",
            "pt-evo-performance-analyst", "pt-evo-adversarial-reviewer", "pt-evo-reliability-engineer",
            "pt-evo-independent-evaluator",
        ]
        self.assertEqual(len(evolution_names), 10)
        self.assertTrue(all(len(registry[name].calls) == 3 for name in evolution_names))
        self.assertEqual(len(registry["pt-evolution-lead"].calls), 22)
        self.assertIn("/mock/session/evolution-proposal.json", files)
        self.assertIn("/mock/session/checkpoint.json", files)
        checkpoint = json.loads(files["/mock/session/checkpoint.json"])
        self.assertEqual(checkpoint["status"], "completed")
        self.assertEqual(len(checkpoint["debate_records"]), 20)
        self.assertEqual(len(checkpoint["audits"]), 3)
        self.assertEqual(len(checkpoint["peer_records"]), 1)
        self.assertTrue(checkpoint["peer_stage_complete"])
        self.assertEqual(checkpoint["alternatives"]["working_option"], "Improved")
        self.assertEqual(checkpoint["meta_evaluation"]["adoption_recommendation"], "test_proposal")
        self.assertEqual(checkpoint["evolution_review"]["final"]["recommendation"], "test_candidate")
        self.assertFalse(checkpoint["evolution_review"]["promotion_authorized"])
        self.assertEqual(len(checkpoint["evolution_review"]["debate_records"]), 10)
        self.assertEqual(len(checkpoint["completed_by_round"]["1"]), 10)
        self.assertEqual(len(checkpoint["completed_by_round"]["2"]), 10)
        self.assertTrue(any("Round 2" in item for item in logs))

    def test_no_undefined_first_record_variable(self):
        tree = ast.parse(WORKFLOW.read_text(encoding="utf-8"))
        loaded_names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
        self.assertIn("first_record", loaded_names)
        assigned_names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Param))}
        self.assertIn("first_record", assigned_names)


if __name__ == "__main__":
    unittest.main()
