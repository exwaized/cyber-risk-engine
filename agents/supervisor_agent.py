"""
agents/supervisor_agent.py — Supervisor node.
Hub of the hub-and-spoke topology. Every specialist routes back here.
Decides: next specialist | retry | escalate to human | finalize.
"""
from __future__ import annotations
import json
import structlog
from openai import AsyncOpenAI
from langgraph.types import interrupt
from agents.state import AgentState

logger = structlog.get_logger(__name__)

# --- Client — matches every other agent in codebase ---
_client = AsyncOpenAI()
MODEL = "gpt-4.1"

# --- Config ---
BLAST_RADIUS_ESCALATION_THRESHOLD = 50  # vendors affected before human-in-loop fires
MAX_ITERATIONS = 12                     # hard loop guard — prevents infinite supervisor ping-pong
MAX_RETRIES_PER_SPECIALIST = 2          # per-specialist retry cap before logging and moving on

# Full default pipeline — all specialists in execution order
DEFAULT_SPECIALISTS: list[str] = [
    "retrieve_documents",
    "research_web_intelligence",
    "propagate_dependencies",
    "score_cyber_risk",
    "estimate_financial_exposure",
    "analyze_insurance_coverage",
    "generate_executive_report",
]


async def _classify_query(query: str) -> list[str]:
    """
    LLM-based intent classifier — determines which specialists this query needs.
    JSON mode enforced — same pattern as existing agents' structured output calls.
    Gracefully degrades to full DEFAULT_SPECIALISTS pipeline on failure.
    """
    try:
        response = await _client.chat.completions.create(
            model=MODEL,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a cyber risk query router. "
                        "Given a query, return JSON with key 'specialists' — "
                        "an ordered list from these exact strings: "
                        "retrieve_documents, research_web_intelligence, propagate_dependencies, "
                        "score_cyber_risk, estimate_financial_exposure, analyze_insurance_coverage, "
                        "generate_executive_report. "
                        "Include only the specialists this query requires. "
                        "Always include retrieve_documents when context retrieval is needed. "
                        "Always include research_web_intelligence after retrieve_documents for live threat intel. "
                        "Always end with generate_executive_report for full assessments. "
                        "Return only the JSON object, no preamble."
                    ),
                },
                {"role": "user", "content": query},
            ],
        )
        result = json.loads(response.choices[0].message.content)
        specialists = result.get("specialists", DEFAULT_SPECIALISTS)
        logger.info("supervisor.intent_classified", specialists=specialists)
        return specialists
    except Exception as e:
        # Classifier failure degrades to full pipeline — pipeline never hard-fails here
        logger.warning("supervisor.classify_failed", error=str(e), fallback="DEFAULT_SPECIALISTS")
        return DEFAULT_SPECIALISTS


def _validate_output(specialist: str, state: AgentState) -> tuple[bool, float]:
    """
    Validates whether a specialist wrote non-empty, valid output to state.
    Returns (is_valid, confidence_score).
    Supervisor uses this to decide: accept output | retry | move on after cap.
    Binary confidence for now — upgrade to probabilistic scoring if needed.
    """
    checks = {
        "retrieve_documents":          lambda s: bool(s.get("retrieved_docs")),
        "research_web_intelligence":   lambda s: s.get("web_intelligence") is not None,
        "propagate_dependencies":      lambda s: bool(s.get("propagation_chain")) and s.get("blast_radius", 0) > 0,
        "score_cyber_risk":            lambda s: bool(s.get("risk_scores")),
        "estimate_financial_exposure": lambda s: s.get("financial_breakdown") is not None,
        "analyze_insurance_coverage":  lambda s: s.get("coverage_analysis") is not None,
        "generate_executive_report":   lambda s: s.get("executive_report") is not None,
    }
    check_fn = checks.get(specialist)
    if not check_fn:
        # Unknown specialist — don't block pipeline, assume valid
        return True, 1.0

    is_valid = check_fn(state)
    confidence = 1.0 if is_valid else 0.0
    return is_valid, confidence


async def supervisor_agent(state: AgentState) -> AgentState:
    """
    Supervisor node — called on every cycle of the hub-and-spoke loop.
    Reads state, decides next action, writes next_node.
    Conditional edge in propagation_workflow.py reads next_node and routes accordingly.

    Decision priority (in order):
      1. First entry → classify query, initialise control plane, route to first specialist
      2. Loop guard → force finalize if MAX_ITERATIONS exceeded
      3. Validate last specialist → retry if invalid and retries remain, else log error and continue
      4. Blast-radius escalation → human-in-loop interrupt if threshold exceeded
      5. Pending specialists remain → route to next
      6. All done → finalize
    """

    # ── Step 1: First entry — initialise supervisor control plane ──────────────
    iteration = state.get("iteration", 0)

    if iteration == 0:
        needed = await _classify_query(state["query"])
        logger.info("supervisor.init", needed_specialists=needed)
        return {
            **state,
            "needed_specialists": needed,
            "completed_specialists": [],
            "confidence_scores": {},
            "retry_counts": {},
            "iteration": 0,
            "requires_human_review": False,
            "supervisor_reasoning": f"Initialised. Execution plan: {needed}",
            "next_node": needed[0],  # immediately dispatch to first specialist
        }

    # ── Step 2: Increment iteration counter and enforce loop guard ─────────────
    iteration += 1
    if iteration > MAX_ITERATIONS:
        logger.warning("supervisor.loop_guard_triggered", iteration=iteration)
        return {
            **state,
            "iteration": iteration,
            "next_node": "finalize",
            "supervisor_reasoning": (
                f"Loop guard triggered at iteration {iteration} — forcing finalize with partial results"
            ),
        }

    # ── Step 3: Validate last specialist's output — retry or continue ──────────
    completed = list(state.get("completed_specialists", []))
    retry_counts = dict(state.get("retry_counts", {}))
    confidence_scores = dict(state.get("confidence_scores", {}))
    errors = list(state.get("errors", []))

    if completed:
        last = completed[-1]
        is_valid, confidence = _validate_output(last, state)
        confidence_scores[last] = confidence

        if not is_valid:
            retries = retry_counts.get(last, 0)

            if retries < MAX_RETRIES_PER_SPECIALIST:
                # Pop from completed, re-route to same specialist
                retry_counts[last] = retries + 1
                completed = completed[:-1]
                logger.warning(
                    "supervisor.retry",
                    specialist=last,
                    attempt=retries + 1,
                    max=MAX_RETRIES_PER_SPECIALIST,
                )
                return {
                    **state,
                    "completed_specialists": completed,
                    "retry_counts": retry_counts,
                    "confidence_scores": confidence_scores,
                    "iteration": iteration,
                    "errors": errors,
                    "next_node": last,
                    "supervisor_reasoning": (
                        f"Output validation failed for {last} — "
                        f"retry {retries + 1}/{MAX_RETRIES_PER_SPECIALIST}"
                    ),
                }
            else:
                # Retries exhausted — log error, don't hard-fail pipeline
                logger.error("supervisor.retry_exhausted", specialist=last)
                errors.append(
                    f"{last} produced invalid output after {MAX_RETRIES_PER_SPECIALIST} retries — skipped"
                )

    # ── Step 4: Blast-radius escalation — human-in-loop interrupt ─────────────
    blast_radius = state.get("blast_radius", 0)
    if (
        blast_radius > BLAST_RADIUS_ESCALATION_THRESHOLD
        and not state.get("requires_human_review")
    ):
        logger.warning("supervisor.escalating_to_human", blast_radius=blast_radius)
        return {
            **state,
            "completed_specialists": completed,
            "confidence_scores": confidence_scores,
            "retry_counts": retry_counts,
            "iteration": iteration,
            "errors": errors,
            "requires_human_review": True,
            "next_node": "human_review",
            "supervisor_reasoning": (
                f"Blast radius {blast_radius} exceeds threshold {BLAST_RADIUS_ESCALATION_THRESHOLD} — "
                "escalating to analyst for sign-off before continuing"
            ),
        }

    # ── Step 5: Route to next pending specialist ───────────────────────────────
    needed = state.get("needed_specialists", DEFAULT_SPECIALISTS)
    pending = [s for s in needed if s not in completed]

    if pending:
        next_specialist = pending[0]
        logger.info(
            "supervisor.routing",
            next=next_specialist,
            remaining=pending[1:],
            iteration=iteration,
        )
        return {
            **state,
            "completed_specialists": completed,
            "confidence_scores": confidence_scores,
            "retry_counts": retry_counts,
            "iteration": iteration,
            "errors": errors,
            "next_node": next_specialist,
            "supervisor_reasoning": (
                f"Routing to {next_specialist}. Remaining: {pending[1:]}"
            ),
        }

    # ── Step 6: All specialists done — finalize ────────────────────────────────
    logger.info(
        "supervisor.finalizing",
        completed=completed,
        total_iterations=iteration,
        errors=len(errors),
    )
    return {
        **state,
        "completed_specialists": completed,
        "confidence_scores": confidence_scores,
        "retry_counts": retry_counts,
        "iteration": iteration,
        "errors": errors,
        "next_node": "finalize",
        "supervisor_reasoning": (
            f"All specialists completed in {iteration} supervisor turns. "
            f"Confidence scores: {confidence_scores}"
        ),
    }