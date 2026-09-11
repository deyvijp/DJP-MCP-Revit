"""FastMCP entry point for DJP-MCP-Revit.

Exposes tools grouped by prefix:
- revit.*  — Revit plugin bridge (WebSocket)
- odoo.*   — Odoo 18 via the existing mcp-odoo server
- docs.*   — Firecrawl RAG over revitapidocs.com + odoo docs
- dev.*    — development aids, only mounted when --dev is set

Run modes:
- stdio (default) — for Claude Desktop / Claude Code / mcp-inspector
- http            — for the React dashboard
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from typing import Literal

from fastmcp import FastMCP

from djp_mcp import __version__
from djp_mcp.annotation_tools import register_annotation_tools
from djp_mcp.architecture_tools import register_architecture_tools
from djp_mcp.batch_tools import register_batch_tools
from djp_mcp.common_tools import (
    register_common_tools,
    register_discovery_resources,
    register_normativa_resources,
)
from djp_mcp.dev_tools import register_dev_tools
from djp_mcp.elevations_tools import register_elevation_tools
from djp_mcp.habitability_tools import register_habitability_tools
from djp_mcp.ifc_tools import register_ifc_tools
from djp_mcp.materials_tools import register_materials_tools
from djp_mcp.odoo_budget_tools import register_odoo_budget_tools
from djp_mcp.primitives_tools import (
    register_bedroom_tools,
    register_house_tools,
    register_primitive_tools,
)
from djp_mcp.query_tools import register_modify_tools, register_query_tools
from djp_mcp.revit_client import RevitClient
from djp_mcp.roof_tools import register_roof_tools
from djp_mcp.schedules_tools import register_schedules_tools
from djp_mcp.sections_tools import register_section_tools
from djp_mcp.sheets_tools import register_sheets_tools
from djp_mcp.validator_tools import register_validator_tools

log = logging.getLogger("djp_mcp")


def build_server(*, dev: bool, revit_ws_url: str, revit_token: str | None) -> FastMCP:
    mcp = FastMCP(
        name="djp-revit",
        instructions=(
            "Bridge between Autodesk Revit (via C# .addin over WebSocket), Odoo 18, "
            "and Firecrawl-indexed documentation. Always confirm dry-run previews "
            "before applying writes to Revit or Odoo."
        ),
    )

    # RevitClient is held in closures by the tool factories below (register_dev_tools
    # keeps its own reference). FastMCP has no mcp.state dict; share state via closures
    # or lifespan context managers — see docs/decisions for the pattern we settled on.
    revit = RevitClient(url=revit_ws_url, token=revit_token)

    # IFC-backed tools are safe read-only; always available so the Linux dev
    # flow works even when --dev is off.
    register_ifc_tools(mcp)

    # Real Revit writes — always available; dry-run by default at the tool layer.
    register_architecture_tools(mcp, revit)
    register_query_tools(mcp, revit)
    register_modify_tools(mcp, revit)

    # Odoo-inspired generic pivot + discovery Resources (see
    # docs/decisions/2026-04-19-odoo-mcp-pattern.md). Always-on because
    # they are read-only / pass-through and cheap in tokens.
    register_common_tools(mcp, revit)
    register_discovery_resources(mcp, revit)
    register_normativa_resources(mcp)

    # Batch operations — multiple ops in one Revit Transaction.
    register_batch_tools(mcp, revit)

    # High-level primitives — "create bathroom / bedroom" with built-in
    # wet-wall principle, door-opens-outward, Neufert clearances, etc.
    # Turn a single LLM tool call into a full, normativa-compliant layout.
    register_primitive_tools(mcp, revit)
    register_bedroom_tools(mcp, revit)
    register_house_tools(mcp)

    # Skill validators — bioclimática, zonificación, adyacencias, estructural.
    # Each is a pure function over Normativa; exposed so the LLM can verify
    # proposed placements *before* committing to Revit.
    register_validator_tools(mcp)

    # Habitability audit — full room walkthrough test (area, light, clearances).
    register_habitability_tools(mcp, revit)

    # 10-agents merge: documentation + budget + structural extras.
    register_schedules_tools(mcp, revit)
    register_sheets_tools(mcp, revit)
    register_elevation_tools(mcp, revit)
    register_section_tools(mcp, revit)
    register_roof_tools(mcp, revit)
    register_materials_tools(mcp, revit)
    register_odoo_budget_tools(mcp, revit)

    # Smart annotations — labels placed in clear zones (no overlap with walls
    # or furniture). Includes audit tool for misplaced text.
    register_annotation_tools(mcp, revit)

    if dev:
        register_dev_tools(mcp, revit)
        log.info("dev tools registered (prefix 'dev')")

    # Real Revit/Odoo/docs sub-servers land in Fase 1+; kept as TODO here
    # to avoid shipping placeholder tools that pollute the LLM's tool list.

    return mcp


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="djp-mcp",
        description="FastMCP orchestrator for DJP-MCP-Revit",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default=os.environ.get("DJP_TRANSPORT", "stdio"),
        help="MCP transport (default: stdio; env DJP_TRANSPORT)",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("DJP_HTTP_HOST", "127.0.0.1"),
        help="HTTP host when --transport=http (default 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("DJP_HTTP_PORT", "8765")),
        help="HTTP port when --transport=http (default 8765)",
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        default=os.environ.get("DJP_DEV", "0") == "1",
        help="Enable dev-only tools (dev.*), compact emit, dry-run defaults.",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("DJP_LOG_LEVEL", "INFO"),
        help="DEBUG / INFO / WARNING / ERROR",
    )
    parser.add_argument("--version", action="version", version=f"djp-mcp {__version__}")
    args = parser.parse_args()

    _configure_logging(args.log_level)
    log.info("starting djp-mcp %s (transport=%s, dev=%s)", __version__, args.transport, args.dev)

    revit_url = os.environ.get("DJP_REVIT_WS_URL", "ws://127.0.0.1:17820")
    revit_token = os.environ.get("DJP_REVIT_WS_TOKEN")

    mcp = build_server(dev=args.dev, revit_ws_url=revit_url, revit_token=revit_token)

    transport: Literal["stdio", "http"] = args.transport  # type: ignore[assignment]
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
