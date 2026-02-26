"""API request/response models - strict contracts."""
from pydantic import BaseModel, Field

# Use string literals for JSON contract (no extra keys)
# category: "Billing" | "Technical Bug"
# severity: "Low" | "Medium" | "High"
# recommended_team: "Finance Team" | "Engineering Team"


class TriageRequest(BaseModel):
    ticket_id: str
    customer_id: str
    message: str

    model_config = {"extra": "forbid"}


class TriageResponse(BaseModel):
    category: str = Field(..., pattern="^(Billing|Technical Bug)$")
    severity: str = Field(..., pattern="^(Low|Medium|High)$")
    recommended_team: str = Field(..., pattern="^(Finance Team|Engineering Team)$")
    reasoning: str = Field(..., max_length=160)
    response_draft: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)

    model_config = {"extra": "forbid"}
