"""Tests for the real WebSocket client against a fake Revit server.

The fake server lives in-process and speaks the same JSON-RPC-like protocol
as the C# plugin. When the protocol changes, update both sides together.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
import websockets

from djp_mcp.revit_client import (
    RevitAuthError,
    RevitClient,
    RevitCommandError,
    RevitNotConnectedError,
)

TOKEN = "test-token-abc"


async def _serve(handler: Any) -> tuple[Any, str]:
    """Spin up a fake Revit WS server on a free port. Returns (server, url)."""
    server = await websockets.serve(handler, "127.0.0.1", 0)
    port = next(iter(server.sockets)).getsockname()[1]
    return server, f"ws://127.0.0.1:{port}"


async def _default_handler(ws: Any) -> None:
    """Mimic the C# plugin: hello/hello_ok, then handle Ping, ListCommands,
    plus a 'Debug.Echo' for correlation tests. Unknown commands → error."""
    first = await ws.recv()
    hello = json.loads(first)
    if hello.get("type") != "hello" or hello.get("token") != TOKEN:
        await ws.close(4401, "bad token")
        return
    await ws.send(json.dumps({"type": "hello_ok"}))
    async for msg in ws:
        frame = json.loads(msg)
        if "type" in frame:
            if frame["type"] == "ping":
                await ws.send(json.dumps({"type": "pong"}))
            continue
        rid = frame["id"]
        method = frame["method"]
        if method == "System.Ping":
            await ws.send(json.dumps({
                "id": rid,
                "result": {
                    "revit_version": "2024",
                    "revit_build": "20240101_1200",
                    "document_title": "Test.rvt",
                    "has_active_document": True,
                },
            }))
        elif method == "System.ListCommands":
            await ws.send(json.dumps({
                "id": rid,
                "result": {
                    "count": 2,
                    "commands": [
                        {"name": "System.Ping", "description": "..."},
                        {"name": "System.ListCommands", "description": "..."},
                    ],
                },
            }))
        elif method == "Debug.Echo":
            await ws.send(json.dumps({"id": rid, "result": frame.get("params", {})}))
        else:
            await ws.send(json.dumps({
                "id": rid,
                "error": {"code": "UNKNOWN_COMMAND", "message": f"no {method}"},
            }))


@pytest_asyncio.fixture
async def fake_server() -> AsyncIterator[str]:
    server, url = await _serve(_default_handler)
    try:
        yield url
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_ping_roundtrip(fake_server: str) -> None:
    client = RevitClient(url=fake_server, token=TOKEN, heartbeat_s=60)
    try:
        result = await client.ping()
    finally:
        await client.close()
    assert result["ok"] is True
    assert result["revit_version"] == "2024"
    assert result["document_title"] == "Test.rvt"
    assert result["has_active_document"] is True
    assert result["latency_ms"] is not None
    assert result["latency_ms"] > 0


@pytest.mark.asyncio
async def test_list_commands_roundtrip(fake_server: str) -> None:
    client = RevitClient(url=fake_server, token=TOKEN, heartbeat_s=60)
    try:
        result = await client.list_commands()
    finally:
        await client.close()
    assert result["count"] == 2
    names = [c["name"] for c in result["commands"]]
    assert "System.Ping" in names


@pytest.mark.asyncio
async def test_not_connected_reason() -> None:
    # Port 1 has no listener — connection refuses immediately.
    client = RevitClient(url="ws://127.0.0.1:1", token=TOKEN, connect_timeout=0.5)
    try:
        result = await client.ping()
    finally:
        await client.close()
    assert result["ok"] is False
    assert result["latency_ms"] is None
    assert "hint" in result


@pytest.mark.asyncio
async def test_rejects_bad_token() -> None:
    server, url = await _serve(_default_handler)
    try:
        client = RevitClient(url=url, token="WRONG", connect_timeout=1.0)
        try:
            result = await client.ping()
        finally:
            await client.close()
        assert result["ok"] is False
        assert result["reason"] == "auth failed"
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_parallel_calls_correlate_by_id(fake_server: str) -> None:
    """Two concurrent calls must not cross-wire their responses."""
    client = RevitClient(url=fake_server, token=TOKEN, heartbeat_s=60)
    try:
        a, b = await asyncio.gather(
            client.call("Debug.Echo", {"tag": "A"}),
            client.call("Debug.Echo", {"tag": "B"}),
        )
    finally:
        await client.close()
    assert a == {"tag": "A"}
    assert b == {"tag": "B"}


@pytest.mark.asyncio
async def test_unknown_command_surfaces_error(fake_server: str) -> None:
    client = RevitClient(url=fake_server, token=TOKEN, heartbeat_s=60)
    try:
        with pytest.raises(RevitCommandError) as ei:
            await client.call("NoSuch.Command")
    finally:
        await client.close()
    assert ei.value.code == "UNKNOWN_COMMAND"
