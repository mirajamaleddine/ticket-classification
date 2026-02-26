"""API endpoint tests with mocked service."""
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.schemas import TriageResponse
from app.main import app
from app.services.triage_service import TriageService, get_triage_service


@pytest.fixture
def mock_triage_response():
    return {
        "category": "Billing",
        "severity": "High",
        "recommended_team": "Finance Team",
        "reasoning": "Duplicate charge; refund requested.",
        "response_draft": "We will process your refund for order #12933.",
        "confidence_score": 0.9,
    }


@pytest.fixture
def client_with_mock_service(mock_triage_response):
    async def fake_triage(ticket_id, customer_id, message):
        return TriageResponse(**mock_triage_response)

    mock_svc = MagicMock(spec=TriageService)
    mock_svc.triage_ticket = AsyncMock(side_effect=fake_triage)
    app.dependency_overrides[get_triage_service] = lambda: mock_svc
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_post_triage_returns_200(client_with_mock_service, mock_triage_response):
    response = client_with_mock_service.post(
        "/triage",
        json={
            "ticket_id": "t1",
            "customer_id": "c1",
            "message": "I was charged twice. Order #12933.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "Billing"
    assert data["severity"] == "High"
    assert data["recommended_team"] == "Finance Team"
    assert "confidence_score" in data
    assert 0 <= data["confidence_score"] <= 1


def test_post_triage_validation_error():
    with TestClient(app) as client:
        response = client.post(
            "/triage",
            json={
                "ticket_id": "t1",
                "customer_id": "c1",
            },
        )
    assert response.status_code == 422


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
