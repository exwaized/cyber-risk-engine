const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export type AttackType = 'ransomware' | 'data_breach' | 'supply_chain' | 'ddos' | 'insider_threat' | 'phishing'

export interface QueryRequest {
  vendor_id: string
  attack_type: AttackType
  financial_assumptions?: {
    hourly_downtime_cost?: number
    recovery_cost_multiplier?: number
    legal_penalty_rate?: number
    ransom_payment_estimate?: number
    revenue_at_risk_per_hour?: number
  }
}

export interface ImpactNode {
  node_id: string; name: string; node_type: string
  propagation_probability: number; hop_distance: number
  estimated_downtime_hours: number | null
}

export interface RiskScore {
  node_id: string; severity: number; exploit_likelihood: number
  operational_criticality: number; propagation_probability: number
  composite_score: number; rationale: string
}

export interface FinancialLineItem { category: string; p50: number; p90: number; p99: number }

export interface FinancialReport {
  line_items: FinancialLineItem[]; total_p50: number; total_p90: number; total_p99: number; currency: string
}

export interface CoverageItem {
  policy_id: string; carrier: string; coverage_type: string
  covered_amount: number; exclusions_triggered: string[]; is_applicable: boolean
}

export interface CoverageReport {
  total_insured: number; total_uninsured: number; coverage_gap_pct: number
  items: CoverageItem[]; gap_summary: string
}

export interface MitigationAction {
  priority: number; action: string; rationale: string; estimated_cost: string; timeline: string
}

export interface CitedChunk {
  document_id: string; source_name: string; source_type: string
  excerpt: string; page_number: number | null; confidence: number
}

export interface ExecReport {
  executive_summary: string; incident_scope: string; impact_analysis: string
  financial_position: string; insurance_position: string
  recommended_actions: MitigationAction[]; citations: CitedChunk[]
}

export interface QueryResponse {
  run_id: string; status: string; vendor_id: string; attack_type: string
  propagation_chain: ImpactNode[]; blast_radius: number
  risk_scores: Record<string, RiskScore>
  financial_breakdown: FinancialReport | null
  coverage_analysis: CoverageReport | null
  executive_report: ExecReport | null
  citations: CitedChunk[]; errors: string[]; duration_seconds: number
}

export interface GraphData {
  nodes: { id: string; label: string; node_type: string; properties: Record<string, unknown> }[]
  edges: { source: string; target: string; relationship: string }[]
}

export async function runQuery(req: QueryRequest): Promise<QueryResponse> {
  const res = await fetch(`${API}/api/v1/query`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function fetchSubgraph(vendorId: string): Promise<GraphData> {
  const res = await fetch(`${API}/api/v1/graph/subgraph/${vendorId}`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function fetchHealth() {
  const res = await fetch(`${API}/api/v1/health`)
  return res.json()
}

export const VENDORS = [
  { id: 'vendor_acme',   name: 'ACME Cloud Solutions' },
  { id: 'vendor_bolt',   name: 'Bolt Payment Gateway' },
  { id: 'vendor_nexus',  name: 'Nexus Identity Provider' },
  { id: 'vendor_sigma',  name: 'Sigma Data Systems' },
  { id: 'vendor_terra',  name: 'Terra Infrastructure' },
  { id: 'vendor_crest',  name: 'Crest Analytics' },
  { id: 'vendor_orbit',  name: 'Orbit Communications' },
  { id: 'vendor_prism',  name: 'Prism Backup Services' },
  { id: 'vendor_vertex', name: 'Vertex AI Platform' },
  { id: 'vendor_alpine', name: 'Alpine Security Tools' },
]

export function fmt(n: number) {
  if (n >= 1_000_000) return `$${(n/1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `$${(n/1_000).toFixed(0)}K`
  return `$${n.toFixed(0)}`
}

export function riskColor(score: number) {
  if (score >= 8) return '#ef4444'
  if (score >= 6) return '#f59e0b'
  if (score >= 4) return '#3b82f6'
  return '#10b981'
}
