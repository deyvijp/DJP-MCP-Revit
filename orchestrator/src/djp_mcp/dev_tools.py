"""Dev-only MCP tools — registered only when --dev is set.

Purpose: let a developer validate the bridge from Claude Code or mcp-inspector
without the React dashboard. Every tool returns a compact dict safe to log.
"""

from __future__ import annotations

from typing import Any

from fastmcp import Context, FastMCP

from djp_mcp import __version__
from djp_mcp.revit_client import RevitClient


def register_dev_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="dev_ping_revit")
    async def ping_revit(ctx: Context) -> dict[str, Any]:
        """Check connectivity to the Revit C# plugin over WebSocket.

        Returns a dict with {ok, latency_ms, revit_version, document_title}.
        Fails fast (no retries) so the LLM gets an unambiguous signal.
        """
        await ctx.info(f"ping_revit → {revit.url}")
        return await revit.ping()

    @mcp.tool(name="dev_list_commands")
    async def list_commands(ctx: Context) -> dict[str, Any]:
        """Enumerate CommandSet commands registered in the running Revit plugin.

        Useful to verify that hot-reload loaded your freshly compiled command.
        """
        await ctx.info("list_commands")
        return await revit.list_commands()

    @mcp.tool(name="dev_server_info")
    async def server_info() -> dict[str, Any]:
        """Return orchestrator build info for debugging."""
        return {
            "name": "djp-mcp",
            "version": __version__,
            "revit_ws_url": revit.url,
            "dev_mode": True,
        }
