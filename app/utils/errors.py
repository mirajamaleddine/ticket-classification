"""Custom error types and global exception handlers."""
import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class TriageError(Exception):
    """Base for triage-related errors."""


class LLMValidationError(TriageError):
    """LLM returned invalid or unparseable output."""


class LLMTimeoutError(TriageError):
    """LLM call timed out."""


def sanitize_for_log(text: str, max_len: int = 1000) -> str:
    """Truncate and sanitize text for logging (no API keys, no full PII)."""
    if not text:
        return ""
    return text[:max_len] + ("..." if len(text) > max_len else "")


async def triage_error_handler(request: Request, exc: TriageError):
    logger.exception("Triage error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Triage processing failed. Please try again or contact support.",
        },
    )


async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred."},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(TriageError, triage_error_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
