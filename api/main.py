"""
api/main.py - FastAPI application entry point.
"""
from __future__ import annotations
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import query, ingest, health
from rag.ingestor import ensure_schema
from graph.schema import apply_constraints

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup.begin")
    try:
        await ensure_schema()
        logger.info("startup.pgvector_ready")
    except Exception as e:
        logger.warning("startup.pgvector_error", error=str(e))
    try:
        await apply_constraints()
        logger.info("startup.neo4j_ready")
    except Exception as e:
        logger.warning("startup.neo4j_error", error=str(e))
    yield
    logger.info("shutdown")


app = FastAPI(
    title="AI Cyber Risk Propagation Engine",
    description="Enterprise cyber risk intelligence platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query.router, prefix="/api/v1")
app.include_router(ingest.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
