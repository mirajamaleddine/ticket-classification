"""Triage API: request/response models and router."""
from fastapi import APIRouter, Depends

from app.api.schemas import TriageRequest, TriageResponse
from app.services.triage_service import TriageService, get_triage_service
from app.utils.rate_limit import rate_limit_placeholder

router = APIRouter()


@router.post("", response_model=TriageResponse)
async def triage(
    body: TriageRequest,
    service: TriageService = Depends(get_triage_service),
    _: None = Depends(rate_limit_placeholder),
):
    """Process one ticket synchronously and return triage result."""
    result = await service.triage_ticket(
        ticket_id=body.ticket_id,
        customer_id=body.customer_id,
        message=body.message,
    )
    return result
