"""WebSocket client for the Revit C# plugin.

Stub for Fase 0. Fase 1 replaces `_send` with a real reconnecting websockets
client (heartbeat, bearer auth, request/response correlation by id).
"""

from __future__ import annotations

import time
from typing import Any


class RevitNotConnectedError(RuntimeError):
    """Raised when the Revit plugin is not reachable."""


class RevitClient:
    def __init__(self, *, url: str, token: str | None = None) -> None:
        self.url = url
        self.token = token

    async def _send(self, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        # Fase 1: real websockets call. For Fase 0 we fail loudly so that
        # dev.ping_revit returns {ok: False, reason: "not implemented"} instead
        # of silently pretending everything works.
        raise RevitNotConnectedError(
            f"RevitClient._send is a stub (Fase 0). command={command!r} payload={payload!r}"
        )

    async def ping(self) -> dict[str, Any]:
        started = time.perf_counter()
        try:
            result = await self._send("System.Ping")
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            return {
                "ok": True,
                "latency_ms": latency_ms,
                "revit_version": result.get("revit_version"),
                "document_title": result.get("document_title"),
            }
        except RevitNotConnectedError as exc:
            return {
                "ok": False,
                "latency_ms": None,
                "reason": str(exc),
                "hint": "Start Revit with the DJP plugin loaded and check DJP_REVIT_WS_URL.",
            }

    async def list_commands(self) -> dict[str, Any]:
        try:
            return await self._send("System.ListCommands")
        except RevitNotConnectedError as exc:
            return {"ok": False, "commands": [], "reason": str(exc)}

    async def call(self, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._send(command, payload)
