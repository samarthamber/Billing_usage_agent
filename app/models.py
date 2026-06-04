"""
app/models.py — Pydantic request and response schemas for the Billing / Usage Agent.
"""
from __future__ import annotations

# pyrefly: ignore [name-defined]
from typing import Literal
# pyrefly: ignore [missing-import, name-defined]
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Supported currencies
# ---------------------------------------------------------------------------

SUPPORTED_CURRENCIES = {"USD", "INR"}




# ---------------------------------------------------------------------------
# Health and manifest
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    """Response for GET /health."""

    status: str
    service: str
    version: str
    uptime_seconds: float


class ManifestResponse(BaseModel):
    """Response for GET /manifest."""

    agent_name: str
    agent_id: str
    description: str
    protocol_type: str
    endpoint_url: str
    capabilities: list[str]
    input_formats: list[str]
    output_formats: list[str]
    event_types_supported: list[str]
    tags: list[str]


# ---------------------------------------------------------------------------
# Invoke request / response
# ---------------------------------------------------------------------------


class InvokeRequest(BaseModel):
    """
    Request body for POST /invoke.

    The agent simulates a minimal agent execution scenario from the supplied
    usage_units and duration_ms, then returns metered usage and a billing summary.
    """

    request_id: str = Field(..., description="Caller-assigned request identifier.")
    customer_id: str = Field(..., description="Customer identifier for billing attribution.")
    agent_name: str = Field(..., description="Name of the agent being invoked.")
    usage_units: float = Field(..., ge=0, description="Number of usage units consumed (simulated).")
    duration_ms: int = Field(..., ge=0, description="Duration of the simulated agent call in milliseconds.")
    currency: str = Field("USD", description="Billing currency. Supported: USD, INR.")

    model_config = {"json_schema_extra": {
        "example": {
            "request_id": "req_001",
            "customer_id": "cust_demo_123",
            "agent_name": "invoice-validator-agent",
            "usage_units": 12,
            "duration_ms": 3400,
            "currency": "USD",
        }
    }}


class PriceHint(BaseModel):
    """Estimated cost details."""

    currency: str
    estimated_cost: float
    rate_card_version: str


class Anomaly(BaseModel):
    """Anomaly found during execution."""
    check: str
    detail: str


class UsageSummary(BaseModel):
    """Short summary fields in the invoke response."""

    unit_type: str
    duration_bucket: str
    billing_label: str


class InvokeResponse(BaseModel):
    """Response for POST /invoke."""

    request_id: str
    status: Literal["ok", "flagged"]
    agent_name: str
    usage_units: float
    duration_ms: int
    anomalies: list[Anomaly]
    price_hint: PriceHint
    summary: UsageSummary
