"""
app/manifest.py — Static machine-readable manifest for the Billing / Usage Agent.
"""

MANIFEST = {
    "agent_name": "Billing / Usage Agent",
    "agent_id": "demo-billing-usage-agent",
    "description": "Simulates agent usage events and returns units, duration, and price hint for metering and billing summary flows.",
    "protocol_type": "http",
    "endpoint_url": "http://localhost:8000/invoke",
    "capabilities": [
        "usage-metering",
        "price-hinting",
        "billing-events",
    ],
    "input_formats": ["json"],
    "output_formats": ["json"],
    "event_types_supported": [
        "invoke.started",
        "invoke.completed",
        "tool.called",
        "token.usage",
        "error",
    ],
    "tags": ["billing", "usage", "demo", "metering"],
}
