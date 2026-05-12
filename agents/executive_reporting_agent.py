"""
agents/executive_reporting_agent.py - Generates board-ready executive reports.
"""
from __future__ import annotations
import json, time
import structlog
from openai import AsyncOpenAI
from agents.state import AgentState
from agents.prompts import EXECUTIVE_REPORT_SYSTEM, EXECUTIVE_REPORT_USER
from api.schemas import ExecReport, MitigationAction, CitedChunk

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
MODEL = "gpt-4.1"


async def executive_reporting_agent(state: AgentState) -> AgentState:
    logger.info("executive_reporting_agent.start")
    errors = list(state.get("errors", []))

    try:
        fb = state.get("financial_breakdown")
        ca = state.get("coverage_analysis")
        chain = state.get("propagation_chain", [])
        scores = state.get("risk_scores", {})

        top_risks = sorted(scores.values(), key=lambda r: r.composite_score, reverse=True)[:5]
        citations = state.get("retrieved_docs", [])

        prompt = EXECUTIVE_REPORT_USER.format(
            attack_type=state["attack_type"],
            vendor_id=state["affected_vendor_id"],
            blast_radius=state.get("blast_radius", 0),
            total_p90=fb.total_p90 if fb else 0,
            total_insured=ca.total_insured if ca else 0,
            coverage_gap_pct=ca.coverage_gap_pct if ca else 100.0,
            propagation_summary=json.dumps([n.model_dump() for n in chain[:10]], indent=2)[:3000],
            top_risks=json.dumps([r.model_dump() for r in top_risks], indent=2)[:2000],
            financial_summary=json.dumps(fb.model_dump() if fb else {}, indent=2)[:2000],
            insurance_summary=json.dumps(ca.model_dump() if ca else {}, indent=2)[:2000],
            citations="\n".join(f"- [{c.source_name}]: {c.excerpt[:100]}" for c in citations),
        )

        t0 = time.perf_counter()
        response = await _client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": EXECUTIVE_REPORT_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        logger.info("executive_reporting_agent.llm_call", latency_s=round(time.perf_counter()-t0, 2))

        raw = json.loads(response.choices[0].message.content)

        # Normalize recommended_actions
        actions = []
        for i, a in enumerate(raw.get("recommended_actions", []), 1):
            if isinstance(a, str):
                actions.append(MitigationAction(
                    priority=i, action=a, rationale="",
                    estimated_cost="TBD", timeline="TBD"
                ))
            else:
                actions.append(MitigationAction(priority=i, **{k: v for k, v in a.items() if k != "priority"}))

        report = ExecReport(
            executive_summary=raw.get("executive_summary", ""),
            incident_scope=raw.get("incident_scope", ""),
            impact_analysis=raw.get("impact_analysis", ""),
            financial_position=raw.get("financial_position", ""),
            insurance_position=raw.get("insurance_position", ""),
            recommended_actions=actions,
            citations=citations,
        )

        logger.info("executive_reporting_agent.complete")
        return {**state, "executive_report": report}

    except Exception as exc:
        logger.error("executive_reporting_agent.error", error=str(exc))
        errors.append(f"ExecutiveReportingAgent: {exc}")
        return {**state, "executive_report": None, "errors": errors}
