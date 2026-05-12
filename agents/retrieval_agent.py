"""
agents/retrieval_agent.py - Retrieves documents and graph context.
"""
from __future__ import annotations
import structlog
from agents.state import AgentState
from agents.prompts import RETRIEVAL_SYSTEM
from rag.retriever import HybridRetriever
from graph.queries import GraphQueryEngine

logger = structlog.get_logger(__name__)


async def retrieval_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: retrieves hybrid RAG documents + Neo4j graph context.
    """
    logger.info("retrieval_agent.start", vendor=state["affected_vendor_id"])
    errors = list(state.get("errors", []))

    try:
        retriever = HybridRetriever()
        graph_engine = GraphQueryEngine()

        query = (
            f"{state['attack_type']} attack on vendor {state['affected_vendor_id']}. "
            f"Downstream impact, financial loss, insurance coverage."
        )

        # Hybrid RAG retrieval
        docs = await retriever.retrieve(query=query, top_k=5)

        # Graph context: subgraph around affected vendor
        graph_context = await graph_engine.get_vendor_subgraph(
            vendor_id=state["affected_vendor_id"]
        )

        logger.info(
            "retrieval_agent.complete",
            docs_retrieved=len(docs),
            graph_nodes=len(graph_context.get("nodes", [])),
        )

        return {
            **state,
            "retrieved_docs": docs,
            "graph_context": graph_context,
        }

    except Exception as exc:
        logger.error("retrieval_agent.error", error=str(exc))
        errors.append(f"RetrievalAgent: {exc}")
        return {**state, "retrieved_docs": [], "graph_context": {}, "errors": errors}
