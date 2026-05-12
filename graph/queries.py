"""
graph/queries.py - Cypher query library for all graph operations.
"""
from __future__ import annotations
import os
from typing import Any
import structlog
from neo4j import AsyncGraphDatabase

logger = structlog.get_logger(__name__)

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ.get("NEO4J_PASSWORD", "password123")


class GraphQueryEngine:
    def __init__(self):
        self._driver = AsyncGraphDatabase.driver(URI, auth=(USER, PASSWORD))

    async def close(self):
        await self._driver.close()

    # ── Vendor subgraph ──────────────────────────────────────────────────────

    async def get_vendor_subgraph(self, vendor_id: str) -> dict[str, Any]:
        """Return nodes and edges within 3 hops of a vendor."""
        query = """
        MATCH path = (v:Vendor {id: $vendor_id})-[*1..3]->(n)
        WITH nodes(path) AS ns, relationships(path) AS rels
        UNWIND ns AS node
        WITH collect(DISTINCT {
            id: node.id,
            name: node.name,
            type: labels(node)[0],
            properties: properties(node)
        }) AS nodes_data,
        collect(DISTINCT {
            source: startNode(rels[0]).id,
            target: endNode(rels[0]).id,
            relationship: type(rels[0])
        }) AS edges_data
        RETURN nodes_data, edges_data
        """
        async with self._driver.session() as session:
            result = await session.run(query, vendor_id=vendor_id)
            record = await result.single()
            if not record:
                return {"nodes": [], "edges": []}
            return {
                "nodes": record["nodes_data"],
                "edges": record["edges_data"],
            }

    # ── Downstream dependencies ──────────────────────────────────────────────

    async def get_downstream_dependencies(
        self, vendor_id: str, max_hops: int = 5
    ) -> list[dict]:
        """BFS traversal: all nodes reachable downstream from vendor."""
        query = f"""
        MATCH path = (v:Vendor {{id: $vendor_id}})-[:SUPPLIES|DEPENDS_ON|CONNECTED_TO*1..{max_hops}]->(n)
        RETURN DISTINCT
            n.id AS id,
            n.name AS name,
            labels(n)[0] AS type,
            length(path) AS hop
        ORDER BY hop ASC
        LIMIT 100
        """
        async with self._driver.session() as session:
            result = await session.run(query, vendor_id=vendor_id)
            return [dict(r) async for r in result]

    # ── Impact radius ────────────────────────────────────────────────────────

    async def get_impact_radius(self, node_id: str) -> list[dict]:
        """All nodes reachable from a given node (any direction)."""
        query = """
        MATCH (start {id: $node_id})-[*1..6]-(n)
        RETURN DISTINCT n.id AS id, n.name AS name, labels(n)[0] AS type
        LIMIT 200
        """
        async with self._driver.session() as session:
            result = await session.run(query, node_id=node_id)
            return [dict(r) async for r in result]

    # ── Critical path ────────────────────────────────────────────────────────

    async def get_critical_path(self, source_id: str, target_id: str) -> list[dict]:
        """Shortest path between two nodes."""
        query = """
        MATCH path = shortestPath((s {id: $source_id})-[*]-(t {id: $target_id}))
        RETURN [n IN nodes(path) | {id: n.id, name: n.name, type: labels(n)[0]}] AS path_nodes
        """
        async with self._driver.session() as session:
            result = await session.run(query, source_id=source_id, target_id=target_id)
            record = await result.single()
            return record["path_nodes"] if record else []

    # ── Insurance policies ───────────────────────────────────────────────────

    async def get_insurance_policies(self, vendor_id: str) -> list[dict]:
        """Policies that cover the vendor or its dependencies."""
        query = """
        MATCH (v:Vendor {id: $vendor_id})-[:INSURED_BY]->(p:InsurancePolicy)
        RETURN p.id AS policy_id, p.carrier AS carrier,
               p.coverage_type AS coverage_type, p.limit AS limit,
               p.deductible AS deductible, p.exclusions AS exclusions
        """
        async with self._driver.session() as session:
            result = await session.run(query, vendor_id=vendor_id)
            return [dict(r) async for r in result]

    # ── Full subgraph for frontend visualization ─────────────────────────────

    async def get_full_subgraph(self, vendor_id: str) -> dict:
        """Return all nodes and edges for React Flow rendering."""
        nodes_q = """
        MATCH (v:Vendor {id: $vendor_id})-[*0..4]->(n)
        RETURN DISTINCT n.id AS id, n.name AS name,
               labels(n)[0] AS node_type, properties(n) AS props
        LIMIT 150
        """
        edges_q = """
        MATCH (v:Vendor {id: $vendor_id})-[*0..4]->(a)-[r]->(b)
        RETURN DISTINCT a.id AS source, b.id AS target, type(r) AS relationship
        LIMIT 300
        """
        async with self._driver.session() as session:
            nr = await session.run(nodes_q, vendor_id=vendor_id)
            er = await session.run(edges_q, vendor_id=vendor_id)
            nodes = [dict(r) async for r in nr]
            edges = [dict(r) async for r in er]
        return {"nodes": nodes, "edges": edges}
