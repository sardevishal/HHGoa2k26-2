"""VaaniRAG — Health Route"""
from fastapi import APIRouter
from app.schemas.response import HealthResponse
from app.rag.vector_store import get_vector_store
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    store = get_vector_store()
    return HealthResponse(
        status="ok",
        version="1.0.0",
        index_loaded=store.is_loaded,
        total_documents=store.total_documents,
        embedding_model=settings.embedding_model,
        chunking_strategy=settings.chunking_strategy,
        environment=settings.environment,
    )
