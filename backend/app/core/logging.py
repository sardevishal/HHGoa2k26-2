"""
VaaniRAG — Structured Logging
Uses structlog for clean, structured logging.
Never logs secrets or API keys.
"""
import logging
import structlog
import sys
import uuid
from app.core.config import get_settings

settings = get_settings()


def configure_logging():
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    if settings.environment == "development":
        renderer = structlog.dev.ConsoleRenderer(colors=False)
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(sys.stdout),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        format="%(levelname)s %(message)s",
        stream=sys.stdout,
        level=log_level,
    )


def get_logger(name: str = "vaani_rag"):
    return structlog.get_logger(name)


def generate_request_id() -> str:
    return str(uuid.uuid4())[:8]
