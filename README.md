# Billing / Usage Agent

A small standalone demo agent that accepts a usage-style request and returns a deterministic billing-style estimate.

---

## What it does

- Accepts a flat usage payload (`usage_units`, `duration_ms`, `agent_name`, etc.)
- Returns a deterministic billing estimate with a price hint and summary
- Exposes machine-readable metadata at `/manifest` for discovery
- Validates all inputs with Pydantic

---

## Endpoints

| Method | Path        | Description                                    |
|--------|-------------|------------------------------------------------|
| GET    | `/health`   | Liveness check with uptime                     |
| GET    | `/manifest` | Machine-readable agent metadata                |
| POST   | `/invoke`   | Accept usage payload, return billing estimate  |
| GET    | `/docs`     | Interactive Swagger UI (auto-generated)        |

---

## Manifest

```json
{
  "agent_name": "Billing / Usage Agent",
  "agent_id": "demo-billing-usage-agent",
  "description": "Standalone sample agent for usage and billing demo flows.",
  "protocol_type": "http",
  "endpoint_url": "http://localhost:8000/invoke",
  "capabilities": ["usage-metering", "price-hinting", "billing-events"],
  "input_formats": ["json"],
  "output_formats": ["json"],
  "event_types_supported": ["usage-preview", "billing-estimate", "price-hint"],
  "tags": ["billing", "usage", "demo"]
}
```

---

## Pricing Logic (demo-v1)

| Rule | Value |
|---|---|
| Base cost | `usage_units × $0.01` |
| Duration surcharge | +5% if `duration_ms > 5000` |

All output is deterministic — same input always produces the same output.

---

## Invoke Example

**Request:**
```json
{
  "request_id": "req_001",
  "customer_id": "cust_demo_123",
  "agent_name": "invoice-validator-agent",
  "usage_units": 12,
  "duration_ms": 3400,
  "currency": "USD"
}
```

**Response:**
```json
{
  "request_id": "req_001",
  "status": "ok",
  "agent_name": "invoice-validator-agent",
  "usage_units": 12.0,
  "duration_ms": 3400,
  "anomalies": [],
  "price_hint": {
    "currency": "USD",
    "estimated_cost": 0.12,
    "rate_card_version": "demo-v1"
  },
  "summary": {
    "unit_type": "usage-units",
    "duration_bucket": "0-5s",
    "billing_label": "standard"
  }
}
```

---

## Local Run

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API: `http://127.0.0.1:8000`  
Docs: `http://127.0.0.1:8000/docs`

---

## Docker

```bash
docker build -t billing-agent .
docker run -p 8000:8000 billing-agent
```

---

## curl Example

```bash
curl -X POST "http://127.0.0.1:8000/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_001",
    "customer_id": "cust_demo_123",
    "agent_name": "invoice-validator-agent",
    "usage_units": 12,
    "duration_ms": 3400,
    "currency": "USD"
  }'
```

---

## Running Tests

```bash
pytest tests/ -v
```
