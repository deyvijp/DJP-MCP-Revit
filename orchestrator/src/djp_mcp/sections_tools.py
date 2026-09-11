"""Section view tools — wraps the `View.CreateSection` plugin command.

A section view (corte) cuts vertically through the building between two
plan points, bounded above and below by named levels. Architects rely on
these for documentation: cortes longitudinales (along the long axis) and
cortes transversales (perpendicular to that axis).

Production-grade tool (not `dev_*`). Defaults to `apply=False` so the LLM
must explicitly opt in to mutate the document — project rule #2.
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


def register_section_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Register section-view tools on the FastMCP server."""

    @mcp.tool(name="revit_create_section")
    async def create_section(
        ctx: Context,
        start_x: Annotated[
            float,
            Field(description="Section line start X in meters (plan coords)."),
        ],
        start_y: Annotated[
            float,
            Field(description="Section line start Y in meters (plan coords)."),
        ],
        end_x: Annotated[
            float,
            Field(description="Section line end X in meters (plan coords)."),
        ],
        end_y: Annotated[
            float,
            Field(description="Section line end Y in meters (plan coords)."),
        ],
        bottom_level: Annotated[
            str,
            Field(
                description=(
                    "Lower bound level name (e.g. 'Nivel 1'). Sets the section "
                    "view's Z-min. Case-insensitive."
                ),
            ),
        ],
        top_level: Annotated[
            str,
            Field(
                description=(
                    "Upper bound level name (e.g. 'Nivel 3'). Sets the visible "
                    "height of the section. Must be above bottom_level."
                ),
            ),
        ],
        name: Annotated[
            str,
            Field(
                description=(
                    "Section view name (e.g. 'Corte A-A'). Revit may append "
                    "a suffix on collision."
                ),
            ),
        ],
        view_family_type_name: Annotated[
            str | None,
            Field(
                description=(
                    "ViewFamilyType of family Section. Defaults to the first "
                    "Section type found in the document."
                ),
            ),
        ] = None,
        depth_m: Annotated[
            float,
            Field(
                gt=0,
                description=(
                    "Depth of the section into the building, in meters. "
                    "Default 5.0 m — typical for residential interiors."
                ),
            ),
        ] = 5.0,
        apply: Annotated[
            bool,
            Field(
                description=(
                    "Set True to commit. Defaults to dry-run preview "
                    "(no transaction)."
                ),
            ),
        ] = False,
    ) -> dict[str, Any]:
        """Create a vertical section view between two plan points.

        The section line direction defines the local X-axis of the resulting
        view; the look-at direction is perpendicular to that line in plan.
        Vertical extents are defined by `bottom_level` and `top_level`.

        Returns a preview when `apply=False`. Real writes are wrapped in a
        Revit Transaction with rollback on exception (project rule #1).
        """
        payload: dict[str, Any] = {
            "start": {"x": start_x, "y": start_y},
            "end": {"x": end_x, "y": end_y},
            "bottom_level_name": bottom_level,
            "top_level_name": top_level,
            "name": name,
            "view_family_type_name": view_family_type_name,
            "depth_m": depth_m,
            "dry_run": not apply,
        }
        await ctx.info(
            f"revit_create_section apply={apply} name={name!r} "
            f"start=({start_x},{start_y}) end=({end_x},{end_y}) "
            f"bottom={bottom_level!r} top={top_level!r} depth={depth_m}m"
        )
        try:
            result = await revit.call("View.CreateSection", payload)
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
