"""api/routes/ingest.py"""
from fastapi import APIRouter, HTTPException
from api.schemas import IngestRequest, IngestResponse
from rag.ingestor import ingest_document
import uuid

router = APIRouter(tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest) -> IngestResponse:
    try:
        source_name = request.metadata.get("source_name", f"doc-{uuid.uuid4().hex[:6]}")
        doc_id, chunks = await ingest_document(
            document_type=request.document_type,
            source_name=source_name,
            file_base64=request.file_base64,
            file_url=request.file_url,
            metadata=request.metadata,
        )
        return IngestResponse(document_id=doc_id, chunks_created=chunks, status="ok")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
