"""
agents/financial_exposure_agent.py - Estimates financial losses via LLM + Monte Carlo simulation.
"""
from __future__ import annotations
import json
import time
import numpy as np
import structlog
from openai import AsyncOpenAI
from agents.state import AgentState
from agents.prompts import FINANCIAL_EXPOSURE_SYSTEM, FINANCIAL_EXPOSURE_USER
from api.schemas import FinancialReport, FinancialLineItem, FinancialAssumptions

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
MODEL = "gpt-4.1"


def _monte_carlo(
    base_p50: float,
    assumptions: FinancialAssumptions,
    n_iter: int = 1000,
) -> tuple[float, float, float]:
    """
    Run Monte Carlo simulation around a base P50 estimate.
    Returns (p50, p90, p99).
    """
    rng = np.random.default_rng(seed=42)
    # Model loss as log-normal: mean = base_p50, sigma = 0.5 (heavy tail)
    sigma = 0.5
    mu = np.log(max(base_p50, 1)) - 0.5 * sigma**2
    samples = rng.lognormal(mean=mu, sigma=sigma, size=n_iter)
    return (
        float(np.percentile(samples, 50)),
        float(np.percentile(samples, 90)),
        float(np.percentile(samples, 99)),
    )


async def financial_exposure_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: estimates financial impact with LLM base estimates,
    then runs Monte Carlo simulation for P50/P90/P99 confidence intervals.
    """
    logger.info("financial_exposure_agent.start")
    errors = list(state.get("errors", []))
    assumptions: FinancialAssumptions = state.get("financial_assumptions", FinancialAssumptions())

    try:
        chain_text = json.dumps(
            [n.model_dump() for n in state.get("propagation_chain", [])], indent=2
        )
        risk_text = json.dumps(
            {k: v.model_dump() for k, v in state.get("risk_scores", {}).items()}, indent=2
        )
        evidence_text = "\n\n".join(
            f"[{d.source_name}]: {d.excerpt}" for d in state.get("retrieved_docs", [])
        )

        prompt = FINANCIAL_EXPOSURE_USER.format(
            propagation_chain=chain_text[:4000],
            risk_scores=risk_text[:3000],
            hourly_downtime_cost=assumptions.hourly_downtime_cost,
            recovery_cost_multiplier=assumptions.recovery_cost_multiplier,
            legal_penalty_rate=assumptions.legal_penalty_rate,
            ransom_payment_estimate=assumptions.ransom_payment_estimate,
            revenue_at_risk_per_hour=assumptions.revenue_at_risk_per_hour,
            evidence=evidence_text[:2000],
        )

        t0 = time.perf_counter()
        response = await _client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": FINANCIAL_EXPOSURE_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        latency = time.perf_counter() - t0
        logger.info("financial_exposure_agent.llm_call", latency_s=round(latency, 2))

        raw = json.loads(response.choices[0].message.content)
        raw_items = raw.get("line_items", [])

        # Apply Monte Carlo to each line item
        line_items: list[FinancialLineItem] = []
        for item in raw_items:
            base = float(item.get("p50", 0))
            p50, p90, p99 = _monte_carlo(
                base, assumptions, n_iter=assumptions.simulation_iterations
            )
            line_items.append(FinancialLineItem(
                category=item["category"],
                p50=round(p50, 2),
                p90=round(p90, 2),
                p99=round(p99, 2),
            ))

        total_p50 = sum(i.p50 for i in line_items)
        total_p90 = sum(i.p90 for i in line_items)
        total_p99 = sum(i.p99 for i in line_items)

        report = FinancialReport(
            line_items=line_items,
            total_p50=round(total_p50, 2),
            total_p90=round(total_p90, 2),
            total_p99=round(total_p99, 2),
            assumptions=assumptions,
        )

        logger.info(
            "financial_exposure_agent.complete",
            total_p50=report.total_p50,
            total_p90=report.total_p90,
        )
        return {**state, "financial_breakdown": report}

    except Exception as exc:
        logger.error("financial_exposure_agent.error", error=str(exc))
        errors.append(f"FinancialExposureAgent: {exc}")
        return {**state, "financial_breakdown": None, "errors": errors}
