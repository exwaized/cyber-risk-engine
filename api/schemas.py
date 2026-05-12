"""
api/schemas.py - All Pydantic v2 models for request/response contracts.
"""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field
from enum import Enum


# ── Enums ────────────────────────────────────────────────────────────────────

class AttackType(str, Enum):
    RANSOMWARE = "ransomware"
    DATA_BREACH = "data_breach"
    SUPPLY_CHAIN = "supply_chain"
    DDoS = "ddos"
    INSIDER_THREAT = "insider_threat"
    PHISHING = "phishing"

class DocumentType(str, Enum):
    INCIDENT_REPORT = "incident_report"
    RANSOMWARE_REPORT = "ransomware_report"
    VENDOR_CONTRACT = "vendor_contract"
    INSURANCE_POLICY = "insurance_policy"
    SOC2_REPORT = "soc2_report"
    SEC_FILING = "sec_filing"
    MITRE_ATTACK = "mitre_attack"
    SECURITY_POLICY = "security_policy"


# ── Shared sub-models ─────────────────────────────────────────────────────────

class CitedChunk(BaseModel):
    document_id: str
    source_name: str
    source_type: str
    excerpt: str
    page_number: int | None = None
    confidence: float = Field(ge=0.0, le=1.0)

class ImpactNode(BaseModel):
    node_id: str
    name: str
    node_type: str          # Vendor | Application | BusinessUnit | etc.
    propagation_probability: float = Field(ge=0.0, le=1.0)
    hop_distance: int
    estimated_downtime_hours: float | None = None

class RiskScore(BaseModel):
    node_id: str
    severity: float = Field(ge=0.0, le=10.0)
    exploit_likelihood: float = Field(ge=0.0, le=1.0)
    operational_criticality: float = Field(ge=0.0, le=10.0)
    propagation_probability: float = Field(ge=0.0, le=1.0)
    composite_score: float = Field(ge=0.0, le=10.0)
    rationale: str

class FinancialAssumptions(BaseModel):
    hourly_downtime_cost: float = 50_000.0
    recovery_cost_multiplier: float = 2.5
    legal_penalty_rate: float = 0.02
    ransom_payment_estimate: float = 500_000.0
    revenue_at_risk_per_hour: float = 100_000.0
    simulation_iterations: int = 1000

class FinancialLineItem(BaseModel):
    category: str
    p50: float
    p90: float
    p99: float

class FinancialReport(BaseModel):
    line_items: list[FinancialLineItem]
    total_p50: float
    total_p90: float
    total_p99: float
    currency: str = "USD"
    assumptions: FinancialAssumptions

class CoverageItem(BaseModel):
    policy_id: str
    carrier: str
    coverage_type: str
    covered_amount: float
    exclusions_triggered: list[str]
    is_applicable: bool

class CoverageReport(BaseModel):
    total_insured: float
    total_uninsured: float
    coverage_gap_pct: float
    items: list[CoverageItem]
    gap_summary: str

class MitigationAction(BaseModel):
    priority: int           # 1 = highest
    action: str
    rationale: str
    estimated_cost: str
    timeline: str

class ExecReport(BaseModel):
    executive_summary: str
    incident_scope: str
    impact_analysis: str
    financial_position: str
    insurance_position: str
    recommended_actions: list[MitigationAction]
    citations: list[CitedChunk]


# ── Request / Response models ─────────────────────────────────────────────────

class QueryRequest(BaseModel):
    vendor_id: str
    attack_type: AttackType
    financial_assumptions: FinancialAssumptions = Field(default_factory=FinancialAssumptions)

class QueryResponse(BaseModel):
    run_id: str
    status: str
    vendor_id: str
    attack_type: str
    propagation_chain: list[ImpactNode]
    blast_radius: int
    risk_scores: dict[str, RiskScore]
    financial_breakdown: FinancialReport
    coverage_analysis: CoverageReport
    executive_report: ExecReport
    citations: list[CitedChunk]
    errors: list[str]
    duration_seconds: float

class IngestRequest(BaseModel):
    document_type: DocumentType
    file_base64: str | None = None
    file_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

class IngestResponse(BaseModel):
    document_id: str
    chunks_created: int
    status: str

class GraphNode(BaseModel):
    id: str
    label: str
    node_type: str
    properties: dict[str, Any]

class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str

class SubgraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]

class HealthResponse(BaseModel):
    status: str
    neo4j: str
    postgres: str
    openai: str
