"""
VaaniRAG — FastAPI Application Entry Point
Production-quality backend with CORS, structured logging, startup checks.
"""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure backend directory is in path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.rag.vector_store import get_vector_store
from app.services.embedding_service import EmbeddingService
from app.api import routes_voice, routes_query, routes_health, routes_metrics

configure_logging()
logger = get_logger("main")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: Load embedding model and FAISS index."""
    logger.info("vaani_rag_starting", environment=settings.environment)

    # Pre-load embedding model (avoids cold-start on first request)
    logger.info("preloading_embedding_model")
    try:
        embedding_svc = EmbeddingService()
        _ = embedding_svc.model  # Force model load
        logger.info("embedding_model_ready", dimension=embedding_svc.dimension)
    except Exception as e:
        logger.error("embedding_model_load_failed", error=str(e))

    # Load FAISS index
    logger.info("loading_vector_index")
    store = get_vector_store()
    if store.is_loaded:
        logger.info("vector_index_ready", documents=store.total_documents)
    else:
        logger.warning(
            "vector_index_not_found",
            path=settings.vector_db_path,
            hint="Run: python -m app.rag.ingestion",
        )
        print("\n" + "=" * 60)
        print("⚠️  VECTOR INDEX NOT FOUND")
        print(f"   Path: {settings.vector_db_path}")
        print("   Run ingestion first:")
        print("   cd backend && python -m app.rag.ingestion")
        print("=" * 60 + "\n")

    logger.info("vaani_rag_ready", host=settings.backend_host, port=settings.backend_port)
    yield

    logger.info("vaani_rag_shutting_down")


app = FastAPI(
    title="VaaniRAG API",
    description="Voice-Enabled RAG over AI4Bharat MS MARCO-XI — HH Goa 2026",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ──────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ── Global Exception Handler ──────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "unhandled_exception",
        path=str(request.url.path),
        error=str(exc)[:200],
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please try again.",
            "error_type": type(exc).__name__,
        },
    )


# ── Routes ────────────────────────────────────────────────────
app.include_router(routes_health.router, prefix="/api/health", tags=["Health"])
app.include_router(routes_voice.router, prefix="/api/voice", tags=["Voice/STT"])
app.include_router(routes_query.router, prefix="/api/query", tags=["Query/RAG"])
app.include_router(routes_metrics.router, prefix="/api/metrics", tags=["Metrics"])


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": "VaaniRAG",
        "description": "Voice-Enabled RAG over AI4Bharat MS MARCO-XI",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower(),
    )
