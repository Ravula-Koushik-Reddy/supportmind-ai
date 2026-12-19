"""Read-only simulated support diagnostic tools.

All records here are explicitly labeled as simulated so the UI and
responses stay transparent.
"""

from __future__ import annotations

import json
from typing import Any

# Simulated order / invoice / batch lookup records aligned with sample customers.
_SIMULATED_INVOICES: dict[str, dict[str, Any]] = {
    "INV-2026-4410": {
        "invoice_id": "INV-2026-4410",
        "customer_hint": "FinEdge Payments",
        "amount_inr": 48500,
        "status": "resolved_after_retry",
        "last_error": "ERR_3DS_TIMEOUT",
        "gateway_note": "3DS challenge timed out after 30s; succeeded on retry without proxy/VPN.",
    },
    "INV-2026-5018": {
        "invoice_id": "INV-2026-5018",
        "customer_hint": "FinEdge Payments",
        "amount_inr": 62000,
        "status": "payment_pending_3ds",
        "last_error": "ERR_3DS_TIMEOUT",
        "gateway_note": "Awaiting 3DS OTP callback; request originated behind corporate proxy headers.",
    },
    "BATCH-8831": {
        "invoice_id": "BATCH-8831",
        "customer_hint": "Deccan Logistics",
        "rows": 14200,
        "status": "failed_encoding",
        "last_error": "CSV_ENCODING_BOM_ERR",
        "gateway_note": "Header row contains UTF-8 BOM bytes (EF BB BF).",
    },
}

_SIMULATED_GATEWAY_STATUS: dict[str, dict[str, Any]] = {
    "IN": {
        "region": "IN",
        "status": "operational_with_advisory",
        "upi_uptime_pct": 99.94,
        "card_3ds_latency_ms": 1420,
        "advisory": "Elevated ERR_3DS_TIMEOUT reports from users behind strict corporate VPN/TLS inspection proxies.",
    },
    "US": {
        "region": "US",
        "status": "operational",
        "upi_uptime_pct": None,
        "card_3ds_latency_ms": 480,
        "advisory": "No active incidents.",
    },
    "GLOBAL": {
        "region": "GLOBAL",
        "status": "operational",
        "card_3ds_latency_ms": 620,
        "advisory": "Primary card rails healthy; regional IN 3DS advisory active for VPN traffic.",
    },
}

# Strict OpenAI-compatible tool definitions with explicit types and required arrays.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order_status",
            "description": (
                "Look up simulated status and last error code for an invoice, "
                "order, or batch ID (for example INV-2026-5018 or BATCH-8831)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "string",
                        "description": "Invoice, order, or batch identifier such as INV-2026-5018.",
                    }
                },
                "required": ["invoice_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_payment_gateway_status",
            "description": (
                "Check simulated payment gateway health and active advisories "
                "for a region code (IN, US, or GLOBAL)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Region code to inspect: IN, US, or GLOBAL.",
                    }
                },
                "required": ["region"],
            },
        },
    },
]

ALLOWED_TOOL_NAMES = {tool["function"]["name"] for tool in TOOL_SCHEMAS}


def lookup_order_status(invoice_id: str) -> dict[str, Any]:
    key = invoice_id.strip().upper().replace("_", "-")
    record = _SIMULATED_INVOICES.get(key)
    if not record:
        return {
            "simulated": True,
            "found": False,
            "invoice_id": invoice_id.strip(),
            "message": "No simulated record found for this identifier.",
        }
    return {"simulated": True, "found": True, **record}


def check_payment_gateway_status(region: str = "IN") -> dict[str, Any]:
    key = region.strip().upper()
    record = _SIMULATED_GATEWAY_STATUS.get(key)
    if not record:
        return {
            "simulated": True,
            "error": f"Unsupported region '{region}'. Allowed regions: IN, US, GLOBAL.",
        }
    return {"simulated": True, **record}


def execute_tool(name: str, raw_arguments: str | dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Safely parse arguments and run an allowlisted read-only tool.

    Returns (result_dict, had_error). Never raises.
    """
    if name not in ALLOWED_TOOL_NAMES:
        return (
            {
                "error": f"Unknown tool '{name}'.",
                "allowed_tools": sorted(ALLOWED_TOOL_NAMES),
            },
            True,
        )

    if isinstance(raw_arguments, str):
        try:
            args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return (
                {"error": f"Invalid JSON arguments for '{name}': {exc.msg}"},
                True,
            )
    elif isinstance(raw_arguments, dict):
        args = raw_arguments
    else:
        return ({"error": f"Arguments for '{name}' must be a JSON object."}, True)

    if not isinstance(args, dict):
        return ({"error": f"Arguments for '{name}' must be a JSON object."}, True)

    if name == "lookup_order_status":
        invoice_id = args.get("invoice_id")
        if not isinstance(invoice_id, str) or not invoice_id.strip():
            return ({"error": "Missing required string parameter 'invoice_id'."}, True)
        return (lookup_order_status(invoice_id), False)

    if name == "check_payment_gateway_status":
        region = args.get("region", "IN")
        if not isinstance(region, str):
            return ({"error": "Parameter 'region' must be a string."}, True)
        result = check_payment_gateway_status(region)
        return (result, "error" in result)

    return ({"error": f"Tool '{name}' is not wired."}, True)
