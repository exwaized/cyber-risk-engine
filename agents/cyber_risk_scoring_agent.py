"""
agents/cyber_risk_scoring_agent.py - Calculates explainable risk scores per impacted node.
"""
from __future__ import annotations
import json
import time
import structlog
from openai import AsyncOpenAI
from agents.state import AgentState
from agents.prompts import RISK_SCORING_SYSTEM, RISK_SCORING_USER
from api.schemas import RiskScore

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
MODEL = "gpt-4.1"


async def cyber_risk_scoring_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: scores each impacted node for severity, exploitability,
    criticality, and propagation probability.
    """
    logger.info("cyber_risk_scoring_agent.start", nodes=len(state.get("propagation_chain", [])))
    errors = list(state.get("errors", []))

    try:
        chain_text = json.dumps(
            [n.model_dump() for n in state.get("propagation_chain", [])], indent=2
        )
        evidence_text = "\n\n".join(
            f"[{d.source_name}]: {d.excerpt}" for d in state.get("retrieved_docs", [])
        )

        prompt = RISK_SCORING_USER.format(
            attack_type=state["attack_type"],
            propagation_chain=chain_text[:5000],
            evidence=evidence_text[:3000],
        )

        t0 = time.perf_counter()
        response = await _client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": RISK_SCORING_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        latency = time.perf_counter() - t0
        logger.info("cyber_risk_scoring_agent.llm_call", latency_s=round(latency, 2))

        raw = json.loads(response.choices[0].message.content)
        risk_scores: dict[str, RiskScore] = {}

        for node_id, score_data in raw.items():
            try:
                risk_scores[node_id] = RiskScore(node_id=node_id, **score_data)
            except Exception as e:
                logger.warning("cyber_risk_scoring_agent.parse_error", node=node_id, error=str(e))

        logger.info("cyber_risk_scoring_agent.complete", scores_computed=len(risk_scores))
        return {**state, "risk_scores": risk_scores}

    except Exception as exc:
        logger.error("cyber_risk_scoring_agent.error", error=str(exc))
        errors.append(f"CyberRiskScoringAgent: {exc}")
        return {**state, "risk_scores": {}, "errors": errors}
