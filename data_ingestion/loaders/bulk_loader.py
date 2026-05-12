"""
data_ingestion/loaders/bulk_loader.py
Ingests all files in a directory into the RAG pipeline.

Usage:
    python -m data_ingestion.loaders.bulk_loader \
        --dir data/samples/incident_reports \
        --doc-type incident_report
"""
from __future__ import annotations
import asyncio
import argparse
from pathlib import Path
import structlog
from rag.ingestor import ingest_document

logger = structlog.get_logger(__name__)

EXTENSION_TO_DOCTYPE = {
    ".pdf":  "incident_report",
    ".txt":  "incident_report",
    ".md":   "security_policy",
    ".json": "incident_report",
    ".csv":  "incident_report",
}


async def bulk_ingest(directory: str, doc_type: str | None = None) -> dict:
    path = Path(directory)
    if not path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    files = [f for f in path.iterdir() if f.is_file() and not f.name.startswith(".")]
    logger.info("bulk_loader.start", files=len(files), directory=directory)

    results = {"success": 0, "failed": 0, "total_chunks": 0}

    for f in files:
        dtype = doc_type or EXTENSION_TO_DOCTYPE.get(f.suffix.lower(), "incident_report")
        try:
            raw_b64 = __import__("base64").b64encode(f.read_bytes()).decode()
            doc_id, chunks = await ingest_document(
                document_type=dtype,
                source_name=f.stem,
                file_base64=raw_b64,
                metadata={"source_name": f.stem, "filename": f.name},
            )
            logger.info("bulk_loader.file_done", file=f.name, chunks=chunks)
            results["success"] += 1
            results["total_chunks"] += chunks
        except Exception as e:
            logger.error("bulk_loader.file_error", file=f.name, error=str(e))
            results["failed"] += 1

    logger.info("bulk_loader.complete", **results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    parser.add_argument("--doc-type", default=None)
    args = parser.parse_args()
    asyncio.run(bulk_ingest(args.dir, args.doc_type))
