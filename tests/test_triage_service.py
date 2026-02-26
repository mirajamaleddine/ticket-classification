"""TriageService: orchestration, retry on parse failure, logging."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.schemas import TriageResponse
from app.llm.schemas import Category, RecommendedTeam, Severity, TriageStructuredOutput
from app.repositories.log_repo import InMemoryTriageLogRepository, TriageLogEntry
from app.services.triage_service import TriageService
from app.utils.errors import LLMValidationError


@pytest.fixture
def mock_llm_output():
    return TriageStructuredOutput(
        category=Category.TECHNICAL_BUG,
        severity=Severity.HIGH,
        recommended_team=RecommendedTeam.ENGINEERING_TEAM,
        reasoning="App crash on login; blocking.",
        response_draft="We're sorry. Our engineering team will investigate the login crash on iOS 17.",
        confidence_score=0.88,
    )


@pytest.fixture
def log_repo():
    return InMemoryTriageLogRepository()


@pytest.mark.asyncio
async def test_triage_ticket_returns_response(mock_llm_output, log_repo):
    mock_llm = MagicMock()
    mock_llm.triage = AsyncMock(return_value=mock_llm_output)
    service = TriageService(llm_client=mock_llm, log_repo=log_repo)

    result = await service.triage_ticket(
        ticket_id="t1",
        customer_id="c1",
        message="App crashes on Login on iOS 17.",
    )

    assert isinstance(result, TriageResponse)
    assert result.category == "Technical Bug"
    assert result.severity == "High"
    assert result.recommended_team == "Engineering Team"
    assert 0 <= result.confidence_score <= 1
    assert len(log_repo.get_entries()) == 1
    entry = log_repo.get_entries()[0]
    assert entry.ticket_id == "t1"
    assert entry.success is True


@pytest.mark.asyncio
async def test_triage_retry_on_validation_error(mock_llm_output, log_repo):
    mock_llm = MagicMock()
    mock_llm.triage = AsyncMock(side_effect=[LLMValidationError("bad"), mock_llm_output])
    service = TriageService(llm_client=mock_llm, log_repo=log_repo)

    result = await service.triage_ticket(
        ticket_id="t2",
        customer_id="c2",
        message="Some ticket.",
    )

    assert result.category == "Technical Bug"
    assert mock_llm.triage.call_count == 2
    # Second call should have system_addendum
    second_call = mock_llm.triage.call_args_list[1]
    assert second_call[1].get("system_addendum") is not None


@pytest.mark.asyncio
async def test_triage_raises_after_retry_fails(log_repo):
    mock_llm = MagicMock()
    mock_llm.triage = AsyncMock(side_effect=LLMValidationError("bad"))
    service = TriageService(llm_client=mock_llm, log_repo=log_repo)

    with pytest.raises(LLMValidationError):
        await service.triage_ticket(
            ticket_id="t3",
            customer_id="c3",
            message="Some ticket.",
        )

    entries = log_repo.get_entries()
    assert len(entries) == 1
    assert entries[0].success is False
