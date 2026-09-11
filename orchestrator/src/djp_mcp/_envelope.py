"""Uniform `{ok, result, error}` envelope for Revit-bound tools.

Pattern borrowed from the Odoo MCP. All tools route through `safe_call`
so the LLM sees one consistent shape.
"""

from __future__ import annotations

from typing import Any

from djp_mcp.revit_client import (
    RevitAuthError,
    RevitClient,
    RevitCommandError,
    RevitNotConnectedError,
)


async def safe_call(
    revit: RevitClient,
    command: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call a Revit command and return a uniform envelope.

    Success: {"ok": True, "result": {...}}
    Failure: {"ok": False, "reason": str, "hint": str}
    """
    try:
        result = await revit.call(command, payload)
    except RevitAuthError as exc:
        return {"ok": False, "reason": "auth failed", "hint": str(exc)}
    except RevitNotConnectedError as exc:
        return {
            "ok": False,
            "reason": str(exc),
            "hint": "Abrí Revit con el plugin DJP cargado y un documento activo.",
        }
    except RevitCommandError as exc:
        return {"ok": False, "reason": exc.code, "hint": exc.message}
    return {"ok": True, "result": result}
