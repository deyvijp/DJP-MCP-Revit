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
        try:
            result = await revit.call("Architecture.CreateWall", payload)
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
        return {"ok": True, **result}
