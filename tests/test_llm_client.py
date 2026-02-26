"""LLM client tests with mocked OpenAI (no network)."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.llm.client import OpenAILLMClient
from app.llm.schemas import Category, RecommendedTeam, Severity, TriageStructuredOutput
from app.utils.errors import LLMValidationError


@pytest.fixture
def valid_llm_json():
    return {
        "category": "Billing",
        "severity": "High",
        "recommended_team": "Finance Team",
        "reasoning": "Duplicate charge reported; refund needed.",
        "response_draft": "We will process your refund for order #12933.",
        "confidence_score": 0.9,
    }


@pytest.mark.asyncio
async def test_triage_returns_structured_output(valid_llm_json):
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[
                    MagicMock(
                        message=MagicMock(content=json.dumps(valid_llm_json))
                    )
                ]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        result = await client.triage("I was charged twice.")
        assert isinstance(result, TriageStructuredOutput)
        assert result.category == Category.BILLING
        assert result.severity == Severity.HIGH
        assert result.recommended_team == RecommendedTeam.FINANCE_TEAM
        assert result.confidence_score == 0.9


@pytest.mark.asyncio
async def test_triage_strips_markdown_code_block(valid_llm_json):
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        raw = "```json\n" + json.dumps(valid_llm_json) + "\n```"
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content=raw))]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        result = await client.triage("Message")
        assert result.category == Category.BILLING


@pytest.mark.asyncio
async def test_triage_invalid_json_raises():
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content="not json"))]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        with pytest.raises(LLMValidationError):
            await client.triage("Message")


@pytest.mark.asyncio
async def test_triage_invalid_schema_raises():
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        bad = {"category": "Billing", "severity": "Unknown", "confidence_score": 2.0}
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content=json.dumps(bad)))]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        with pytest.raises(LLMValidationError):
            await client.triage("Message")


@pytest.mark.asyncio
async def test_triage_empty_response_raises():
    with patch("app.llm.client.AsyncOpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content=""))]
            )
        )
        client = OpenAILLMClient(api_key="test-key")
        with pytest.raises(LLMValidationError):
            await client.triage("Message")
