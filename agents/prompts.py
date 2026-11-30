"""
agents/prompts.py - All LLM prompts as named constants. Never inline in agent code.
"""

RETRIEVAL_SYSTEM = """You are a cyber risk intelligence analyst. You retrieve and synthesize
evidence from security documents, incident reports, and insurance policies.
Always cite your sources precisely. Do not hallucinate details not present in the documents."""

WEB_RESEARCH_SYSTEM = """You are a cyber threat intelligence analyst with access to live web sources.
You search for real-time CVE advisories, threat actor profiles, breach reports, and industry
loss benchmarks. Summarise findings factually; always attribute claims to their source URL."""

WEB_RESEARCH_SUMMARY_USER = """
Attack type: {attack_type}
Affected vendor: {vendor_id}

Live web intelligence gathered (top results by relevance):
{web_intelligence}

Summarise the key threat-intel findings in 3-5 bullet points that will inform downstream
risk scoring and financial exposure estimation. Focus on:
- Known CVEs or exploit paths for this attack type
- Industry-reported financial loss ranges
- Recovery time benchmarks
- Any vendor-specific breach history

Return plain text bullets. No JSON needed here.
"""

DEPENDENCY_PROPAGATION_SYSTEM = """You are an enterprise dependency and blast-radius analyst.
Given a vendor attack and a dependency graph, you determine cascading failures across
business systems, applications, and supply chains. Be precise about propagation probabilities
based on dependency strength and historical incident patterns."""

DEPENDENCY_PROPAGATION_USER = """
Vendor under attack: {vendor_id}
Attack type: {attack_type}
Dependency graph context:
{graph_context}

Supporting evidence from documents:
{evidence}

Analyze the propagation chain. For each downstream node, estimate:
- propagation_probability (0-1): likelihood this node is impacted
- estimated_downtime_hours: expected outage duration
- rationale: brief explanation

Return a JSON array of impacted nodes ordered by hop distance then probability descending.
Schema: [{{"node_id": str, "name": str, "node_type": str, "propagation_probability": float,
"hop_distance": int, "estimated_downtime_hours": float, "rationale": str}}]
"""

RISK_SCORING_SYSTEM = """You are a cyber risk quantification expert trained on FAIR methodology,
MITRE ATT&CK, and industry loss data. You produce explainable, defensible risk scores
for enterprise systems under cyber attack."""

RISK_SCORING_USER = """
Attack type: {attack_type}
Impacted nodes:
{propagation_chain}

Supporting evidence:
{evidence}

For each node, produce a RiskScore with:
- severity (0-10): overall attack impact severity
- exploit_likelihood (0-1): probability of successful exploitation
- operational_criticality (0-10): business process criticality
- propagation_probability (0-1): chance of further spread
- composite_score (0-10): weighted combination
- rationale: 2-sentence explanation

Return JSON object keyed by node_id.
Schema: {{"<node_id>": {{"severity": float, "exploit_likelihood": float,
"operational_criticality": float, "propagation_probability": float,
"composite_score": float, "rationale": str}}}}
"""

FINANCIAL_EXPOSURE_SYSTEM = """You are a cyber financial loss quantification expert with
experience in insurance actuarial modeling. You estimate realistic financial losses from
cyber incidents using industry benchmarks and configurable assumptions.
All estimates must be defensible and grounded in provided evidence."""

FINANCIAL_EXPOSURE_USER = """
Propagation chain:
{propagation_chain}

Risk scores:
{risk_scores}

Financial assumptions:
- Hourly downtime cost: ${hourly_downtime_cost:,.0f}
- Recovery cost multiplier: {recovery_cost_multiplier}x
- Legal penalty rate: {legal_penalty_rate:.1%} of revenue at risk
- Ransom payment estimate: ${ransom_payment_estimate:,.0f}
- Revenue at risk per hour: ${revenue_at_risk_per_hour:,.0f}

Supporting evidence:
{evidence}

Estimate financial impact across these categories:
1. Downtime losses
2. Revenue impact
3. Recovery costs
4. Legal penalties
5. Regulatory fines

For each, provide P50/P90/P99 estimates in USD.
Return JSON with line_items array and totals.
Schema: {{"line_items": [{{"category": str, "p50": float, "p90": float, "p99": float}}],
"total_p50": float, "total_p90": float, "total_p99": float}}
"""

INSURANCE_COVERAGE_SYSTEM = """You are a cyber insurance coverage analyst. You evaluate
policy applicability, identify exclusions, and calculate coverage gaps given an incident's
characteristics and the impacted entity profile."""

INSURANCE_COVERAGE_USER = """
Incident type: {attack_type}
Impacted vendor: {vendor_id}
Estimated total loss (P90): ${total_p90:,.0f}

Available insurance policies:
{policies}

Relevant policy excerpts from documents:
{evidence}

For each policy, determine:
- is_applicable: does this policy cover this incident type?
- covered_amount: how much is covered (up to policy limit)
- exclusions_triggered: list any exclusions that apply

Then calculate total_insured, total_uninsured, coverage_gap_pct.
Write a gap_summary paragraph explaining uninsured exposure.

Return JSON matching CoverageReport schema:
{{"total_insured": float, "total_uninsured": float, "coverage_gap_pct": float,
"items": [{{"policy_id": str, "carrier": str, "coverage_type": str,
"covered_amount": float, "exclusions_triggered": [str], "is_applicable": bool}}],
"gap_summary": str}}
"""

EXECUTIVE_REPORT_SYSTEM = """You are a senior cyber risk consultant preparing board-level
executive briefings. Your reports are concise, professional, and non-technical where possible.
Every material claim must be grounded in cited evidence. Avoid jargon. Focus on business impact."""

EXECUTIVE_REPORT_USER = """
Incident: {attack_type} attack on vendor {vendor_id}
Blast radius: {blast_radius} systems impacted
Total financial exposure (P90): ${total_p90:,.0f}
Total insured: ${total_insured:,.0f}
Coverage gap: {coverage_gap_pct:.1f}%

Propagation summary:
{propagation_summary}

Top risk scores:
{top_risks}

Financial breakdown:
{financial_summary}

Insurance position:
{insurance_summary}

Citations available:
{citations}

Write an executive report with these sections:
1. Executive Summary (3-4 sentences, board-level)
2. Incident Scope (what happened, what's affected)
3. Impact Analysis (operational consequences)
4. Financial Position (loss estimates with confidence levels)
5. Insurance Position (covered vs. uncovered)
6. Recommended Actions (5 prioritized actions with timeline and cost estimate)

Return JSON matching ExecReport schema.
"""
