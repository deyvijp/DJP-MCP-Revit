"""Architecture-domain tools that wrap Revit CommandSet commands.

Production-grade (not `dev_*`) so architects can call them from any LLM client.
Every write defaults to `dry_run=True`; the LLM must explicitly pass
`apply=True` to commit — this is project rule #2 applied at the tool boundary.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.revit_client import (
    RevitAuthError,
    RevitClient,
    RevitCommandError,
    RevitNotConnectedError,
)


def register_architecture_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_create_wall")
    async def create_wall(
        ctx: Context,
        start_x: Annotated[float, Field(description="Start X coordinate in meters.")],
        start_y: Annotated[float, Field(description="Start Y coordinate in meters.")],
        end_x: Annotated[float, Field(description="End X coordinate in meters.")],
        end_y: Annotated[float, Field(description="End Y coordinate in meters.")],
        height_m: Annotated[float, Field(gt=0, description="Wall height in meters.")] = 3.0,
        level_name: Annotated[
            str | None,
            Field(description="Level name (case-insensitive). Defaults to the lowest level."),
        ] = None,
        wall_type_name: Annotated[
            str | None,
            Field(description="Wall type name. Defaults to the first Basic wall."),
        ] = None,
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run preview."),
        ] = False,
    ) -> dict[str, Any]:
        """Create a straight wall in the active Revit document.

        Returns a preview when `apply=False` (default). Actual writes are wrapped
        in a Revit Transaction with rollback on exception, per project rule #1.
        """
        payload = {
            "start": {"x": start_x, "y": start_y},
            "end": {"x": end_x, "y": end_y},
            "height_m": height_m,
            "level_name": level_name,
            "wall_type_name": wall_type_name,
            "dry_run": not apply,
        }
        await ctx.info(
            f"revit_create_wall apply={apply} "
            f"start=({start_x},{start_y}) end=({end_x},{end_y}) h={height_m}m"
        )
        _connect_hint = (
            "Ensure Revit is open with the DJP plugin loaded and a document active."
        )
        try:
            result = await revit.call("Architecture.CreateWall", payload)
        except RevitAuthError as exc:
            return {
                "ok": False,
                "reason": "auth failed",
                "hint": f"{exc}. {_connect_hint}",
            }
        except RevitNotConnectedError as exc:
            return {
                "ok": False,
                "reason": str(exc),
                "hint": _connect_hint,
            }
        except RevitCommandError as exc:
            return {
                "ok": False,
                "reason": exc.code,
                "hint": f"{exc.message}. {_connect_hint}",
            }
        return {"ok": True, **result}

    @mcp.tool(name="revit_create_room")
    async def create_room(
        ctx: Context,
        name: Annotated[str, Field(description="Room label, e.g. 'Dormitorio 1'.")],
        x: Annotated[float, Field(description="Point inside the enclosed area (X, meters).")],
        y: Annotated[float, Field(description="Point inside the enclosed area (Y, meters).")],
        number: Annotated[
            str | None, Field(description="Room number; auto-generated if omitted.")
        ] = None,
        level_name: Annotated[
            str | None, Field(description="Level name; defaults to the lowest level.")
        ] = None,
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run preview.")
        ] = False,
    ) -> dict[str, Any]:
        """Place a named Room at a 2D point. Adds a visible RoomTag in the active plan view."""
        payload = {
            "name": name,
            "x": x,
            "y": y,
            "number": number,
            "level_name": level_name,
            "dry_run": not apply,
        }
        await ctx.info(f"revit_create_room apply={apply} name='{name}' at=({x},{y})")
        try:
            result = await revit.call("Architecture.CreateRoom", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}
        return {"ok": True, **result}

    @mcp.tool(name="revit_create_text_note")
    async def create_text_note(
        ctx: Context,
        text: Annotated[str, Field(description="Text shown in the active view, e.g. '3.00 m'.")],
        x: Annotated[float, Field(description="X coordinate in meters.")],
        y: Annotated[float, Field(description="Y coordinate in meters.")],
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run preview.")
        ] = False,
    ) -> dict[str, Any]:
        """Place a TextNote at a 2D point in the active plan view (e.g. a wall length label)."""
        payload = {"text": text, "x": x, "y": y, "dry_run": not apply}
        await ctx.info(f"revit_create_text_note apply={apply} text='{text}' at=({x},{y})")
        try:
            result = await revit.call("Annotation.CreateTextNote", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}
        return {"ok": True, **result}

    @mcp.tool(name="revit_list_door_types")
    async def list_door_types(ctx: Context) -> dict[str, Any]:
        """List door FamilySymbols loaded in the active document."""
        await ctx.info("revit_list_door_types")
        try:
            return await revit.call("Query.ListDoorTypes", {})
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}

    @mcp.tool(name="revit_create_door")
    async def create_door(
        ctx: Context,
        wall_id: Annotated[int, Field(description="Host wall element id.")],
        offset_m: Annotated[
            float,
            Field(ge=0, description="Offset from wall start in meters (center of door)."),
        ],
        type_name: Annotated[
            str | None,
            Field(description="Door type name; defaults to the first available."),
        ] = None,
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run preview.")
        ] = False,
    ) -> dict[str, Any]:
        """Place a door hosted on a wall at given offset from wall start."""
        payload = {
            "wall_id": wall_id,
            "offset_m": offset_m,
            "type_name": type_name,
            "dry_run": not apply,
        }
        await ctx.info(f"revit_create_door apply={apply} wall={wall_id} offset={offset_m}m")
        try:
            result = await revit.call("Architecture.CreateDoor", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}
        return {"ok": True, **result}

    @mcp.tool(name="revit_create_linear_dimension")
    async def create_linear_dimension(
        ctx: Context,
        wall_ids: Annotated[
            list[int],
            Field(min_length=2, description="Wall element ids to chain-dimension."),
        ],
        dim_line_start_x: Annotated[float, Field(description="Dim line start X (meters).")],
        dim_line_start_y: Annotated[float, Field(description="Dim line start Y (meters).")],
        dim_line_end_x: Annotated[float, Field(description="Dim line end X (meters).")],
        dim_line_end_y: Annotated[float, Field(description="Dim line end Y (meters).")],
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run preview.")
        ] = False,
    ) -> dict[str, Any]:
        """Create a real associative Revit Dimension chaining N walls onto one dimension line.

        Horizontal dim line → measures X distances between vertical walls.
        Vertical dim line → measures Y distances between horizontal walls.
        """
        payload = {
            "wall_ids": wall_ids,
            "dim_start": {"x": dim_line_start_x, "y": dim_line_start_y},
            "dim_end": {"x": dim_line_end_x, "y": dim_line_end_y},
            "dry_run": not apply,
        }
        await ctx.info(f"revit_create_linear_dimension apply={apply} walls={len(wall_ids)}")
        try:
            result = await revit.call("Annotation.CreateLinearDimension", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}
        return {"ok": True, **result}

    @mcp.tool(name="revit_delete_elements")
    async def delete_elements(
        ctx: Context,
        element_ids: Annotated[
            list[int],
            Field(description="Element ids to delete (as returned by other revit_* tools)."),
        ],
        apply: Annotated[
            bool, Field(description="Set True to commit. Defaults to dry-run preview.")
        ] = False,
    ) -> dict[str, Any]:
        """Delete one or more elements by id. Use this to discard a proposed variant."""
        payload = {"element_ids": element_ids, "dry_run": not apply}
        await ctx.info(f"revit_delete_elements apply={apply} count={len(element_ids)}")
        try:
            result = await revit.call("Architecture.DeleteElement", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": str(exc)}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc)}
        except RevitCommandError as exc:
            return {"ok": False, "reason": exc.code, "hint": exc.message}
        return {"ok": True, **result}
