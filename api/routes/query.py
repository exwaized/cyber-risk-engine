"""api/routes/query.py"""
from fastapi import APIRouter, HTTPException
from api.schemas import QueryRequest, QueryResponse
from workflows.propagation_workflow import run_propagation_workflow

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def run_query(request: QueryRequest) -> QueryResponse:
    try:
        return await run_propagation_workflow(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
