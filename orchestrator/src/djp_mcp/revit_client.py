"""WebSocket client for the Revit C# plugin.

Single long-lived connection, JSON-RPC-like framing, heartbeat, and bearer
auth handshake. Protocol spec lives in `docs/architecture.md` — any change
here must update that document first.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from typing import Any

import websockets
from websockets.exceptions import ConnectionClosed, WebSocketException

log = logging.getLogger(__name__)


class RevitNotConnectedError(RuntimeError):
    """Raised when the Revit plugin is not reachable (network, handshake, timeout)."""


class RevitAuthError(RevitNotConnectedError):
    """Server rejected the bearer token (WebSocket close code 4401)."""


class RevitCommandError(RuntimeError):
    """Server returned an error envelope `{error: {code, message}}`."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class RevitClient:
    """One-connection-per-process client. Lazily connects on first `_send`.

    Thread-safety: one asyncio event loop. Do not share across loops.
    """

    def __init__(
        self,
        *,
        url: str,
        token: str | None = None,
        connect_timeout: float = 5.0,
        request_timeout: float = 60.0,
        heartbeat_s: float = 15.0,
    ) -> None:
        self.url = url
        self.token = token
        self._connect_timeout = connect_timeout
        self._request_timeout = request_timeout
        self._heartbeat_s = heartbeat_s
        self._ws: Any = None
        self._lock = asyncio.Lock()
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
        self._recv_task: asyncio.Task[None] | None = None
        self._heartbeat_task: asyncio.Task[None] | None = None

    # ── public API ──────────────────────────────────────────────────────

    async def ping(self) -> dict[str, Any]:
        """Health probe. Never raises — returns `{ok: bool, ...}`."""
        started = time.perf_counter()
        try:
            result = await self._send("System.Ping")
        except RevitAuthError as exc:
            return {
                "ok": False,
                "latency_ms": None,
                "reason": "auth failed",
                "hint": str(exc),
            }
        except RevitNotConnectedError as exc:
            return {
                "ok": False,
                "latency_ms": None,
                "reason": str(exc),
                "hint": (
                    "Abrí Revit con el plugin DJP instalado y verificá "
                    "DJP_REVIT_WS_URL y DJP_REVIT_WS_TOKEN."
                ),
            }
        except RevitCommandError as exc:
            return {"ok": False, "latency_ms": None, "reason": exc.code, "hint": exc.message}
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "ok": True,
            "latency_ms": latency_ms,
            "revit_version": result.get("revit_version"),
            "revit_build": result.get("revit_build"),
            "document_title": result.get("document_title"),
            "has_active_document": result.get("has_active_document"),
        }

    async def list_commands(self) -> dict[str, Any]:
        try:
            return await self._send("System.ListCommands")
        except RevitNotConnectedError as exc:
            return {"ok": False, "commands": [], "reason": str(exc)}

    async def call(self, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._send(command, payload)

    async def close(self) -> None:
        async with self._lock:
            ws = self._ws
            self._ws = None
        for task in (self._heartbeat_task, self._recv_task):
            if task is not None:
                task.cancel()
        if ws is not None:
            try:
                await ws.close()
            except Exception:  # noqa: BLE001 — best-effort shutdown
                pass

    # ── internals ───────────────────────────────────────────────────────

    async def _send(self, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        ws = await self._ensure_connected()
        rid = str(uuid.uuid4())
        fut: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        frame = json.dumps({"id": rid, "method": command, "params": payload or {}})
        try:
            await ws.send(frame)
            return await asyncio.wait_for(fut, timeout=self._request_timeout)
        except ConnectionClosed as ex:
            self._pending.pop(rid, None)
            if ex.code == 4401:
                raise RevitAuthError("auth rejected mid-session") from ex
            raise RevitNotConnectedError(f"connection closed during request: {ex}") from ex
        except TimeoutError as ex:
            self._pending.pop(rid, None)
            raise RevitNotConnectedError(
                f"request {command!r} timed out after {self._request_timeout:.0f}s"
            ) from ex

    async def _ensure_connected(self) -> Any:
        async with self._lock:
            if self._ws is not None:
                return self._ws
            if not self.token:
                raise RevitNotConnectedError("DJP_REVIT_WS_TOKEN not configured.")

            try:
                ws = await asyncio.wait_for(
                    websockets.connect(self.url, max_size=8 * 1024 * 1024),
                    timeout=self._connect_timeout,
                )
            except (OSError, TimeoutError, WebSocketException) as ex:
                raise RevitNotConnectedError(f"cannot reach {self.url}: {ex}") from ex

            try:
                await ws.send(json.dumps({"type": "hello", "token": self.token}))
                first = await asyncio.wait_for(ws.recv(), timeout=self._connect_timeout)
            except ConnectionClosed as ex:
                if ex.code == 4401:
                    raise RevitAuthError("auth failed: bad DJP_REVIT_WS_TOKEN") from ex
                raise RevitNotConnectedError(f"closed during handshake: {ex}") from ex
            except TimeoutError as ex:
                raise RevitNotConnectedError("handshake timed out") from ex

            try:
                reply = json.loads(first)
            except (TypeError, ValueError) as ex:
                await ws.close()
                raise RevitNotConnectedError(f"bad handshake response: {first!r}") from ex

            if reply.get("type") != "hello_ok":
                await ws.close()
                raise RevitNotConnectedError(f"handshake rejected: {reply}")

            self._ws = ws
            self._recv_task = asyncio.create_task(self._recv_loop(ws))
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(ws))
            log.info("RevitClient connected to %s", self.url)
            return ws

    async def _recv_loop(self, ws: Any) -> None:
        try:
            async for msg in ws:
                try:
                    frame = json.loads(msg)
                except (TypeError, ValueError):
                    log.warning("ignoring malformed frame: %r", msg)
                    continue

                if "type" in frame:
                    continue

                rid = frame.get("id")
                if rid is None:
                    log.warning("frame without id: %s", frame)
                    continue

                fut = self._pending.pop(rid, None)
                if fut is None or fut.done():
                    continue

                if "error" in frame:
                    err = frame["error"] or {}
                    fut.set_exception(
                        RevitCommandError(err.get("code", "UNKNOWN"), err.get("message", ""))
                    )
                else:
                    fut.set_result(frame.get("result") or {})
        except ConnectionClosed:
            pass
        finally:
            await self._tear_down(ws)

    async def _heartbeat_loop(self, ws: Any) -> None:
        try:
            while True:
                await asyncio.sleep(self._heartbeat_s)
                try:
                    await ws.send(json.dumps({"type": "ping"}))
                except (ConnectionClosed, WebSocketException):
                    return
        except asyncio.CancelledError:
            return

    async def _tear_down(self, ws: Any) -> None:
        if self._ws is ws:
            self._ws = None
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(RevitNotConnectedError("connection closed before reply"))
        self._pending.clear()
        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
