"""FastMCP tools para SHEETS (planos): creación de ViewSheet,
colocación de vistas sobre planos y listado.

Wraps three plugin commands:
  * ``Annotation.CreateSheet`` — crea un ViewSheet con TitleBlock.
  * ``Annotation.PlaceViewOnSheet`` — coloca una View existente en un sheet
    via ``Viewport.Create``.
  * ``Query.ListSheets`` — read-only.

Sigue el patrón dry-run / apply: por defecto las tools de escritura
devuelven un preview (``apply=False``), y sólo escriben en Revit cuando el
arquitecto confirma con ``apply=True``.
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


def register_sheets_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Register sheet-management tools on the FastMCP instance."""

    @mcp.tool(name="revit_create_sheet")
    async def create_sheet(
        ctx: Context,
        name: Annotated[
            str,
            Field(description="Sheet display name, eg 'Planta Baja - Arquitectura'."),
        ],
        number: Annotated[
            str,
            Field(description="Sheet number shown in the title block, eg 'A-101'."),
        ],
        title_block_type_name: Annotated[
            str | None,
            Field(
                description=(
                    "TitleBlock FamilySymbol name (or 'Family : Type'). "
                    "If None, the first TitleBlock loaded in the document is used."
                ),
            ),
        ] = None,
        apply: Annotated[
            bool,
            Field(
                description=(
                    "False (default) returns a dry-run preview. "
                    "True commits the transaction and creates the sheet."
                ),
            ),
        ] = False,
    ) -> dict[str, Any]:
        """Create a ViewSheet (plano) with a TitleBlock.

        Returns ``{ok, element_id, name, number, title_block_id, ...}``.
        """
        await ctx.info(f"revit_create_sheet number={number!r} name={name!r} apply={apply}")
        try:
            res = await revit.call(
                "Annotation.CreateSheet",
                {
                    "name": name,
                    "number": number,
                    "title_block_type_name": title_block_type_name,
                    "dry_run": not apply,
                },
            )
        except Exception as exc:
            return _error_dict(exc)
        return {"ok": True, **res}

    @mcp.tool(name="revit_place_view_on_sheet")
    async def place_view_on_sheet(
        ctx: Context,
        sheet_id: Annotated[
            int,
            Field(description="Element id of the target ViewSheet."),
        ],
        view_id: Annotated[
            int,
            Field(
                description=(
                    "Element id of the View to place. The view must NOT already "
                    "be placed on another sheet — Revit refuses re-placement."
                ),
            ),
        ],
        x_m: Annotated[
            float,
            Field(description="X offset from the sheet origin, in meters."),
        ],
        y_m: Annotated[
            float,
            Field(description="Y offset from the sheet origin, in meters."),
        ],
        apply: Annotated[
            bool,
            Field(
                description=(
                    "False (default) returns a dry-run preview. "
                    "True commits the transaction and creates the Viewport."
                ),
            ),
        ] = False,
    ) -> dict[str, Any]:
        """Place an existing view on a sheet via ``Viewport.Create``.

        Returns ``{ok, viewport_id, sheet_id, view_id, x, y, ...}``.
        """
        await ctx.info(
            f"revit_place_view_on_sheet sheet={sheet_id} view={view_id} "
            f"at=({x_m:.2f},{y_m:.2f})m apply={apply}"
        )
        try:
            res = await revit.call(
                "Annotation.PlaceViewOnSheet",
                {
                    "sheet_id": sheet_id,
                    "view_id": view_id,
                    "x": x_m,
                    "y": y_m,
                    "dry_run": not apply,
                },
            )
        except Exception as exc:
            return _error_dict(exc)
        return {"ok": True, **res}

    @mcp.tool(name="revit_list_sheets")
    async def list_sheets(ctx: Context) -> dict[str, Any]:
        """List every ViewSheet in the document with id, number, name and
        the count of viewports already placed on it. Read-only."""
        await ctx.info("revit_list_sheets")
        try:
            return {"ok": True, **await revit.call("Query.ListSheets")}
        except Exception as exc:
            return _error_dict(exc)
