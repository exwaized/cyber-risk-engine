"""
workflows/propagation_workflow.py — Hub-and-spoke LangGraph orchestration.
Supervisor is the sole router. All specialists return to supervisor after execution.
"""
from __future__ import annotations
import time
import uuid
import structlog
from typing import Callable, Awaitable
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver  # required for human-in-loop interrupt
from langgraph.types import interrupt

from agents.state import AgentState
from agents.supervisor_agent import supervisor_agent
from agents.retrieval_agent import retrieval_agent
from agents.web_research_agent import web_research_agent
from agents.dependency_propagation_agent import dependency_propagation_agent
from agents.cyber_risk_scoring_agent import cyber_risk_scoring_agent
from agents.financial_exposure_agent import financial_exposure_agent
from agents.insurance_coverage_agent import insurance_coverage_agent
from agents.executive_reporting_agent import executive_reporting_agent
from api.schemas import QueryRequest, QueryResponse, FinancialAssumptions

logger = structlog.get_logger(__name__)


# --- Routing function — conditional edge reads next_node from state ---
def _route_from_supervisor(state: AgentState) -> str:
    """Supervisor writes next_node; this function surfaces it to LangGraph's router."""
    return state.get("next_node", "finalize")


# --- Thin completion wrapper — marks specialist as done without touching its internals ---
def _wrap_specialist(
    agent_fn: Callable[[AgentState], Awaitable[AgentState]],
    specialist_name: str,
) -> Callable[[AgentState], Awaitable[AgentState]]:
    """
    Wraps each specialist so it appends its own name to completed_specialists on return.
    Supervisor reads this list to know what's been run — no changes to specialist code needed.
    """
    async def wrapper(state: AgentState) -> AgentState:
        # Step 1: run the actual specialist
        result = await agent_fn(state)

        # Step 2: mark complete — deduplicated append
        completed = list(result.get("completed_specialists", []))
        if specialist_name not in completed:
            completed.append(specialist_name)

        return {**result, "completed_specialists": completed}

    wrapper.__name__ = agent_fn.__name__  # preserves name in LangGraph viz/logs
    return wrapper


# --- Human-in-loop node — pauses graph, awaiting analyst approval ---
async def human_review_node(state: AgentState) -> AgentState:
    """
    Interrupt point. LangGraph checkpointer persists full state here.
    Graph resumes from this exact point when analyst calls .update_state() externally.
    """
    interrupt(
        f"HIGH SEVERITY: Blast radius = {state['blast_radius']} vendors affected. "
        "Analyst approval required to continue full assessment."
    )
    # Execution resumes here post-approval — clear the flag so supervisor doesn't re-escalate
    return {**state, "requires_human_review": False}


def _build_graph() -> StateGraph:
    g = StateGraph(AgentState)

    # --- Register supervisor ---
    g.add_node("supervisor", supervisor_agent)

    # --- Register wrapped specialists (thin wrapper, zero internal changes) ---
    g.add_node("retrieve_documents",          _wrap_specialist(retrieval_agent, "retrieve_documents"))
    g.add_node("research_web_intelligence",   _wrap_specialist(web_research_agent, "research_web_intelligence"))
    g.add_node("propagate_dependencies",      _wrap_specialist(dependency_propagation_agent, "propagate_dependencies"))
    g.add_node("score_cyber_risk",            _wrap_specialist(cyber_risk_scoring_agent, "score_cyber_risk"))
    g.add_node("estimate_financial_exposure", _wrap_specialist(financial_exposure_agent, "estimate_financial_exposure"))
    g.add_node("analyze_insurance_coverage",  _wrap_specialist(insurance_coverage_agent, "analyze_insurance_coverage"))
    g.add_node("generate_executive_report",   _wrap_specialist(executive_reporting_agent, "generate_executive_report"))
    g.add_node("human_review",                human_review_node)

    # --- Entry point is now supervisor, not a specialist ---
    g.set_entry_point("supervisor")

    # --- Supervisor conditional edge — all routing decisions live here ---
    g.add_conditional_edges(
        "supervisor",
        _route_from_supervisor,
        {
            "retrieve_documents":          "retrieve_documents",
            "research_web_intelligence":   "research_web_intelligence",
            "propagate_dependencies":      "propagate_dependencies",
            "score_cyber_risk":            "score_cyber_risk",
            "estimate_financial_exposure": "estimate_financial_exposure",
            "analyze_insurance_coverage":  "analyze_insurance_coverage",
            "generate_executive_report":   "generate_executive_report",
            "human_review":                "human_review",
            "finalize":                    END,
        }
    )

    # --- Hub-and-spoke: every specialist routes BACK to supervisor, not forward ---
    for node in [
        "retrieve_documents",
        "research_web_intelligence",
        "propagate_dependencies",
        "score_cyber_risk",
        "estimate_financial_exposure",
        "analyze_insurance_coverage",
        "generate_executive_report",
    ]:
        g.add_edge(node, "supervisor")

    # --- Human review always returns to supervisor (analyst approved → continue) ---
    g.add_edge("human_review", "supervisor")

    # MemorySaver checkpointer required — without it, interrupt() has nowhere to persist state
    return g.compile(checkpointer=MemorySaver())


_workflow = _build_graph()


async def run_propagation_workflow(request: QueryRequest) -> QueryResponse:
    run_id = str(uuid.uuid4())
    t_start = time.perf_counter()
    logger.info("workflow.start", run_id=run_id, vendor=request.vendor_id)

    initial_state: AgentState = {
        # --- existing fields ---
        "query": (
            f"{request.attack_type} attack on vendor {request.vendor_id}. "
            "What are the downstream impacts, financial losses, and insurance gaps?"
        ),
        "affected_vendor_id": request.vendor_id,
        "attack_type": request.attack_type,
        "financial_assumptions": request.financial_assumptions,
        "retrieved_docs": [],
        "graph_context": {},
        "web_intelligence": [],
        "propagation_chain": [],
        "blast_radius": 0,
        "risk_scores": {},
        "financial_breakdown": None,
        "coverage_analysis": None,
        "executive_report": None,
        "errors": [],

        # --- supervisor control plane (all zeroed at start) ---
        "needed_specialists": [],
        "completed_specialists": [],
        "confidence_scores": {},
        "retry_counts": {},
        "iteration": 0,
        "requires_human_review": False,
        "supervisor_reasoning": "",
        "next_node": "",
    }

    # thread_id required by MemorySaver checkpointer — ties state to this run
    config = {"configurable": {"thread_id": run_id}}
    final_state: AgentState = await _workflow.ainvoke(initial_state, config=config)

    duration = round(time.perf_counter() - t_start, 2)
    logger.info(
        "workflow.complete",
        run_id=run_id,
        duration_s=duration,
        supervisor_iterations=final_state.get("iteration"),
        specialists_run=final_state.get("completed_specialists"),
        errors=len(final_state.get("errors", [])),
    )
    logger.info(
        "workflow.specialists_invoked",
        count=len(final_state.get("completed_specialists", [])),
        specialists=final_state.get("completed_specialists"),
    )

    return QueryResponse(
        run_id=run_id,
        status="complete" if not final_state.get("errors") else "partial",
        vendor_id=request.vendor_id,
        attack_type=request.attack_type,
        propagation_chain=final_state.get("propagation_chain", []),
        blast_radius=final_state.get("blast_radius", 0),
        risk_scores=final_state.get("risk_scores", {}),
        financial_breakdown=final_state.get("financial_breakdown"),
        coverage_analysis=final_state.get("coverage_analysis"),
        executive_report=final_state.get("executive_report"),
        citations=final_state.get("retrieved_docs", []),
        errors=final_state.get("errors", []),
        duration_seconds=duration,
    )