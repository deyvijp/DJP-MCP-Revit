"""FastMCP tool for `Quantities.CreateSchedule` (Revit ViewSchedule).

Generates door / window / wall / room schedules — tabular, model-live
construction-document deliverables — without leaving the LLM workflow.
Mirror module of `query_tools` / `architecture_tools`.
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


def _error_dict(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, RevitAuthError):
        return {"ok": False, "reason": "auth failed", "hint": str(exc)}
    if isinstance(exc, RevitNotConnectedError):
        return {"ok": False, "reason": str(exc)}
    if isinstance(exc, RevitCommandError):
        return {"ok": False, "reason": exc.code, "hint": exc.message}
    return {"ok": False, "reason": type(exc).__name__, "hint": str(exc)}


def register_schedules_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_create_schedule")
    async def create_schedule(
        ctx: Context,
        category_builtin: Annotated[
            str,
            Field(
                description=(
                    "Revit BuiltInCategory token, e.g. 'OST_Doors', 'OST_Windows', "
                    "'OST_Walls', 'OST_Rooms'."
                )
            ),
        ],
        name: Annotated[
            str,
            Field(description="Schedule (sheet) name as it will appear in the Project Browser."),
        ],
        fields: Annotated[
            list[str],
            Field(
                description=(
                    "Parameter names to add as columns, in order. Matched against "
                    "ScheduleDefinition.GetSchedulableFields() by user-visible name "
                    "(e.g. 'Family', 'Type', 'Level', 'Width', 'Height')."
                )
            ),
        ],
        apply: Annotated[
            bool,
            Field(description="Set True to commit. Defaults to dry-run."),
        ] = False,
    ) -> dict[str, Any]:
        """Create a Revit ViewSchedule for a category and append fields by name.

        Headless equivalent of the ribbon's "View > Schedules >
        Schedule/Quantities" workflow. Use it to generate door, window,
        wall or room schedules straight from the active document — the
        result is a live ViewSchedule that updates with the model.

        Field names that don't match any schedulable field for the given
        category are returned in `unmatched_fields` so the caller can
        retry. Defaults to dry-run; pass apply=True to commit.
        """
        payload: dict[str, Any] = {
            "category_builtin": category_builtin,
            "name": name,
            "fields": fields,
            "dry_run": not apply,
        }
        await ctx.info(
            f"revit_create_schedule apply={apply} category={category_builtin} "
            f"name={name!r} fields={len(fields)}"
        )
        try:
            return {"ok": True, **await revit.call("Quantities.CreateSchedule", payload)}
        except Exception as exc:
            return _error_dict(exc)
