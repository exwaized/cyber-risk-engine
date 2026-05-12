"""
agents/dependency_propagation_agent.py - Determines cascading failures via Neo4j traversal + LLM.
"""
from __future__ import annotations
import json
import structlog
from openai import AsyncOpenAI
from agents.state import AgentState
from agents.prompts import DEPENDENCY_PROPAGATION_SYSTEM, DEPENDENCY_PROPAGATION_USER
from api.schemas import ImpactNode
from graph.traversal import DependencyTraverser

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
MODEL = "gpt-4.1"


async def dependency_propagation_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: traverses Neo4j dependency graph and uses GPT-4.1 to
    reason about propagation probabilities and downtime.
    """
    logger.info("dependency_propagation_agent.start", vendor=state["affected_vendor_id"])
    errors = list(state.get("errors", []))

    try:
        traverser = DependencyTraverser()
        raw_chain = await traverser.get_downstream_dependencies(
            vendor_id=state["affected_vendor_id"], max_hops=5
        )

        evidence_text = "\n\n".join(
            f"[{d.source_name}]: {d.excerpt}" for d in state.get("retrieved_docs", [])
        )
        graph_text = json.dumps(state.get("graph_context", {}), indent=2)

        prompt = DEPENDENCY_PROPAGATION_USER.format(
            vendor_id=state["affected_vendor_id"],
            attack_type=state["attack_type"],
            graph_context=graph_text[:6000],
            evidence=evidence_text[:4000],
        )

        import time
        t0 = time.perf_counter()
        response = await _client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": DEPENDENCY_PROPAGATION_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        latency = time.perf_counter() - t0
        logger.info("dependency_propagation_agent.llm_call", latency_s=round(latency, 2))

        raw = json.loads(response.choices[0].message.content)
        nodes_data = raw if isinstance(raw, list) else raw.get("nodes", raw.get("items", []))

        propagation_chain = []
        for item in nodes_data:
            try:
                propagation_chain.append(ImpactNode(**item))
            except Exception:
                pass

        # Fall back to raw graph traversal nodes if LLM returns nothing
        if not propagation_chain and raw_chain:
            for hop, node in enumerate(raw_chain):
                propagation_chain.append(ImpactNode(
                    node_id=node.get("id", f"node_{hop}"),
                    name=node.get("name", "Unknown"),
                    node_type=node.get("type", "Unknown"),
                    propagation_probability=max(0.1, 0.9 - hop * 0.15),
                    hop_distance=node.get("hop", hop + 1),
                    estimated_downtime_hours=None,
                ))

        blast_radius = len(propagation_chain)
        logger.info("dependency_propagation_agent.complete", blast_radius=blast_radius)

        return {**state, "propagation_chain": propagation_chain, "blast_radius": blast_radius}

    except Exception as exc:
        logger.error("dependency_propagation_agent.error", error=str(exc))
        errors.append(f"DependencyPropagationAgent: {exc}")
        return {**state, "propagation_chain": [], "blast_radius": 0, "errors": errors}
