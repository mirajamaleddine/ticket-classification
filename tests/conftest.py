"""Pytest fixtures and shared mocks."""
import pytest

from app.api.schemas import TriageResponse
from app.llm.schemas import (
    Category,
    RecommendedTeam,
    Severity,
    TriageStructuredOutput,
)


@pytest.fixture
def valid_structured_output() -> TriageStructuredOutput:
    return TriageStructuredOutput(
        category=Category.BILLING,
        severity=Severity.HIGH,
        recommended_team=RecommendedTeam.FINANCE_TEAM,
        reasoning="Customer reports duplicate charge; requires refund.",
        response_draft="We're sorry to hear about the duplicate charge. We've received your request and will process the refund for order #12933. Our finance team will follow up within 2 business days.",
        confidence_score=0.92,
    )


@pytest.fixture
def valid_api_response() -> TriageResponse:
    return TriageResponse(
        category="Billing",
        severity="High",
        recommended_team="Finance Team",
        reasoning="Customer reports duplicate charge; requires refund.",
        response_draft="We're sorry to hear about the duplicate charge.",
        confidence_score=0.92,
    )
