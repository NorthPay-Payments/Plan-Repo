"""Thin tests (GAP: no boundary, idempotency, or refund coverage)."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_payment():
    r = client.post("/payments", json={"merchant_id": "m_1", "amount": 10.0, "card_token": "tok_x"})
    assert r.status_code == 201
