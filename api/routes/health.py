"""api/routes/health.py"""
from __future__ import annotations
import os
from fastapi import APIRouter
from api.schemas import HealthResponse, SubgraphResponse, GraphNode, GraphEdge
from graph.queries import GraphQueryEngine

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health():
    # Neo4j
    neo4j_status = "ok"
    try:
        engine = GraphQueryEngine()
        await engine.close()
    except Exception as e:
        neo4j_status = f"error: {e}"

    # Postgres
    pg_status = "ok"
    try:
        import asyncpg
        conn = await asyncpg.connect(os.environ.get("POSTGRES_DSN", ""))
        await conn.fetchval("SELECT 1")
        await conn.close()
    except Exception as e:
        pg_status = f"error: {e}"

    # OpenAI
    openai_status = "ok" if os.environ.get("OPENAI_API_KEY") else "missing key"

    return HealthResponse(
        status="ok", neo4j=neo4j_status,
        postgres=pg_status, openai=openai_status
    )


@router.get("/graph/subgraph/{vendor_id}", response_model=SubgraphResponse)
async def get_subgraph(vendor_id: str):
    engine = GraphQueryEngine()
    try:
        data = await engine.get_full_subgraph(vendor_id)
        nodes = [GraphNode(id=n["id"], label=n["name"], node_type=n["node_type"],
                           properties=n.get("props", {})) for n in data["nodes"]]
        edges = [GraphEdge(source=e["source"], target=e["target"],
                           relationship=e["relationship"]) for e in data["edges"]]
        return SubgraphResponse(nodes=nodes, edges=edges)
    finally:
        await engine.close()
