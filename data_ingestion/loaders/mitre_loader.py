"""
data_ingestion/loaders/mitre_loader.py
Fetches MITRE ATT&CK techniques from the official STIX/JSON endpoint
and ingests them into the RAG pipeline as structured documents.

Usage:
    python -m data_ingestion.loaders.mitre_loader
"""
from __future__ import annotations
import asyncio
import httpx
import structlog
from rag.ingestor import ingest_document

logger = structlog.get_logger(__name__)

MITRE_URL = "https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json"


def _extract_techniques(stix_bundle: dict) -> list[dict]:
    techniques = []
    for obj in stix_bundle.get("objects", []):
        if obj.get("type") == "attack-pattern" and not obj.get("revoked"):
            ext_refs = obj.get("external_references", [])
            attack_id = next(
                (r.get("external_id") for r in ext_refs if r.get("source_name") == "mitre-attack"),
                "UNKNOWN",
            )
            techniques.append({
                "id": attack_id,
                "name": obj.get("name", ""),
                "description": obj.get("description", ""),
                "kill_chain_phases": [
                    p.get("phase_name") for p in obj.get("kill_chain_phases", [])
                ],
            })
    return techniques


def _format_technique(t: dict) -> str:
    phases = ", ".join(t["kill_chain_phases"]) if t["kill_chain_phases"] else "unknown"
    return (
        f"MITRE ATT&CK Technique: {t['id']} — {t['name']}\n"
        f"Kill Chain Phases: {phases}\n\n"
        f"{t['description']}"
    )


async def load_mitre():
    logger.info("mitre_loader.fetch_start")
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.get(MITRE_URL)
        resp.raise_for_status()
        bundle = resp.json()

    techniques = _extract_techniques(bundle)
    logger.info("mitre_loader.techniques_found", count=len(techniques))

    # Batch into one large document per 50 techniques
    batch_size = 50
    for i in range(0, len(techniques), batch_size):
        batch = techniques[i : i + batch_size]
        text = "\n\n---\n\n".join(_format_technique(t) for t in batch)
        doc_id, chunks = await ingest_document(
            document_type="mitre_attack",
            source_name=f"MITRE ATT&CK Enterprise v14 (batch {i // batch_size + 1})",
            file_base64=None,
            file_url=None,
            metadata={"source_name": "MITRE ATT&CK", "date": "2024-01-01"},
        )
        logger.info("mitre_loader.batch_ingested", batch=i // batch_size + 1, chunks=chunks)

    logger.info("mitre_loader.complete", total_techniques=len(techniques))


if __name__ == "__main__":
    asyncio.run(load_mitre())
