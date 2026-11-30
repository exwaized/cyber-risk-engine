"""
agents/state.py - Shared LangGraph AgentState TypedDict.
"""
from __future__ import annotations
from typing import TypedDict, Any
from api.schemas import (
    CitedChunk, ImpactNode, RiskScore,
    FinancialAssumptions, FinancialReport,
    CoverageReport, ExecReport,
)


class AgentState(TypedDict):
    # Input
    query: str
    affected_vendor_id: str
    attack_type: str
    financial_assumptions: FinancialAssumptions

    # Retrieval
    retrieved_docs: list[CitedChunk]
    graph_context: dict[str, Any]

    # Web intelligence (Tavily)
    web_intelligence: list[dict]

    # Dependency propagation
    propagation_chain: list[ImpactNode]
    blast_radius: int

    # Risk scoring
    risk_scores: dict[str, RiskScore]

    # Financial
    financial_breakdown: FinancialReport | None

    # Insurance
    coverage_analysis: CoverageReport | None

    # Report
    executive_report: ExecReport | None

    # Meta
    errors: list[str]
    needed_specialists: list[str]      # supervisor's execution plan for this query
    completed_specialists: list[str]   # what's already run and validated
    confidence_scores: dict[str, float]  # per-specialist output quality score
    retry_counts: dict[str, int]       # tracks retries to enforce max-retry cap
    iteration: int                     # loop guard — supervisor turn counter
    requires_human_review: bool        # blast-radius escalation flag
    supervisor_reasoning: str          # audit trail of every routing decision
    next_node: str                     # supervisor writes here; conditional edge reads it
