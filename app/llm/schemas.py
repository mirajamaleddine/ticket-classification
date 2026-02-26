"""Pydantic models for strict LLM structured output."""
from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    BILLING = "Billing"
    TECHNICAL_BUG = "Technical Bug"


class Severity(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class RecommendedTeam(str, Enum):
    FINANCE_TEAM = "Finance Team"
    ENGINEERING_TEAM = "Engineering Team"


class TriageStructuredOutput(BaseModel):
    """Strict schema for LLM response. No extra keys."""

    category: Category
    severity: Severity
    recommended_team: RecommendedTeam
    reasoning: str = Field(..., max_length=160)
    response_draft: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)

    model_config = {"extra": "forbid"}
