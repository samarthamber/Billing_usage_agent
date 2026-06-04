"""
app/main.py — FastAPI application for the Billing / Usage Agent.

Endpoints:
  GET  /health    — liveness check with uptime
  GET  /manifest  — machine-readable agent metadata
  POST /invoke    — simulate agent usage events, meter them, return billing summary + price hint

Pricing logic (demo-v1):
  estimated_cost = usage_units * 0.01
  If duration_ms > 5000: add 5% surcharge

The /invoke endpoint simulates the event activity that would be produced by
a real agent invocation, then meters those events and returns:
  - price_hint        (for downstream price-hinting)
  - anomalies         (for monitoring usage)
  - summary           (for billing label)
"""
from __future__ import annotations

import time

# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException

from app.manifest import MANIFEST
from app.models import (
    SUPPORTED_CURRENCIES,
    Anomaly,
    HealthResponse,
    InvokeRequest,
    InvokeResponse,
    UsageSummary,
    ManifestResponse,
    PriceHint,
)

# ---------------------------------------------------------------------------
# App bootstrap
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Billing / Usage Agent",
    description=(
        "Simulates agent usage events and returns units, duration, and price hint. "
        "Best demo for agent metering, billing summary, and CFO value."
    ),
    version="0.1.0",
)

_START_TIME: float = time.time()

# ---------------------------------------------------------------------------
# Pricing constants (demo-v1 rate card)
# ---------------------------------------------------------------------------

RATE_PER_UNIT: float = 0.01
DURATION_SURCHARGE_THRESHOLD_MS: int = 5000
RATE_CARD_VERSION: str = "demo-v1"

_seen_request_ids: set[str] = set()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _compute_price(usage_units: float, duration_ms: int) -> float:
    """Deterministic cost: usage_units × $0.01, + round(duration_ms / 1_000_000, 4) if > 5 000 ms."""
    base = round(usage_units * RATE_PER_UNIT, 4)
    if duration_ms > DURATION_SURCHARGE_THRESHOLD_MS:
        base += round(duration_ms / 1_000_000, 4)
    return round(base, 2)


def _duration_bucket(duration_ms: int) -> str:
    if duration_ms <= 5000:
        return "0-5s"
    elif duration_ms <= 30000:
        return "5-30s"
    else:
        return "30s+"


def _run_anomaly_checks(request: InvokeRequest) -> list[Anomaly]:
    anomalies = []
    if request.usage_units == 0:
        anomalies.append(Anomaly(check="zero-usage", detail="Usage units is exactly 0."))
    if request.duration_ms > 60000:
        anomalies.append(Anomaly(check="excessive-duration", detail=f"Duration {request.duration_ms}ms is unusually long."))
    if request.request_id in _seen_request_ids:
        anomalies.append(Anomaly(check="duplicate-request", detail=f"Request ID '{request.request_id}' has already been processed."))
    return anomalies


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["Liveness"])
def health() -> HealthResponse:
    """Return liveness information and uptime."""
    return HealthResponse(
        status="ok",
        service="billing-usage-agent",
        version="0.1.0",
        uptime_seconds=round(time.time() - _START_TIME, 2),
    )


@app.get("/manifest", response_model=ManifestResponse, tags=["Metadata"])
def manifest() -> ManifestResponse:
    """Return machine-readable agent metadata."""
    return ManifestResponse(**MANIFEST)


@app.post("/invoke", response_model=InvokeResponse, tags=["Billing"])
def invoke(request: InvokeRequest) -> InvokeResponse:
    """
    Simulate agent execution events from the supplied usage payload, meter them,
    and return a billing summary preview plus price hint.

    Pricing (demo-v1):
    - estimated_cost = usage_units × 0.01
    - if duration_ms > 5 000 ms: + duration_ms / 1,000,000 surcharge
    """
    if request.currency not in SUPPORTED_CURRENCIES:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Unsupported currency '{request.currency}'. "
                f"Supported: {sorted(SUPPORTED_CURRENCIES)}"
            ),
        )

    anomalies = _run_anomaly_checks(request)
    _seen_request_ids.add(request.request_id)
    status = "flagged" if anomalies else "ok"

    estimated_cost = _compute_price(request.usage_units, request.duration_ms)

    return InvokeResponse(
        request_id=request.request_id,
        status=status,
        agent_name=request.agent_name,
        usage_units=request.usage_units,
        duration_ms=request.duration_ms,
        anomalies=anomalies,
        price_hint=PriceHint(
            currency=request.currency,
            estimated_cost=estimated_cost,
            rate_card_version=RATE_CARD_VERSION,
        ),
        summary=UsageSummary(
            unit_type="usage-units",
            duration_bucket=_duration_bucket(request.duration_ms),
            billing_label="standard",
        ),
    )
