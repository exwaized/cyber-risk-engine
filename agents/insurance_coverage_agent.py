"""
agents/insurance_coverage_agent.py - Evaluates policy applicability and coverage gaps.
"""
from __future__ import annotations
import json, time
import structlog
from openai import AsyncOpenAI
from agents.state import AgentState
from agents.prompts import INSURANCE_COVERAGE_SYSTEM, INSURANCE_COVERAGE_USER
from api.schemas import CoverageReport
from graph.queries import GraphQueryEngine

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
MODEL = "gpt-4.1"


async def insurance_coverage_agent(state: AgentState) -> AgentState:
    logger.info("insurance_coverage_agent.start")
    errors = list(state.get("errors", []))

    try:
        graph_engine = GraphQueryEngine()
        policies = await graph_engine.get_insurance_policies(state["affected_vendor_id"])

        fb = state.get("financial_breakdown")
        total_p90 = fb.total_p90 if fb else 1_000_000.0

        evidence_text = "\n\n".join(
            f"[{d.source_name}]: {d.excerpt}" for d in state.get("retrieved_docs", [])
        )

        prompt = INSURANCE_COVERAGE_USER.format(
            attack_type=state["attack_type"],
            vendor_id=state["affected_vendor_id"],
            total_p90=total_p90,
            policies=json.dumps(policies, indent=2)[:3000],
            evidence=evidence_text[:2000],
        )

        t0 = time.perf_counter()
        response = await _client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": INSURANCE_COVERAGE_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        logger.info("insurance_coverage_agent.llm_call", latency_s=round(time.perf_counter()-t0, 2))

        raw = json.loads(response.choices[0].message.content)
        report = CoverageReport(**raw)

        logger.info("insurance_coverage_agent.complete",
                    gap_pct=report.coverage_gap_pct,
                    insured=report.total_insured)
        return {**state, "coverage_analysis": report}

    except Exception as exc:
        logger.error("insurance_coverage_agent.error", error=str(exc))
        errors.append(f"InsuranceCoverageAgent: {exc}")
        return {**state, "coverage_analysis": None, "errors": errors}
