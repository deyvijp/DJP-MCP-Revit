"""Batch tools — multiple ops in ONE Revit Transaction.

Odoo-inspired atomicity: 53 walls + 15 doors become 2 transactions instead
of 68 round-trips, warnings are aggregated and deduped per batch, and
`stop_on_error=True` makes the whole batch atomic. The C# side delegates
to the same core helpers used by the single-op path
(`CreateWallCommand.CreateWallCore`, `CreateDoorCommand.CreateDoorCore`),
so batch and line-by-line are guaranteed to behave identically.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp._envelope import safe_call
from djp_mcp.revit_client import RevitClient


def register_batch_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_batch_create_walls")
    async def batch_create_walls(
        ctx: Context,
        walls: Annotated[
            list[dict[str, Any]],
            Field(
                description=(
                    "List of wall specs. Each item: "
                    "{start: {x, y}, end: {x, y}, height_m?, level_name?, wall_type_name?}. "
                    "Coordinates in meters."
                ),
            ),
        ],
        stop_on_error: Annotated[
            bool,
            Field(
                description=(
                    "Atomicity policy on per-wall failure. "
                    "True = the whole batch rolls back atomically: if ANY "
                    "single wall fails, the Revit Transaction is rolled back "
                    "and zero walls are committed (results report the offending "
                    "spec + reason). "
                    "False = best-effort: failed walls are skipped (logged in "
                    "results with ok=false) and the remaining successful walls "
                    "are committed in the same transaction."
                ),
            ),
        ] = False,
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run preview."),
        ] = False,
    ) -> dict[str, Any]:
        """Create N walls in ONE Revit Transaction (atomic).

        Use this when you need to place many walls at once (e.g. replicating
        a model, stamping a variant, building a layout). The whole batch is
        wrapped in a single Revit Transaction: warnings captured once,
        one undo step, hundreds of WebSocket round-trips collapsed into one.

        Atomicity (see `stop_on_error`):
        - `stop_on_error=True`  → all-or-nothing: a single failure rolls back
          the entire batch.
        - `stop_on_error=False` → skip failed walls, commit the rest.
        """
        payload = {
            "walls": walls,
            "stop_on_error": stop_on_error,
            "dry_run": not apply,
        }
        await ctx.info(f"revit_batch_create_walls apply={apply} count={len(walls)}")
        return await safe_call(revit, "Batch.CreateWalls", payload)

    @mcp.tool(name="revit_batch_create_doors")
    async def batch_create_doors(
        ctx: Context,
        doors: Annotated[
            list[dict[str, Any]],
            Field(
                description=(
                    "List of door specs. Each item: "
                    "{wall_id, offset_m, type_name?, flip_facing?, flip_hand?}. "
                    "flip_facing/flip_hand applied in the same batch — useful "
                    "when the source door had its own orientation."
                ),
            ),
        ],
        stop_on_error: Annotated[
            bool,
            Field(description="If True, any failure rolls back the whole batch."),
        ] = False,
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run preview."),
        ] = False,
    ) -> dict[str, Any]:
        """Place N doors in ONE Revit Transaction. Supports per-door flip flags.

        Each spec may include `flip_facing=true` / `flip_hand=true` so the
        door is oriented correctly inside the same transaction that creates
        it — avoids a second Modify.FlipElement call per door.
        """
        payload = {
            "doors": doors,
            "stop_on_error": stop_on_error,
            "dry_run": not apply,
        }
        await ctx.info(f"revit_batch_create_doors apply={apply} count={len(doors)}")
        return await safe_call(revit, "Batch.CreateDoors", payload)
