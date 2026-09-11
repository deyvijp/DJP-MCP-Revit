"""Roof-domain tools that wrap Revit CommandSet commands.

Wraps `Architecture.CreateRoof` (FootPrintRoof, the residential workhorse).
Every write defaults to `apply=False` (dry-run preview) so the LLM must
explicitly opt-in to commit, per project rule #2.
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


def register_roof_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_create_roof")
    async def create_roof(
        ctx: Context,
        boundary_xy_pairs: Annotated[
            list[list[float]],
            Field(
                min_length=3,
                description=(
                    "Closed polygon footprint as N pairs of [x, y] floats in meters. "
                    "Auto-closed if the first and last points differ. ≥3 vertices."
                ),
            ),
        ],
        level_name: Annotated[
            str,
            Field(description="Level name the roof is hosted on (case-insensitive)."),
        ],
        roof_type_name: Annotated[
            str | None,
            Field(description="RoofType name. Defaults to the first available."),
        ] = None,
        slope_deg: Annotated[
            float | None,
            Field(
                description=(
                    "Slope in degrees applied to every edge (hip roof). "
                    "None or flat=True ⇒ flat roof."
                ),
            ),
        ] = None,
        flat: Annotated[
            bool,
            Field(description="Force a flat roof regardless of slope_deg."),
        ] = False,
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run preview."),
        ] = False,
    ) -> dict[str, Any]:
        """Create a FootPrintRoof from a 2D polygon at the given level.

        Returns a preview when `apply=False`. Writes are wrapped in a Revit
        Transaction with rollback on exception (project rule #1).
        """
        # Validate / normalise the polygon.
        cleaned: list[dict[str, float]] = []
        for idx, pair in enumerate(boundary_xy_pairs):
            if len(pair) != 2:
                return {
                    "ok": False,
                    "reason": "invalid boundary",
                    "hint": (
                        f"Each entry of boundary_xy_pairs must be [x, y] "
                        f"(got {len(pair)} values at index {idx})."
                    ),
                }
            cleaned.append({"x": float(pair[0]), "y": float(pair[1])})

        # Auto-close: if the user passed a closed loop (first ≈ last) drop the
        # duplicate so the C# side never builds a zero-length edge.
        if len(cleaned) >= 2:
            first, last = cleaned[0], cleaned[-1]
            if (
                abs(first["x"] - last["x"]) < 1e-6
                and abs(first["y"] - last["y"]) < 1e-6
            ):
                cleaned = cleaned[:-1]

        if len(cleaned) < 3:
            return {
                "ok": False,
                "reason": "invalid boundary",
                "hint": "Roof footprint needs ≥3 distinct vertices.",
            }

        payload: dict[str, Any] = {
            "boundary": cleaned,
            "level_name": level_name,
            "roof_type_name": roof_type_name,
            "slope": slope_deg,
            "flat": flat,
            "dry_run": not apply,
        }

        await ctx.info(
            f"revit_create_roof apply={apply} vertices={len(cleaned)} "
            f"level='{level_name}' type='{roof_type_name or '<first>'}' "
            f"slope_deg={slope_deg} flat={flat}"
        )

        connect_hint = (
            "Ensure Revit is open with the DJP plugin loaded and a document active."
        )
        try:
            result = await revit.call("Architecture.CreateRoof", payload)
        except RevitAuthError as exc:
            return {
                "ok": False,
                "reason": "auth failed",
                "hint": f"{exc}. {connect_hint}",
            }
        except RevitNotConnectedError as exc:
            return {"ok": False, "reason": str(exc), "hint": connect_hint}
        except RevitCommandError as exc:
            return {
                "ok": False,
                "reason": exc.code,
                "hint": f"{exc.message}. {connect_hint}",
            }

        # Normalise key naming so callers always see `area_m2`.
        area_m2 = result.get("footprint_area_m2") or result.get("area_m2")
        return {"ok": True, "area_m2": area_m2, **result}
