"""Schema validation: response must conform, confidence 0..1, reasoning max length."""
import pytest
from pydantic import ValidationError

from app.api.schemas import TriageRequest, TriageResponse
from app.llm.schemas import (
    Category,
    RecommendedTeam,
    Severity,
    TriageStructuredOutput,
)


class TestTriageRequest:
    def test_valid_request(self):
        r = TriageRequest(ticket_id="t1", customer_id="c1", message="Hello")
        assert r.ticket_id == "t1"
        assert r.message == "Hello"

    def test_extra_keys_forbidden(self):
        with pytest.raises(ValidationError):
            TriageRequest(ticket_id="t1", customer_id="c1", message="Hi", extra="x")


class TestTriageResponse:
    def test_valid_response(self, valid_api_response: TriageResponse):
        assert valid_api_response.confidence_score == 0.92
        assert valid_api_response.category in ("Billing", "Technical Bug")

    def test_confidence_range_zero_one(self):
        TriageResponse(
            category="Billing",
            severity="Low",
            recommended_team="Finance Team",
            reasoning="Ok.",
            response_draft="Hi",
            confidence_score=0.0,
        )
        TriageResponse(
            category="Billing",
            severity="Low",
            recommended_team="Finance Team",
            reasoning="Ok.",
            response_draft="Hi",
            confidence_score=1.0,
        )
        with pytest.raises(ValidationError):
            TriageResponse(
                category="Billing",
                severity="Low",
                recommended_team="Finance Team",
                reasoning="Ok.",
                response_draft="Hi",
                confidence_score=1.1,
            )
        with pytest.raises(ValidationError):
            TriageResponse(
                category="Billing",
                severity="Low",
                recommended_team="Finance Team",
                reasoning="Ok.",
                response_draft="Hi",
                confidence_score=-0.1,
            )

    def test_category_enum_only(self):
        with pytest.raises(ValidationError):
            TriageResponse(
                category="Other",
                severity="Low",
                recommended_team="Finance Team",
                reasoning="Ok.",
                response_draft="Hi",
                confidence_score=0.5,
            )

    def test_reasoning_max_length(self):
        long_reason = "x" * 161
        with pytest.raises(ValidationError):
            TriageResponse(
                category="Billing",
                severity="Low",
                recommended_team="Finance Team",
                reasoning=long_reason,
                response_draft="Hi",
                confidence_score=0.5,
            )

    def test_extra_keys_forbidden(self):
        with pytest.raises(ValidationError):
            TriageResponse(
                category="Billing",
                severity="Low",
                recommended_team="Finance Team",
                reasoning="Ok.",
                response_draft="Hi",
                confidence_score=0.5,
                extra_key="forbidden",
            )


class TestTriageStructuredOutput:
    def test_valid_structured_output(self, valid_structured_output: TriageStructuredOutput):
        assert valid_structured_output.category == Category.BILLING
        assert valid_structured_output.severity == Severity.HIGH
        assert valid_structured_output.recommended_team == RecommendedTeam.FINANCE_TEAM
        assert 0 <= valid_structured_output.confidence_score <= 1

    def test_reasoning_max_160(self):
        TriageStructuredOutput(
            category=Category.BILLING,
            severity=Severity.LOW,
            recommended_team=RecommendedTeam.FINANCE_TEAM,
            reasoning="A" * 160,
            response_draft="Hi",
            confidence_score=0.5,
        )
        with pytest.raises(ValidationError):
            TriageStructuredOutput(
                category=Category.BILLING,
                severity=Severity.LOW,
                recommended_team=RecommendedTeam.FINANCE_TEAM,
                reasoning="A" * 161,
                response_draft="Hi",
                confidence_score=0.5,
            )
