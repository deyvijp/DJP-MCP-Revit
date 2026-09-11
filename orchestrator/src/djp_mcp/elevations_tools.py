"""Elevation views — auto-create the four cardinal facade elevations.

RD residential workflow rule: every project ships the four "fachadas"
(norte/sur/este/oeste) in addition to plans. Wraps the plugin's
``View.CreateElevation`` command so the architect issues a single tool call
with the building bbox and gets four named elevation views with crop regions
already sized to encompass the building height.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.revit_client import RevitClient

_VALID_DIRECTIONS: tuple[str, ...] = ("north", "south", "east", "west")


def _error_dict(exc: Exception) -> dict[str, Any]:
    return {"ok": False, "reason": type(exc).__name__, "hint": str(exc)}


def register_elevation_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Register the elevation-view creation tool on the FastMCP server."""

    @mcp.tool(name="revit_create_elevations")
    async def create_elevations(
        ctx: Context,
        x_min: Annotated[
            float,
            Field(description="Building bbox x_min in meters (footprint west edge)."),
        ],
        y_min: Annotated[
            float,
            Field(description="Building bbox y_min in meters (footprint south edge)."),
        ],
        x_max: Annotated[
            float,
            Field(description="Building bbox x_max in meters (footprint east edge)."),
        ],
        y_max: Annotated[
            float,
            Field(description="Building bbox y_max in meters (footprint north edge)."),
        ],
        level_name: Annotated[
            str,
            Field(
                description=(
                    "Spanish-locale level name to anchor markers (eg 'Nivel 1', "
                    "'Nivel 2'). Crop region uses next-level elevation as ceiling."
                ),
            ),
        ],
        directions: Annotated[
            list[str] | None,
            Field(
                description=(
                    "Subset of ['north','south','east','west']. "
                    "None / empty = all four cardinal facades (RD residential default)."
                ),
            ),
        ] = None,
        apply: Annotated[
            bool,
            Field(
                description=(
                    "If False (default), runs as dry-run and no markers/views are "
                    "committed. Set True to actually create the elevation views."
                ),
            ),
        ] = False,
    ) -> dict[str, Any]:
        """Create cardinal facade elevation views around a building footprint.

        Drops one ``ElevationMarker`` per requested direction at 2 m offset
        outside the bbox, generates the corresponding elevation view (Revit
        index convention 0=N, 1=E, 2=S, 3=W), renames each view to its Spanish
        label ("Elevación Norte/Sur/Este/Oeste"), and resizes the crop region
        to encompass building height + 1 m headroom.

        Returns ``{ok, markers, views}`` where ``markers`` and ``views`` are
        lists of ``{id, direction}`` / ``{id, name, direction}``.
        """
        effective_dirs = (
            list(_VALID_DIRECTIONS) if not directions else list(directions)
        )

        await ctx.info(
            f"revit_create_elevations bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"level={level_name!r} dirs={effective_dirs} apply={apply}"
        )

        if x_max <= x_min or y_max <= y_min:
            return {
                "ok": False,
                "reason": "InvalidBbox",
                "hint": "x_max must be > x_min and y_max must be > y_min (meters).",
            }

        normalized: list[str] = []
        for d in effective_dirs:
            key = d.strip().lower()
            if key not in _VALID_DIRECTIONS:
                return {
                    "ok": False,
                    "reason": "InvalidDirection",
                    "hint": (
                        f"'{d}' is not one of {list(_VALID_DIRECTIONS)}."
                    ),
                }
            if key not in normalized:
                normalized.append(key)

        if not normalized:
            return {
                "ok": False,
                "reason": "NoDirections",
                "hint": "Provide at least one of north/south/east/west.",
            }

        payload: dict[str, Any] = {
            "bbox": {
                "x_min": x_min,
                "y_min": y_min,
                "x_max": x_max,
                "y_max": y_max,
            },
            "level_name": level_name,
            "directions": normalized,
            "dry_run": not apply,
        }

        try:
            res = await revit.call("View.CreateElevation", payload)
        except Exception as exc:
            return _error_dict(exc)

        return {
            "ok": True,
            "dry_run": res.get("dry_run", not apply),
            "level_name": res.get("level_name", level_name),
            "view_family_type": res.get("view_family_type"),
            "markers": res.get("markers", []),
            "views": res.get("views", []),
            "warnings": res.get("warnings", []),
        }
