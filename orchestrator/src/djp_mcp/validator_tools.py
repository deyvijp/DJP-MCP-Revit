"""FastMCP tools exposing the validators from `validators.py`.

These are the "skill filters" of the MCP: the LLM can ask "is this
window side OK for a bedroom?" and get a grounded answer — not guess.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.validators import (
    validate_bioclimatic_window,
    validate_circulation_width,
    validate_grid_alignment,
    validate_plan_measurements,
    validate_program_adjacencies,
    validate_room_adjacency_zoning,
)


def register_validator_tools(mcp: FastMCP) -> None:
    """Skill validators: bioclimatic, zoning, adjacency, structural."""

    @mcp.tool(name="validate_bioclimatic")
    async def bio(
        ctx: Context,
        window_side: Annotated[
            Literal["north", "south", "east", "west"],
            Field(description="Cardinal side of the proposed window."),
        ],
        room_kind: Annotated[
            str,
            Field(description="'bedroom_principal', 'living_room', 'kitchen', etc."),
        ],
        country: Annotated[str, Field()] = "RD",
        has_west_protection: Annotated[
            bool,
            Field(description="True if the west window has an overhang/persiana."),
        ] = False,
    ) -> dict[str, Any]:
        """Check if a window placement respects solar orientation rules.

        For RD (lat 18-20°N), west windows are brutal 13-18h. Bedrooms ideal
        east. Living rooms north. Returns violations with suggestions.
        """
        await ctx.info(f"validate_bioclimatic side={window_side} room={room_kind}")
        vs = validate_bioclimatic_window(
            window_side, room_kind, country, has_west_protection
        )
        return {
            "ok": len(vs) == 0,
            "violations": [
                {
                    "severity": v.severity,
                    "code": v.code,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in vs
            ],
        }

    @mcp.tool(name="validate_zoning")
    async def zone(
        ctx: Context,
        room_a_kind: Annotated[str, Field(description="First room kind.")],
        room_b_kind: Annotated[str, Field(description="Second room kind.")],
        are_directly_connected: Annotated[
            bool, Field(description="True if a door connects them.")
        ] = False,
        country: Annotated[str, Field()] = "RD",
    ) -> dict[str, Any]:
        """Validate the zoning relationship between two rooms (social /
        servicio / privada). Catches e.g. bedroom door onto living room.
        """
        await ctx.info(
            f"validate_zoning a={room_a_kind} b={room_b_kind} direct={are_directly_connected}"
        )
        vs = validate_room_adjacency_zoning(
            room_a_kind, room_b_kind, are_directly_connected, country
        )
        return {
            "ok": len(vs) == 0,
            "violations": [
                {
                    "severity": v.severity,
                    "code": v.code,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in vs
            ],
        }

    @mcp.tool(name="validate_program_adjacencies")
    async def adj(
        ctx: Context,
        rooms_in_program: Annotated[
            list[str],
            Field(description="List of room kinds in the floor plan."),
        ],
        actual_adjacencies: Annotated[
            list[tuple[str, str]],
            Field(description="List of pairs of room kinds that share a wall/door."),
        ],
        country: Annotated[str, Field()] = "RD",
    ) -> dict[str, Any]:
        """Validate the adjacency graph of a whole floor plan against the
        bubble-diagram rules (must/should/must-not adjacencies).
        """
        await ctx.info(
            f"validate_program_adjacencies rooms={len(rooms_in_program)} adj={len(actual_adjacencies)}"
        )
        vs = validate_program_adjacencies(rooms_in_program, actual_adjacencies, country)
        return {
            "ok": not any(v.severity == "error" for v in vs),
            "violations": [
                {
                    "severity": v.severity,
                    "code": v.code,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in vs
            ],
        }

    @mcp.tool(name="validate_structural_grid")
    async def grid(
        ctx: Context,
        walls: Annotated[
            list[list[float]],
            Field(description="List of [x1,y1,x2,y2] wall coordinates in meters."),
        ],
        grid_x_spacing_m: Annotated[float, Field(gt=0)] = 4.0,
        grid_y_spacing_m: Annotated[float, Field(gt=0)] = 4.0,
        origin_x_m: Annotated[float, Field()] = 0.0,
        origin_y_m: Annotated[float, Field()] = 0.0,
        tolerance_m: Annotated[float, Field(ge=0)] = 0.15,
        country: Annotated[str, Field()] = "RD",
    ) -> dict[str, Any]:
        """Check that wall endpoints snap to a structural column grid.

        Default 4m x 4m grid, 15cm tolerance (column 30cm absorbs misalignment).
        Flags walls that would require unsupported cantilever beams.
        """
        await ctx.info(
            f"validate_structural_grid walls={len(walls)} spacing={grid_x_spacing_m}x{grid_y_spacing_m}"
        )
        wall_tuples = [(w[0], w[1], w[2], w[3]) for w in walls]
        vs = validate_grid_alignment(
            wall_tuples,
            grid_x_spacing_m,
            grid_y_spacing_m,
            grid_origin=(origin_x_m, origin_y_m),
            tolerance_m=tolerance_m,
            country=country,
        )
        return {
            "ok": len(vs) == 0,
            "violations": [
                {
                    "severity": v.severity,
                    "code": v.code,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in vs
            ],
        }

    @mcp.tool(name="validate_plan_measurements")
    async def plan_measurements(
        ctx: Context,
        plan: Annotated[
            dict[str, Any],
            Field(
                description=(
                    "LayoutPlan dict (from revit_propose_bathroom/bedroom). "
                    "Keys: room_kind, bbox, fixtures, openings."
                )
            ),
        ],
        country: Annotated[str, Field()] = "RD",
    ) -> dict[str, Any]:
        """Run ALL minimum-measurement validators against a layout plan.

        **When to use this vs the individual validators:**
        - Use `validate_plan_measurements` for a **full audit** of a proposed
          plan (it bundles bathroom clearances + ventilation + adjacencies in
          one call). Preferred path after `revit_propose_*`.
        - Use the individual validators (`validate_corridor`,
          `validate_bioclimatic`, `validate_zoning`,
          `validate_program_adjacencies`, `validate_structural_grid`) for a
          **single check** on an isolated parameter — useful while iterating
          on one decision (e.g. only checking corridor width).

        Returns rich violations with:
        - `value_actual` vs `value_required` (both in SI units).
        - `reference` to the norma (R-008, R-022, Neufert).
        - `why_matters` — the functional reason.
        - `suggestion` — concrete step to fix.

        Use after `revit_propose_bathroom/bedroom` to verify compliance
        BEFORE `revit_apply_*`.
        """
        await ctx.info(f"validate_plan_measurements kind={plan.get('room_kind')}")
        return validate_plan_measurements(plan, country=country)

    @mcp.tool(name="validate_corridor")
    async def corridor(
        ctx: Context,
        corridor_width_m: Annotated[float, Field(gt=0)],
        accessible: Annotated[
            bool, Field(description="True = must meet R-007 accessibility (1.20m).")
        ] = False,
        country: Annotated[str, Field()] = "RD",
    ) -> dict[str, Any]:
        """Check that a corridor width meets R-001 (0.90m residential, 1.20m
        accessible).

        **Single-check validator**: use this when iterating on corridor
        width in isolation. For a full plan audit run
        `validate_plan_measurements` instead — it bundles every relevant
        check in one call.
        """
        await ctx.info(f"validate_corridor w={corridor_width_m} accessible={accessible}")
        vs = validate_circulation_width(corridor_width_m, country, accessible)
        return {
            "ok": len(vs) == 0,
            "violations": [
                {
                    "severity": v.severity,
                    "code": v.code,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in vs
            ],
        }
