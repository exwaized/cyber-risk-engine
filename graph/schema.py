"""
graph/schema.py - Neo4j node/relationship definitions and constraint setup.
"""
from __future__ import annotations
import os
from neo4j import AsyncGraphDatabase

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ.get("NEO4J_PASSWORD", "password123")


async def apply_constraints():
    """Create uniqueness constraints and indexes for all node types."""
    driver = AsyncGraphDatabase.driver(URI, auth=(USER, PASSWORD))
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (v:Vendor) REQUIRE v.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (a:Application) REQUIRE a.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (b:BusinessUnit) REQUIRE b.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Database) REQUIRE d.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:CloudService) REQUIRE c.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (p:InsurancePolicy) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (s:SecurityControl) REQUIRE s.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (r:RegulatoryEntity) REQUIRE r.id IS UNIQUE",
    ]
    async with driver.session() as session:
        for cql in constraints:
            await session.run(cql)
    await driver.close()


NODE_LABELS = [
    "Vendor", "Application", "BusinessUnit", "Database",
    "CloudService", "InsurancePolicy", "SecurityControl", "RegulatoryEntity",
]

RELATIONSHIP_TYPES = [
    "SUPPLIES", "DEPENDS_ON", "HOSTED_ON", "ACCESSES",
    "CRITICAL_FOR", "INSURED_BY", "CONNECTED_TO", "SUBJECT_TO",
]
