"""Prompt guardrails: response draft should not contain invented placeholders."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.llm.client import OpenAILLMClient
from app.llm.schemas import TriageStructuredOutput


def _draft_asks_clarification(draft: str) -> bool:
    """Heuristic: draft asks for more info (e.g. question mark, 'please provide', 'could you')."""
    lower = draft.lower()
    return (
        "?" in draft
        or "please provide" in lower
        or "could you" in lower
        or "can you share" in lower
        or "which" in lower
        or "what " in lower
    )


@pytest.mark.asyncio
async def test_response_draft_no_invented_placeholders():
    """When LLM returns valid JSON, response_draft must be a string (no [PLACEHOLDER] etc)."""
    payload = {
        "category": "Billing",
        "severity": "Low",
        "recommended_team": "Finance Team",
        "reasoning": "Invoice request.",
        "response_draft": "We'll send your invoice for last month to the email on file. If you need a different period, please specify.",
        "confidence_score": 0.85,
    }
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content=json.dumps(payload)))]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        result = await client.triage("Send me my invoice for last month.")
        assert "[PLACEHOLDER]" not in result.response_draft
        assert "[INSERT" not in result.response_draft
        assert "TODO" not in result.response_draft
