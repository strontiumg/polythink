#!/usr/bin/env python3
"""Cross-provider PolyThink runtime. Uses provider APIs, not platform-specific SDKs."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from providers import complete, ProviderError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from polythink_contracts import normalize_task_spec
AGENT_DIR = ROOT / "agents"
TASK_AGENTS = [
    "pt-systems-architect", "pt-research-evidence", "pt-domain-specialist", "pt-quantitative-analyst",
    "pt-user-operator", "pt-red-team", "pt-contrarian", "pt-experiment-designer", "pt-risk-auditor", "pt-simplicity-optimizer",
]
JUDGES = ["pt-judge-logic", "pt-judge-evidence", "pt-judge-risk"]
META = "pt-meta-evaluator"
EVOLUTION_LEAD = "pt-evolution-lead"
EVOLUTION_AGENTS = [
    "pt-evo-reasoning-optimizer", "pt-evo-memory-engineer", "pt-evo-prompt-architect",
    "pt-evo-benchmark-specialist", "pt-evo-model-researcher", "pt-evo-architecture-optimizer",
    "pt-evo-performance-analyst", "pt-evo-adversarial-reviewer", "pt-evo-reliability-engineer",
    "pt-evo-independent-evaluator",
]


def read_agent(agent_id: str) -> tuple[str, str]:
    path = AGENT_DIR / f"{agent_id}.md"
    raw = path.read_text(encoding="utf-8")
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        front = parts[1] if len(parts) > 2 else ""
        body = parts[2] if len(parts) > 2 else raw
    else:
        front, body = "", raw
    description = "Specialist agent"
    for line in front.splitlines():
        if line.startswith("description:"):
            description = line.split(":", 1)[1].strip().strip("'\"")
    return description, body.strip()


def slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")[:60] or "task"


def positive_parallelism(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("max-parallel must be an integer") from exc
    if not 1 <= parsed <= 10:
        raise argparse.ArgumentTypeError("max-parallel must be between 1 and 10")
    return parsed


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--problem", required=True)
    p.add_argument("--workspace", type=Path, default=Path.cwd())
    p.add_argument("--config", type=Path, required=True, help="Provider/model routing JSON; copy models.example.json first")
    p.add_argument("--success-criteria", default="Define measurable success criteria from the task if not supplied.")
    p.add_argument("--constraints", default="Preserve user constraints; do not perform irreversible external actions without approval.")
    p.add_argument("--rounds", type=int, choices=(1, 2), default=2)
    p.add_argument("--max-parallel", type=positive_parallelism, default=5)
    p.add_argument("--evolution-review", action="store_true")
    return p.parse_args()


class Runtime:
    def __init__(self, config: dict[str, Any], session: Path, timeout: int = 180):
        self.config = config
        self.session = session
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not (1 <= timeout <= 600):
            raise ProviderError("timeout_seconds must be an integer from 1 to 600")
        self.timeout = timeout
        self.providers = config.get("providers", {})
        self.routing = config.get("routing", {})
        self.calls: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def route(self, role_id: str) -> tuple[dict[str, Any], str]:
        route = self.routing.get("roles", {}).get(role_id) or self.routing.get("default_agent")
        if role_id in ("lead", "pt-evolution-lead"):
            route = self.routing.get("lead", route)
        if not isinstance(route, dict):
            raise ProviderError(f"No model route configured for {role_id}")
        provider_id = route.get("provider")
        provider = self.providers.get(provider_id)
        model = route.get("model")
        if not isinstance(provider, dict) or not model:
            raise ProviderError(f"Invalid provider/model route for {role_id}")
        return provider, str(model)

    def ask(self, role_id: str, system: str, prompt: str, *, phase: str, max_tokens: int = 5000) -> str:
        provider, model = self.route(role_id)
        started = time.time()
        result = complete(provider, model, system, [{"role": "user", "content": prompt}], timeout=self.timeout, max_tokens=max_tokens)
        record = {
            "role_id": role_id, "phase": phase, "provider": provider.get("protocol"), "model": result.model,
            "elapsed_seconds": round(time.time() - started, 3), "usage": result.usage,
        }
        with self._lock:
            self.calls.append(record)
        return result.text

    def save(self, relative: str, text: str) -> None:
        relative_path = Path(relative)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ProviderError("Refusing to write a session artifact outside the session directory")
        path = self.session / relative_path
        if not path.resolve(strict=False).is_relative_to(self.session.resolve()):
            raise ProviderError("Refusing to write through a path that escapes the session directory")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def lead_system() -> str:
    return """You are PolyThink's one persistent Lead Thinker. Own one evolving plan, make all final decisions, and address each specialist individually. Do not outsource final authority. Distinguish verified facts, supported claims, assumptions, hypotheses, and untested proposals. Preserve justified dissent. Do not claim tools, sources, tests, or agents ran unless their results are provided. Produce actionable, well-structured plans. Do not reveal private chain-of-thought; provide concise conclusions, evidence, assumptions, and rationale."""


def run(args: argparse.Namespace) -> Path:
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        raise SystemExit(f"Workspace does not exist: {workspace}")
    config_path = args.config.expanduser().resolve()
    if config_path.is_symlink() or not config_path.is_file():
        raise ProviderError("Provider config must be a regular, non-symlink JSON file")
    if config_path.stat().st_size > 1_000_000:
        raise ProviderError("Provider config exceeds the 1 MB safety limit")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ProviderError("Provider config root must be a JSON object")
    task_spec = normalize_task_spec({
        "objective": args.problem,
        "success_criteria": [args.success_criteria],
        "constraints": [args.constraints],
    })
    state_root = workspace / ".polythink"
    sessions_root = state_root / "sessions"
    for protected in (state_root, sessions_root):
        if protected.is_symlink():
            raise ProviderError(f"Refusing to write through symlinked runtime state path: {protected}")
    sessions_root.mkdir(parents=True, exist_ok=True)
    if not sessions_root.resolve().is_relative_to(workspace):
        raise ProviderError("Runtime session directory resolves outside the selected workspace")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    session = sessions_root / f"{stamp}-{slugify(task_spec['objective'])}"
    session.mkdir(parents=True, exist_ok=False)
    rt = Runtime(config, session, timeout=config.get("timeout_seconds", 180))
    (session / "manifest.json").write_text(json.dumps({
        "version": "14.0.0", "session_id": session.name, "problem": task_spec["objective"],
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "runtime": "provider-neutral-api",
        "rounds_planned": args.rounds, "task_agents": TASK_AGENTS, "judges": JUDGES,
        "status": "running", "continuity": "transcript-reconstructed-per-call",
    }, indent=2) + "\n", encoding="utf-8")

    task_context = (
        f"OBJECTIVE:\n{task_spec['objective']}\n\n"
        f"SUCCESS CRITERIA:\n{chr(10).join(task_spec['success_criteria'])}\n\n"
        f"CONSTRAINTS:\n{chr(10).join(task_spec['constraints'])}"
    )
    lead_decision_log: list[str] = []
    plan = rt.ask("lead", lead_system(), task_context + "\n\nCreate Plan v0. Include assumptions, phased actions, risks, unknowns, verification, success measures, stop conditions, and confidence rationale.", phase="lead_baseline")
    rt.save("plan-v0.md", plan)

    # Independent first-pass opinions are parallel and do not see the Lead plan.
    independent: dict[str, str] = {}
    def independent_call(agent_id: str) -> tuple[str, str]:
        desc, body = read_agent(agent_id)
        prompt = task_context + "\n\nDo not assume another agent's answer. Independently propose an approach, strongest alternative, improvements, hidden assumptions, failure modes, evidence needs, and confidence rationale. Do not see or infer the Lead's plan."
        return agent_id, rt.ask(agent_id, f"You are {agent_id}. {desc}\n\n{body}", prompt, phase="independent_first_pass", max_tokens=3500)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(args.max_parallel, len(TASK_AGENTS)))) as pool:
        for future in concurrent.futures.as_completed([pool.submit(independent_call, a) for a in TASK_AGENTS]):
            try:
                agent_id, response = future.result()
                independent[agent_id] = response
                rt.save(f"independent/{agent_id}.md", response)
            except Exception as exc:
                rt.save("independent/errors.log", f"{type(exc).__name__}: {exc}\n")

    independent_digest = "\n\n".join(f"## {a}\n{v}" for a, v in independent.items())
    plan = rt.ask("lead", lead_system(), f"{task_context}\n\nYOUR PLAN v0:\n{plan}\n\nINDEPENDENT SPECIALIST APPROACHES:\n{independent_digest}\n\nCompare 2-4 viable alternatives using the same criteria. Preserve the best features and revise your working plan. Return the new complete working plan as Markdown, plus a short alternative comparison.", phase="alternative_plan_synthesis", max_tokens=6000)
    rt.save("plan-v1.md", plan)

    agent_history: dict[str, list[str]] = {a: [] for a in TASK_AGENTS}
    debate_events: list[str] = []
    for round_no in range(1, args.rounds + 1):
        for agent_id in TASK_AGENTS:
            if agent_id not in independent:
                debate_events.append(f"{agent_id} skipped: independent agent call failed; separate agent unavailable.\n")
                continue
            desc, body = read_agent(agent_id)
            prior = "\n\n".join(agent_history[agent_id][-4:])
            challenge_prompt = f"{task_context}\n\nCURRENT LEAD PLAN (round {round_no}):\n{plan}\n\nYOUR INDEPENDENT ANALYSIS:\n{independent[agent_id]}\n\nYOUR PREVIOUS EXCHANGE(S):\n{prior or 'None.'}\n\nNow challenge the current plan directly. Identify the strongest concrete weakness, evidence or reasoning, a better alternative, risks created by your change, and a falsifier. Do not repeat earlier objections unless the revised plan still contains them."
            challenge = rt.ask(agent_id, f"You are {agent_id}. {desc}\n\n{body}", challenge_prompt, phase=f"round_{round_no}_challenge", max_tokens=3500)
            prior_lead_decisions = "\n\n".join(lead_decision_log)[-12000:] or "No prior specialist exchanges."
            lead_reply = rt.ask("lead", lead_system(), f"{task_context}\n\nPRIOR LEAD DECISION LOG (compressed from this same Lead's earlier exchanges):\n{prior_lead_decisions}\n\nCURRENT PLAN:\n{plan}\n\n{agent_id} CHALLENGE:\n{challenge}\n\nRespond directly. First steelman the objection, then assess evidence, accept/reject/defer specific parts, and revise the plan where justified. Return the updated full plan and rationale.", phase=f"round_{round_no}_lead_reply", max_tokens=5000)
            rebuttal = rt.ask(agent_id, f"You are {agent_id}. {desc}\n\n{body}", f"Your challenge:\n{challenge}\n\nLead's response and revised plan:\n{lead_reply}\n\nAssess the Lead's reply. Rebut unresolved or newly introduced problems only. If resolved, explicitly say so. Identify residual uncertainty and any evidence that would change your mind.", phase=f"round_{round_no}_rebuttal", max_tokens=3000)
            resolution = rt.ask("lead", lead_system(), f"{task_context}\n\nCURRENT PLAN BEFORE RESOLUTION:\n{lead_reply}\n\nSPECIALIST REBUTTAL:\n{rebuttal}\n\nResolve this bilateral exchange. Update the current plan only where warranted. Explicitly preserve unresolved dissent and state the decision on the objection.", phase=f"round_{round_no}_lead_resolution", max_tokens=5000)
            plan = resolution
            lead_decision_log.append(f"Round {round_no} — {agent_id}: challenge={challenge[:900]} | Lead disposition and revised plan={resolution[:1800]}")
            exchange = f"# Round {round_no} — {agent_id}\n\n## Challenge\n{challenge}\n\n## Lead response\n{lead_reply}\n\n## Same-agent rebuttal\n{rebuttal}\n\n## Lead resolution and current plan\n{resolution}\n"
            agent_history[agent_id].extend(["CHALLENGE:\n" + challenge, "LEAD RESPONSE:\n" + lead_reply, "REBUTTAL:\n" + rebuttal, "LEAD RESOLUTION:\n" + resolution])
            debate_events.append(exchange)
            rt.save(f"debate/round-{round_no}/{agent_id}.md", exchange)
            rt.save(f"checkpoints/current-plan-round-{round_no}-{agent_id}.md", plan)

    rt.save("debate/full-log.md", "\n\n---\n\n".join(debate_events))
    rt.save("candidate-plan.md", plan)

    # Blind judges receive no agent names, votes, debate logs, or Lead rationale.
    judge_findings: dict[str, str] = {}
    judge_prompt = f"ORIGINAL TASK:\n{task_context}\n\nCANDIDATE PLAN:\n{plan}\n\nAudit only the candidate. You have not seen its debate. Report blockers, factual/logic gaps, unsupported claims, implementation omissions, safety/risk issues, tests required, and PASS / CONDITIONAL / FAIL. Do not infer what other agents thought."
    def judge_call(judge_id: str) -> tuple[str, str]:
        desc, body = read_agent(judge_id)
        return judge_id, rt.ask(judge_id, f"You are an independent blind auditor. {desc}\n\n{body}", judge_prompt, phase="blind_audit", max_tokens=3500)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for future in concurrent.futures.as_completed([pool.submit(judge_call, j) for j in JUDGES]):
            try:
                judge_id, response = future.result()
                judge_findings[judge_id] = response
                rt.save(f"judges/{judge_id}.md", response)
            except Exception as exc:
                rt.save("judges/errors.log", f"{type(exc).__name__}: {exc}\n")

    judge_digest = "\n\n".join(f"## {j}\n{v}" for j, v in judge_findings.items())
    final_plan = rt.ask("lead", lead_system(), f"{task_context}\n\nLEAD DECISION HISTORY:\n{chr(10).join(lead_decision_log)[-12000:]}\n\nCANDIDATE PLAN:\n{plan}\n\nBLIND JUDGE FINDINGS:\n{judge_digest}\n\nResolve each finding. Revise the plan for valid findings. Preserve unresolved risk. Return final plan, decision GO / CONDITIONAL / NO-GO, residual dissent, confidence rationale, next steps, stop conditions.", phase="final_synthesis", max_tokens=6000)
    rt.save("final-plan.md", final_plan)

    _, meta_body = read_agent(META)
    meta = rt.ask(META, f"You are an independent process Meta-Evaluator.\n\n{meta_body}", f"Review the execution process only. Inspect this transcript:\n{''.join(debate_events)}\n\nIndependent agent coverage: {len(independent)}/10. Blind judges completed: {len(judge_findings)}/3.\n\nIdentify repetition, missing stages, weak evidence handling, whether round two added value, resource inefficiency, and benchmark proposals. You cannot change the final plan or claim it is correct.", phase="meta_evaluation", max_tokens=3500)
    rt.save("meta-evaluation.md", meta)

    if args.evolution_review:
        evolution_desc, evolution_body = read_agent(EVOLUTION_LEAD)
        proposal = rt.ask(EVOLUTION_LEAD, f"You are the Evolution Lead. {evolution_desc}\n\n{evolution_body}", f"Review the completed PolyThink run and propose the smallest measurable system improvement.\n\nMeta-evaluation:\n{meta}\n\nDebate log summary:\n{''.join(debate_events)[-22000:]}\n\nReturn a candidate proposal, root-cause hypothesis, exact target, benchmark/holdout/regression tests, expected benefit, risks, and rollback plan. Proposal only; do not modify system files.", phase="evolution_initial_proposal", max_tokens=4500)
        evo_log = []
        for agent_id in EVOLUTION_AGENTS:
            desc, body = read_agent(agent_id)
            challenge = rt.ask(agent_id, f"You are {agent_id}. {desc}\n\n{body}", f"Review this candidate system-improvement proposal adversarially.\n\n{proposal}\n\nIdentify the strongest flaw, evidence needed, improvement, regression risks, and falsifier.", phase="evolution_challenge", max_tokens=2500)
            lead_reply = rt.ask(EVOLUTION_LEAD, f"You are the Evolution Lead.\n\n{evolution_body}", f"Current proposal:\n{proposal}\n\n{agent_id} challenge:\n{challenge}\n\nSteelman and answer it, then revise the proposal where justified. Do not authorize promotion.", phase="evolution_lead_reply", max_tokens=3500)
            rebuttal = rt.ask(agent_id, f"You are {agent_id}.\n\n{body}", f"Your challenge:\n{challenge}\n\nEvolution Lead response:\n{lead_reply}\n\nRebut unresolved issues; otherwise state what is resolved and what remains uncertain.", phase="evolution_rebuttal", max_tokens=2000)
            resolution = rt.ask(EVOLUTION_LEAD, f"You are the Evolution Lead.\n\n{evolution_body}", f"Proposal:\n{lead_reply}\n\nSpecialist rebuttal:\n{rebuttal}\n\nResolve and update proposal. Recommendation must be test_candidate, needs_more_evidence, or keep_current. No promotion.", phase="evolution_resolution", max_tokens=3500)
            proposal = resolution
            evo_log.append(f"# {agent_id}\n## Challenge\n{challenge}\n## Lead response\n{lead_reply}\n## Rebuttal\n{rebuttal}\n## Resolution\n{resolution}")
        rt.save("evolution/proposal.md", proposal)
        rt.save("evolution/council-log.md", "\n\n---\n\n".join(evo_log))

    report = {
        "version": "14.0.0", "session_id": session.name, "status": "completed" if len(independent) == 10 and len(judge_findings) == 3 else "completed_with_disclosed_gaps",
        "independent_agents_completed": len(independent), "expected_independent_agents": 10,
        "blind_judges_completed": len(judge_findings), "expected_blind_judges": 3,
        "rounds_completed": args.rounds, "evolution_review_requested": args.evolution_review,
        "calls": rt.calls,
        "note": "Provider calls are separate stateless requests with transcript-reconstructed continuity, not native persistent agent sessions.",
    }
    rt.save("run-report.json", json.dumps(report, indent=2))
    rt.save("run-report.md", f"# PolyThink V14 Run\n\n- Independent agents: {len(independent)}/10\n- Blind judges: {len(judge_findings)}/3\n- Debate rounds: {args.rounds}\n- Evolution review: {args.evolution_review}\n- Provider calls: {len(rt.calls)}\n- Continuity: reconstructed from saved transcript for each stateless provider request\n")
    print(f"Session complete: {session}")
    return session


def main() -> int:
    args = parse_args()
    try:
        session = run(args)
        print(f"Final plan: {session / 'final-plan.md'}")
        return 0
    except (ProviderError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"PolyThink runtime error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
