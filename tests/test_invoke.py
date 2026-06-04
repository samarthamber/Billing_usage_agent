"""
tests/test_invoke.py — Pytest suite for the Billing / Usage Agent.
"""
from __future__ import annotations

# pyrefly: ignore [missing-import]
import pytest

# pyrefly: ignore [missing-import]
from fastapi.testclient import TestClient

from app.main import app, _seen_request_ids

client = TestClient(app)

SAMPLE_REQUEST = {
    "request_id": "req_001",
    "customer_id": "cust_demo_123",
    "agent_name": "invoice-validator-agent",
    "usage_units": 12,
    "duration_ms": 3400,
    "currency": "USD",
}

@pytest.fixture(autouse=True)
def reset_state():
    _seen_request_ids.clear()
    yield

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "billing-usage-agent"
    assert data["version"] == "0.1.0"
    assert data["uptime_seconds"] >= 0

def test_manifest_capabilities_and_event_types():
    response = client.get("/manifest")
    assert response.status_code == 200
    data = response.json()
    assert "usage-metering" in data["capabilities"]
    assert "price-hinting" in data["capabilities"]
    assert "billing-events" in data["capabilities"]
    assert data["protocol_type"] == "http"
    assert data["agent_id"] == "demo-billing-usage-agent"

def test_invoke_valid():
    r1 = client.post("/invoke", json=SAMPLE_REQUEST)
    assert r1.status_code == 200
    data = r1.json()
    assert data["status"] == "ok"
    assert data["request_id"] == "req_001"
    assert data["price_hint"]["estimated_cost"] == 0.12
    assert data["anomalies"] == []
    assert data["summary"]["duration_bucket"] == "0-5s"
    assert data["summary"]["billing_label"] == "standard"

def test_negative_usage_units_rejected():
    response = client.post("/invoke", json={**SAMPLE_REQUEST, "usage_units": -1})
    assert response.status_code == 422

def test_negative_duration_rejected():
    response = client.post("/invoke", json={**SAMPLE_REQUEST, "duration_ms": -100})
    assert response.status_code == 422

def test_unsupported_currency_rejected():
    response = client.post("/invoke", json={**SAMPLE_REQUEST, "currency": "EUR"})
    assert response.status_code == 422

def test_missing_required_fields():
    payload = {"request_id": "req_x", "customer_id": "cust_x", "usage_units": 5, "duration_ms": 100}
    response = client.post("/invoke", json=payload)
    assert response.status_code == 422

def test_anomaly_zero_usage():
    data = client.post("/invoke", json={**SAMPLE_REQUEST, "usage_units": 0}).json()
    assert data["status"] == "flagged"
    anomalies = [a["check"] for a in data["anomalies"]]
    assert "zero-usage" in anomalies

def test_anomaly_excessive_duration():
    data = client.post("/invoke", json={**SAMPLE_REQUEST, "duration_ms": 65000}).json()
    assert data["status"] == "flagged"
    anomalies = [a["check"] for a in data["anomalies"]]
    assert "excessive-duration" in anomalies

def test_anomaly_duplicate_request():
    client.post("/invoke", json=SAMPLE_REQUEST)
    data = client.post("/invoke", json=SAMPLE_REQUEST).json()
    assert data["status"] == "flagged"
    anomalies = [a["check"] for a in data["anomalies"]]
    assert "duplicate-request" in anomalies

def test_duration_surcharge():
    # cost = 10 * 0.01 + round(6000/1000000, 4) = 0.10 + 0.006 = 0.106 -> rounded to 0.11
    data = client.post("/invoke", json={**SAMPLE_REQUEST, "usage_units": 10, "duration_ms": 6000}).json()
    assert data["summary"]["duration_bucket"] == "5-30s"
    assert data["price_hint"]["estimated_cost"] == 0.11
