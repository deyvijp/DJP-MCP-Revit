"""FastMCP tools for stair (escalera) creation in Revit.

Wraps the C# `Architecture.CreateStair` command and re-validates Reglamento
R-001 RD residential limits before forwarding the request:

- tread_depth_m  >= 0.28  (huella minima)
- riser_height_m <= 0.18  (contrahuella maxima)
- width_m        >= 0.90  (ancho minimo de escalera residencial)

Project rule #2: writes default to dry-run; the LLM must pass `apply=True`
to commit. Project rule #1 lives on the C# side (StairsEditScope owns its
own commit; railing creation is wrapped in a separate Transaction).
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

# Reglamento R-001 (Republica Dominicana) - residential stair limits.
RD_R001_MIN_TREAD_M = 0.28
RD_R001_MAX_RISER_M = 0.18
RD_R001_MIN_WIDTH_M = 0.90


def _validate_rd_r001(
    width_m: float, tread_depth_m: float, riser_height_m: float
) -> dict[str, Any] | None:
    """Return an error dict if the geometry violates R-001, else None."""
    violations: list[str] = []
    if tread_depth_m < RD_R001_MIN_TREAD_M:
        violations.append(
            f"tread_depth_m={tread_depth_m:.3f} < R-001 min {RD_R001_MIN_TREAD_M:.2f} m"
        )
    if riser_height_m > RD_R001_MAX_RISER_M:
        violations.append(
            f"riser_height_m={riser_height_m:.3f} > R-001 max {RD_R001_MAX_RISER_M:.2f} m"
        )
    if width_m < RD_R001_MIN_WIDTH_M:
        violations.append(
            f"width_m={width_m:.3f} < R-001 min {RD_R001_MIN_WIDTH_M:.2f} m"
        )
    if violations:
        return {
            "ok": False,
            "reason": "RD R-001 violation",
            "violations": violations,
            "hint": (
                "Adjust width_m / tread_depth_m / riser_height_m to comply with "
                "Reglamento R-001 (RD) before re-running."
            ),
        }
    return None


def register_stairs_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Register `revit_create_stair` on the FastMCP instance."""

    @mcp.tool(name="revit_create_stair")
    async def create_stair(
        ctx: Context,
        start_x: Annotated[
            float, Field(description="Bottom-of-run X coordinate (meters).")
        ],
        start_y: Annotated[
            float, Field(description="Bottom-of-run Y coordinate (meters).")
        ],
        end_x: Annotated[
            float, Field(description="Top-of-run X coordinate (meters).")
        ],
        end_y: Annotated[
            float, Field(description="Top-of-run Y coordinate (meters).")
        ],
        bottom_level: Annotated[
            str, Field(description="Bottom Level name, e.g. 'Nivel 1'.")
        ],
        top_level: Annotated[
            str, Field(description="Top Level name, e.g. 'Nivel 2'.")
        ],
        width_m: Annotated[
            float,
            Field(
                gt=0,
                description=(
                    "Run width (meters). RD R-001 minimum is 0.90 m for residential."
                ),
            ),
        ] = 0.9,
        tread_depth_m: Annotated[
            float,
            Field(
                gt=0,
                description="Tread depth (huella, meters). RD R-001 minimum 0.28 m.",
            ),
        ] = 0.28,
        riser_height_m: Annotated[
            float,
            Field(
                gt=0,
                description="Riser height (contrahuella, meters). RD R-001 maximum 0.18 m.",
            ),
        ] = 0.18,
        add_railing: Annotated[
            bool,
            Field(
                description="Add a standard Railing on both sides of the run."
            ),
        ] = True,
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run preview."),
        ] = False,
    ) -> dict[str, Any]:
        """Create a single straight-run stair between two levels.

        Validates Reglamento R-001 (RD) residential limits BEFORE calling Revit:
        tread >= 0.28 m, riser <= 0.18 m, width >= 0.90 m. Returns an error
        without contacting Revit if any limit is violated.

        On success returns:
            {ok, stairs_id, run_id, railing_ids, num_steps,
             total_run_length_m, total_rise_m, ...}

        Defaults to dry-run; pass `apply=True` to commit. The C# side wraps the
        Stairs creation in `StairsEditScope` (which owns its own commit) and
        any railing writes in a separate Transaction with rollback on error.
        """
        await ctx.info(
            f"revit_create_stair apply={apply} "
            f"start=({start_x},{start_y}) end=({end_x},{end_y}) "
            f"bottom='{bottom_level}' top='{top_level}' "
            f"w={width_m}m tread={tread_depth_m}m riser={riser_height_m}m "
            f"railing={add_railing}"
        )

        rd_error = _validate_rd_r001(width_m, tread_depth_m, riser_height_m)
        if rd_error is not None:
            return rd_error

        payload = {
            "start": {"x": start_x, "y": start_y},
            "end": {"x": end_x, "y": end_y},
            "bottom_level_name": bottom_level,
            "top_level_name": top_level,
            "width_m": width_m,
            "tread_depth_m": tread_depth_m,
            "riser_height_m": riser_height_m,
            "add_railing": add_railing,
            "dry_run": not apply,
        }

        connect_hint = (
            "Ensure Revit is open with the DJP plugin loaded and a document active."
        )
        try:
            result = await revit.call("Architecture.CreateStair", payload)
        except RevitAuthError as exc:
            return {"ok": False, "reason": "auth failed", "hint": f"{exc}. {connect_hint}"}
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc), "hint": connect_hint}
        except RevitCommandError as exc:
            return {
                "ok": False,
                "reason": exc.code,
                "hint": f"{exc.message}. {connect_hint}",
            }
        return {"ok": True, **result}
