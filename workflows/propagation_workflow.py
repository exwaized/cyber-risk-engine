"""
workflows/propagation_workflow.py - LangGraph state machine orchestrating all agents.
"""
from __future__ import annotations
import time
import uuid
import structlog
from langgraph.graph import StateGraph, END

from agents.state import AgentState
from agents.retrieval_agent import retrieval_agent
from agents.dependency_propagation_agent import dependency_propagation_agent
from agents.cyber_risk_scoring_agent import cyber_risk_scoring_agent
from agents.financial_exposure_agent import financial_exposure_agent
from agents.insurance_coverage_agent import insurance_coverage_agent
from agents.executive_reporting_agent import executive_reporting_agent
from api.schemas import QueryRequest, QueryResponse, FinancialAssumptions

logger = structlog.get_logger(__name__)


def _build_graph() -> StateGraph:
    g = StateGraph(AgentState)

    g.add_node("retrieve_documents", retrieval_agent)
    g.add_node("propagate_dependencies", dependency_propagation_agent)
    g.add_node("score_cyber_risk", cyber_risk_scoring_agent)
    g.add_node("estimate_financial_exposure", financial_exposure_agent)
    g.add_node("analyze_insurance_coverage", insurance_coverage_agent)
    g.add_node("generate_executive_report", executive_reporting_agent)

    g.set_entry_point("retrieve_documents")
    g.add_edge("retrieve_documents", "propagate_dependencies")
    g.add_edge("propagate_dependencies", "score_cyber_risk")
    g.add_edge("score_cyber_risk", "estimate_financial_exposure")
    g.add_edge("estimate_financial_exposure", "analyze_insurance_coverage")
    g.add_edge("analyze_insurance_coverage", "generate_executive_report")
    g.add_edge("generate_executive_report", END)

    return g.compile()


_workflow = _build_graph()


async def run_propagation_workflow(request: QueryRequest) -> QueryResponse:
    """
    Entry point: builds initial AgentState, runs full LangGraph workflow,
    returns QueryResponse.
    """
    run_id = str(uuid.uuid4())
    t_start = time.perf_counter()
    logger.info("workflow.start", run_id=run_id, vendor=request.vendor_id)

    initial_state: AgentState = {
        "query": (
            f"{request.attack_type} attack on vendor {request.vendor_id}. "
            "What are the downstream impacts, financial losses, and insurance gaps?"
        ),
        "affected_vendor_id": request.vendor_id,
        "attack_type": request.attack_type,
        "financial_assumptions": request.financial_assumptions,
        "retrieved_docs": [],
        "graph_context": {},
        "propagation_chain": [],
        "blast_radius": 0,
        "risk_scores": {},
        "financial_breakdown": None,
        "coverage_analysis": None,
        "executive_report": None,
        "errors": [],
    }

    final_state: AgentState = await _workflow.ainvoke(initial_state)
    duration = round(time.perf_counter() - t_start, 2)

    logger.info(
        "workflow.complete",
        run_id=run_id,
        duration_s=duration,
        errors=len(final_state.get("errors", [])),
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
