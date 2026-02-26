"""Orchestrates triage flow: LLM call, retry on parse failure, logging."""
from __future__ import annotations

import logging
import time
from collections import OrderedDict
from typing import Optional

from app.api.schemas import TriageResponse
from app.llm.client import OpenAILLMClient
from app.llm.prompts import RETRY_SYSTEM_ADDENDUM, get_user_prompt
from app.repositories.log_repo import TriageLogEntry, get_log_repository
from app.utils.errors import LLMValidationError, TriageError, sanitize_for_log

logger = logging.getLogger(__name__)
LOG_MESSAGE_MAX_LEN = 1000

# Optional: simple cache for idempotency (ticket_id -> last response), max size
_CACHE_MAX_SIZE = 100
_triage_cache: OrderedDict[str, TriageResponse] = OrderedDict()


def _structured_to_response(out) -> TriageResponse:
    """Convert LLM structured output to API response model."""
    return TriageResponse(
        category=out.category.value,
        severity=out.severity.value,
        recommended_team=out.recommended_team.value,
        reasoning=out.reasoning,
        response_draft=out.response_draft,
        confidence_score=out.confidence_score,
    )


class TriageService:
    def __init__(
        self,
        llm_client: Optional[OpenAILLMClient] = None,
        log_repo=None,
    ):
        self._llm = llm_client or OpenAILLMClient()
        self._log_repo = log_repo or get_log_repository()

    async def triage_ticket(
        self,
        ticket_id: str,
        customer_id: str,
        message: str,
    ) -> TriageResponse:
        # Optional idempotency: return cached result for same ticket_id
        if ticket_id in _triage_cache:
            return _triage_cache[ticket_id]

        start = time.perf_counter()
        message_truncated = sanitize_for_log(message, LOG_MESSAGE_MAX_LEN)

        try:
            out = await self._call_llm_with_retry(message)
            response = _structured_to_response(out)
            duration = time.perf_counter() - start

            self._log_repo.log(
                TriageLogEntry(
                    ticket_id=ticket_id,
                    customer_id=customer_id,
                    message_truncated=message_truncated,
                    category=response.category,
                    severity=response.severity,
                    recommended_team=response.recommended_team,
                    duration_seconds=duration,
                    success=True,
                )
            )
            # Cache for idempotency
            if len(_triage_cache) >= _CACHE_MAX_SIZE:
                _triage_cache.popitem(last=False)
            _triage_cache[ticket_id] = response
            return response

        except TriageError as e:
            duration = time.perf_counter() - start
            self._log_repo.log(
                TriageLogEntry(
                    ticket_id=ticket_id,
                    customer_id=customer_id,
                    message_truncated=message_truncated,
                    category="",
                    severity="",
                    recommended_team="",
                    duration_seconds=duration,
                    success=False,
                    error_message=str(e),
                )
            )
            raise

    async def _call_llm_with_retry(self, message: str):
        """Call LLM; on schema/parse error, retry once with stricter prompt."""
        try:
            return await self._llm.triage(message)
        except LLMValidationError:
            logger.warning("LLM validation failed, retrying once with fix-schema prompt")
            # Retry with addendum (we need to pass a modified system prompt; client only has one)
            # So we need to allow passing system prompt override or retry in client.
            # Easiest: add a retry method that uses SYSTEM_PROMPT + RETRY_SYSTEM_ADDENDUM
            return await self._llm.triage(message, system_addendum=RETRY_SYSTEM_ADDENDUM)


def get_triage_service() -> TriageService:
    return TriageService()
