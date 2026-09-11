"""Generic pivot tool and MCP Resources for discovery.

Inspired by the Odoo MCP (`execute_method` + `odoo://models` resources):
one generic entry point that routes to any CommandSet command, plus
read-only Resources so the LLM can discover the document state (Levels,
WallTypes, DoorTypes) before invoking the pivot.

See `docs/decisions/2026-04-19-odoo-mcp-pattern.md` for the rationale.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp._envelope import safe_call
from djp_mcp.revit_client import RevitClient


def register_common_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Generic pivot tool — routes by command name."""

    @mcp.tool(name="revit_execute_command")
    async def execute_command(
        ctx: Context,
        command: Annotated[
            str,
            Field(
                description=(
                    "CommandSet name exposed by the plugin, e.g. "
                    "'Architecture.CreateWall', 'Query.ListWalls', "
                    "'Modify.FlipElement'. List via resource revit://commands."
                ),
            ),
        ],
        params: Annotated[
            dict[str, Any] | None,
            Field(
                description=(
                    "Command parameters as a JSON object. Shape depends on "
                    "the command — discover the available command names via "
                    "the resource `revit://commands`, then check the plugin "
                    "source for each command's exact parameter schema."
                ),
            ),
        ] = None,
        apply: Annotated[
            bool,
            Field(
                description=(
                    "When the command supports a `dry_run` flag, the pivot "
                    "sets dry_run = not apply. Defaults to False (dry-run)."
                ),
            ),
        ] = False,
    ) -> dict[str, Any]:
        """Generic dispatcher for any CommandSet command in the Revit plugin.

        Lets the LLM call commands that were hot-loaded after this server
        started, without requiring a Python wrapper for each one. For
        frequently-used commands prefer the specific tools (`revit_create_wall`,
        `revit_list_walls`, …) — they have better schemas and docstrings.
        """
        effective = dict(params or {})
        # Only inject dry_run if the caller hasn't already — some commands
        # don't support the flag, e.g. Query.*; safer to let the caller decide.
        if "dry_run" not in effective:
            effective["dry_run"] = not apply
        await ctx.info(f"revit_execute_command '{command}' apply={apply}")
        return await safe_call(revit, command, effective)


def register_discovery_resources(mcp: FastMCP, revit: RevitClient) -> None:
    """MCP Resources exposing read-only document state."""

    @mcp.resource("revit://document_info")
    async def document_info() -> str:
        """Active document title, path, units, active view, level count."""
        env = await safe_call(revit, "Query.GetDocumentInfo")
        return json.dumps(env, ensure_ascii=False, indent=2)

    @mcp.resource("revit://levels")
    async def levels() -> str:
        """Levels in the active document, with id, name, elevation (m)."""
        env = await safe_call(revit, "Query.GetDocumentInfo")
        if not env.get("ok"):
            return json.dumps(env, ensure_ascii=False, indent=2)
        result = env["result"]
        return json.dumps(
            {"ok": True, "levels": result.get("levels", [])},
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("revit://wall_types")
    async def wall_types() -> str:
        """WallType (`Muro básico : <name>`) FamilySymbols available in the document."""
        env = await safe_call(revit, "Query.ListWallTypes")
        return json.dumps(env, ensure_ascii=False, indent=2)

    @mcp.resource("revit://door_types")
    async def door_types() -> str:
        """Door FamilySymbols (e.g. `Puerta de 1 hoja : 80 x 210 cm`) loaded in the document."""
        env = await safe_call(revit, "Query.ListDoorTypes")
        return json.dumps(env, ensure_ascii=False, indent=2)

    @mcp.resource("revit://commands")
    async def commands() -> str:
        """Every CommandSet command registered in the running plugin.

        Use this when you want to know whether a command exists before
        calling `revit_execute_command`. Equivalent to `System.ListCommands`.
        """
        env = await safe_call(revit, "System.ListCommands")
        return json.dumps(env, ensure_ascii=False, indent=2)


def register_normativa_resources(mcp: FastMCP) -> None:
    """Expose local building-code data (per country) as MCP Resources.

    Data lives in `djp_mcp/normativas/data/<COUNTRY>/` and is read-only.
    The LLM can fetch these resources on demand when it needs to know
    *the rule* (wall thicknesses, min room areas, clearances, R-007/R-022).

    Current countries: RD, PA (stub), MX (stub).
    """
    from djp_mcp.normativas import CATEGORIES, Normativa, list_countries

    @mcp.resource("normativa://countries")
    async def countries() -> str:
        """ISO codes of countries with normativa data available."""
        return json.dumps(
            {"countries": list_countries(), "categories": list(CATEGORIES)},
            ensure_ascii=False,
            indent=2,
        )

    # A single generic handler with a templated URI would be cleaner, but
    # FastMCP 2.x exposes templated resources only if every param is typed —
    # spelling out the RD ones explicitly is terser and keeps the URI stable.

    @mcp.resource("normativa://RD/meta")
    async def rd_meta() -> str:
        """RD — country metadata, source citations, data version."""
        return json.dumps(Normativa("RD").meta, ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/walls")
    async def rd_walls() -> str:
        """RD — wall thicknesses per use (fachada, medianero, partición, etc.)."""
        return json.dumps(Normativa("RD").category("walls"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/closets")
    async def rd_closets() -> str:
        """RD — closet min dimensions (empotrado, walkin, vestidor)."""
        return json.dumps(Normativa("RD").category("closets"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/doors")
    async def rd_doors() -> str:
        """RD — door min widths per use (R-007 accesibilidad)."""
        return json.dumps(Normativa("RD").category("doors"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/rooms")
    async def rd_rooms() -> str:
        """RD — min room areas + ventilation/illumination ratios (R-022)."""
        return json.dumps(Normativa("RD").category("rooms"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/bathrooms")
    async def rd_bathrooms() -> str:
        """RD — bathroom fixture clearances (R-008) + wet-wall principle."""
        return json.dumps(Normativa("RD").category("bathrooms"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/clearances")
    async def rd_clearances() -> str:
        """RD — ergonomic clearances (Neufert + R-007 local modifications)."""
        return json.dumps(Normativa("RD").category("clearances"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/bioclimatica")
    async def rd_bioclimatica() -> str:
        """RD — solar orientation rules per city (Santo Domingo, Santiago, …).

        Use to decide window placement (avoid west sun) and room orientation
        (bedrooms east, living north) in a tropical 18-20°N climate.
        """
        return json.dumps(Normativa("RD").category("bioclimatica"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/zonificacion")
    async def rd_zonificacion() -> str:
        """RD — zoning: social / servicio / privada / circulacion + transition rules.

        Use to prevent invalid adjacencies (e.g. bedroom door directly onto
        living room) and to plan hallways/buffers between zones.
        """
        return json.dumps(Normativa("RD").category("zonificacion"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/adyacencias")
    async def rd_adyacencias() -> str:
        """RD — adjacency graph (bubble diagram): which rooms must/should/must-not
        be pegados. Mathematical base for space planning."""
        return json.dumps(Normativa("RD").category("adyacencias"), ensure_ascii=False, indent=2)

    @mcp.resource("normativa://RD/estructural")
    async def rd_estructural() -> str:
        """RD — structural grid + R-001 circulaciones: column spacing, beam depths,
        pasillo/escalera min widths. Makes the plan buildable."""
        return json.dumps(Normativa("RD").category("estructural"), ensure_ascii=False, indent=2)
