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
