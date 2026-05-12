"""
graph/traversal.py - Higher-level traversal logic wrapping GraphQueryEngine.
"""
from __future__ import annotations
from graph.queries import GraphQueryEngine


class DependencyTraverser:
    """
    Wraps GraphQueryEngine with business logic for dependency chain discovery.
    """

    async def get_downstream_dependencies(
        self, vendor_id: str, max_hops: int = 5
    ) -> list[dict]:
        engine = GraphQueryEngine()
        try:
            return await engine.get_downstream_dependencies(vendor_id, max_hops)
        finally:
            await engine.close()

    async def get_blast_radius_count(self, vendor_id: str) -> int:
        engine = GraphQueryEngine()
        try:
            nodes = await engine.get_impact_radius(vendor_id)
            return len(nodes)
        finally:
            await engine.close()
