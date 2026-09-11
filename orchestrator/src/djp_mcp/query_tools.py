"""FastMCP tools para Query.* y Modify.* del plugin Revit.

Son read-only queries + operaciones de modificación que habilitan el
workflow de self-correction del agente. Ver
`docs/plans/2026-04-18-100-percent-exactness.md`.
"""

from __future__ import annotations

import base64
from typing import Annotated, Any

from fastmcp import Context, FastMCP
from fastmcp.utilities.types import Image
from pydantic import Field

from djp_mcp.revit_client import (
    RevitAuthError,
    RevitClient,
    RevitCommandError,
    RevitNotConnectedError,
)


def _error_dict(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, RevitAuthError):
        return {"ok": False, "reason": "auth failed", "hint": str(exc)}
    if isinstance(exc, RevitNotConnectedError):
        return {"ok": False, "reason": str(exc)}
    if isinstance(exc, RevitCommandError):
        return {"ok": False, "reason": exc.code, "hint": exc.message}
    return {"ok": False, "reason": type(exc).__name__, "hint": str(exc)}


def register_query_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_get_document_info")
    async def get_document_info(ctx: Context) -> dict[str, Any]:
        """Return document title, units, active view and level list."""
        await ctx.info("revit_get_document_info")
        try:
            return {"ok": True, **await revit.call("Query.GetDocumentInfo")}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_list_walls")
    async def list_walls(ctx: Context) -> dict[str, Any]:
        """List walls with id, type, length_m, start/end XY, level."""
        await ctx.info("revit_list_walls")
        try:
            return {"ok": True, **await revit.call("Query.ListWalls")}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_list_rooms")
    async def list_rooms(ctx: Context) -> dict[str, Any]:
        """List placed rooms with name, number, area_m2, location."""
        await ctx.info("revit_list_rooms")
        try:
            return {"ok": True, **await revit.call("Query.ListRooms")}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_list_window_types")
    async def list_window_types(ctx: Context) -> dict[str, Any]:
        """List all window FamilySymbols loaded in the document (type_name, width_m, height_m)."""
        await ctx.info("revit_list_window_types")
        try:
            return {"ok": True, **await revit.call("Query.ListWindowTypes")}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_list_doors")
    async def list_doors(ctx: Context) -> dict[str, Any]:
        """List door instances with host wall id, type, location, flipped flags."""
        await ctx.info("revit_list_doors")
        try:
            return {"ok": True, **await revit.call("Query.ListDoors")}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_get_element_at")
    async def get_element_at(
        ctx: Context,
        x: Annotated[float, Field(description="X in meters.")],
        y: Annotated[float, Field(description="Y in meters.")],
        radius_m: Annotated[
            float, Field(ge=0, description="Radius to search for nearby walls.")
        ] = 0.3,
    ) -> dict[str, Any]:
        """Return room at (x,y) and walls within radius. Useful to verify placement."""
        payload = {"x": x, "y": y, "radius_m": radius_m}
        await ctx.info(f"revit_get_element_at ({x},{y}) r={radius_m}")
        try:
            return {"ok": True, **await revit.call("Query.GetElementAt", payload)}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_export_png")
    async def export_png(
        ctx: Context,
        view_name: Annotated[
            str | None, Field(description="View to export; active if omitted.")
        ] = None,
        width_px: Annotated[int, Field(gt=0, description="PNG width in pixels.")] = 1600,
    ) -> Image | dict[str, Any]:
        """Export a view as PNG and return the image inline (MCP Image resource)."""
        payload = {"view_name": view_name, "width_px": width_px}
        await ctx.info(f"revit_export_png view={view_name} w={width_px}")
        try:
            result = await revit.call("View.ExportPng", payload)
            png_bytes = base64.b64decode(result["png_base64"])
            return Image(data=png_bytes, format="png")
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_extract_plan")
    async def extract_plan(
        ctx: Context,
        level_name: Annotated[
            str | None,
            Field(description="Level to extract. None = active document default."),
        ] = None,
        x_min: Annotated[
            float | None,
            Field(
                description=(
                    "2D bbox filter — minimum X (meters, west edge). "
                    "Leave all four bbox bounds None for the full level."
                ),
            ),
        ] = None,
        y_min: Annotated[
            float | None,
            Field(
                description=(
                    "2D bbox filter — minimum Y (meters, south edge). "
                    "Must be passed together with x_min/x_max/y_max."
                ),
            ),
        ] = None,
        x_max: Annotated[
            float | None,
            Field(
                description=(
                    "2D bbox filter — maximum X (meters, east edge). "
                    "Must be > x_min and passed with the other bounds."
                ),
            ),
        ] = None,
        y_max: Annotated[
            float | None,
            Field(
                description=(
                    "2D bbox filter — maximum Y (meters, north edge). "
                    "Must be > y_min and passed with the other bounds."
                ),
            ),
        ] = None,
        include_furniture: Annotated[
            bool,
            Field(description="Include furniture + plumbing + appliances (default True)."),
        ] = True,
    ) -> dict[str, Any]:
        """Return the full spatial/semantic state of the plan as structured JSON.

        This is the **LLM-native alternative to PNG export**: instead of a
        rasterized image, you get every room, wall, opening and piece of
        furniture with exact coordinates, dimensions, types and relationships.

        Use cases:
        - Propose layout variants from the existing model (no pixel-counting).
        - Validate clearances with centimetric precision.
        - Pick wall/opening ids for batch modifications without ListWalls +
          ListDoors + ListRooms round-trips.

        Returns a JSON with `rooms`, `walls`, `openings`, `furniture`, each
        with `id`, coordinates in meters, and metadata.
        """
        bbox = None
        if any(v is not None for v in (x_min, y_min, x_max, y_max)):
            if None in (x_min, y_min, x_max, y_max):
                return {
                    "ok": False,
                    "reason": "bbox requires all 4 bounds or none",
                    "hint": "Pass x_min, y_min, x_max, y_max together, or all None.",
                }
            bbox = {"x_min": x_min, "y_min": y_min, "x_max": x_max, "y_max": y_max}

        payload: dict[str, Any] = {"include_furniture": include_furniture}
        if level_name:
            payload["level_name"] = level_name
        if bbox:
            payload["bbox"] = bbox

        await ctx.info(f"revit_extract_plan level={level_name} bbox={bbox}")
        try:
            return {"ok": True, **await revit.call("Query.ExtractPlan", payload)}
        except Exception as exc:
            return _error_dict(exc)


def register_modify_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_create_window")
    async def create_window(
        ctx: Context,
        wall_id: Annotated[int, Field(description="Host wall element id.")],
        offset_m: Annotated[
            float,
            Field(ge=0, description="Distance from wall start to window center (meters)."),
        ],
        sill_height_m: Annotated[
            float,
            Field(ge=0, description="Sill height above level (meters). Default 1.0m."),
        ] = 1.0,
        type_name: Annotated[
            str | None,
            Field(description="Window type name. Use revit_list_window_types. None = first loaded."),
        ] = None,
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run.")
        ] = False,
    ) -> dict[str, Any]:
        """Place a window on a wall.

        Mirrors revit_create_door: specify the host wall, offset from wall
        start (to center the window), sill height, and optionally a type name.
        Use revit_list_window_types to see available types with their widths.
        Defaults to dry-run; pass apply=True to commit.
        """
        payload: dict[str, Any] = {
            "wall_id": wall_id,
            "offset_m": offset_m,
            "sill_height_m": sill_height_m,
            "dry_run": not apply,
        }
        if type_name:
            payload["type_name"] = type_name
        await ctx.info(
            f"revit_create_window apply={apply} wall={wall_id} "
            f"offset={offset_m} sill={sill_height_m} type={type_name}"
        )
        try:
            return {"ok": True, **await revit.call("Architecture.CreateWindow", payload)}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_move_element")
    async def move_element(
        ctx: Context,
        element_id: Annotated[int, Field(description="Element id to move.")],
        dx_m: Annotated[float, Field(description="Translation in X (meters).")] = 0.0,
        dy_m: Annotated[float, Field(description="Translation in Y (meters).")] = 0.0,
        dz_m: Annotated[float, Field(description="Translation in Z (meters).")] = 0.0,
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run.")
        ] = False,
    ) -> dict[str, Any]:
        """Translate an element by (dx, dy, dz) meters."""
        payload = {
            "element_id": element_id,
            "dx_m": dx_m,
            "dy_m": dy_m,
            "dz_m": dz_m,
            "dry_run": not apply,
        }
        await ctx.info(
            f"revit_move_element apply={apply} id={element_id} "
            f"d=({dx_m},{dy_m},{dz_m})"
        )
        try:
            return {"ok": True, **await revit.call("Modify.MoveElement", payload)}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_copy_elements")
    async def copy_elements(
        ctx: Context,
        element_ids: Annotated[
            list[int],
            Field(description="Element ids to copy. Anything: walls, doors, furniture, stairs..."),
        ],
        dx_m: Annotated[float, Field(description="Translation in X (meters).")] = 0.0,
        dy_m: Annotated[float, Field(description="Translation in Y (meters).")] = 0.0,
        dz_m: Annotated[float, Field(description="Translation in Z (meters).")] = 0.0,
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run.")
        ] = False,
    ) -> dict[str, Any]:
        """Copy N elements with (dx, dy, dz) translation in ONE Transaction.

        Uses Revit's native Ctrl+C/Ctrl+V — preserves families, hosted
        elements (doors on walls), annotations, dimensions, everything.
        Combine with `revit_get_selection` (or pick ids from list_walls etc.)
        for a full-model replica.
        """
        payload = {
            "element_ids": element_ids,
            "dx_m": dx_m, "dy_m": dy_m, "dz_m": dz_m,
            "dry_run": not apply,
        }
        await ctx.info(
            f"revit_copy_elements apply={apply} count={len(element_ids)} "
            f"d=({dx_m},{dy_m},{dz_m})"
        )
        try:
            return {"ok": True, **await revit.call("Modify.CopyElements", payload)}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_get_selection")
    async def get_selection(ctx: Context) -> dict[str, Any]:
        """Return elements currently selected in Revit, grouped by Category.

        Use this to inventory what the user considers 'the full plan' before
        replicating/copying — avoids forgetting categories like Furniture
        or Stairs that are off the wall/door radar.
        """
        await ctx.info("revit_get_selection")
        try:
            return {"ok": True, **await revit.call("Query.GetSelection", {})}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_flip_element")
    async def flip_element(
        ctx: Context,
        element_id: Annotated[int, Field(description="Door/window element id.")],
        axis: Annotated[
            str,
            Field(
                description=(
                    "'facing' | 'hand' | 'both'. "
                    "DOORS: use 'facing' to swap interior/exterior swing "
                    "(symptom of wrong choice = door opens into the wrong room, "
                    "e.g. into a bathroom instead of out toward the hall). "
                    "Use 'hand' to swap which jamb the hinge is on "
                    "(symptom = handle ends up against the adjacent wall, "
                    "blocking the swing). "
                    "WINDOWS: 'facing' flips inside/outside (matters when the "
                    "family has an asymmetric sill or shutters); 'hand' is "
                    "rarely used. "
                    "Use 'both' only when the source family was modeled fully "
                    "mirrored. When unsure on a door, try 'facing' first."
                ),
            ),
        ] = "facing",
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run.")
        ] = False,
    ) -> dict[str, Any]:
        """Flip a door/window along its facing or hand axis."""
        payload = {"element_id": element_id, "axis": axis, "dry_run": not apply}
        await ctx.info(f"revit_flip_element apply={apply} id={element_id} axis={axis}")
        try:
            return {"ok": True, **await revit.call("Modify.FlipElement", payload)}
        except Exception as exc:
            return _error_dict(exc)
