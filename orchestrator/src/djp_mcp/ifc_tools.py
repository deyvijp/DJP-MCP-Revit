"""IFC-based BOQ extraction — Linux-native path that does NOT require Revit.

Why this exists: Revit runs only on Windows, but IFC (exported from Revit once)
can be processed anywhere. Every tool here mirrors the data contract the C#
plugin will eventually return, so downstream code (QA validator, Odoo sync)
can't tell the difference between "read via IFC on Linux" and "read via Revit
plugin on Windows".

Data contract for a BOQ line:
    {
        "uid": str,           # IFC GlobalId (stable) — stand-in for Revit UniqueId
        "category": str,      # IfcWall / IfcSlab / IfcDoor / IfcWindow / ...
        "name": str,
        "level": str | None,  # BuildingStorey name (Revit Level equivalent)
        "quantity": float,
        "unit": str,          # "m2" | "m3" | "units" | "m"
    }
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import ifcopenshell
import ifcopenshell.util.element
from fastmcp import Context, FastMCP

from djp_mcp.ifc_builder import PlanSpec, build_plan
from djp_mcp.ifc_renderer import render_plan_png

# Mirrors the revit_odoo_map.yaml categories mapping — kept here so a Fase 1
# reviewer can see the full IFC → budget contract in one file. When the YAML
# loader lands it will replace this dict.
_QUANTITY_SOURCE: dict[str, tuple[str, str]] = {
    "IfcWall":        ("NetSideArea",    "m2"),
    "IfcWallStandardCase": ("NetSideArea", "m2"),
    "IfcSlab":        ("NetArea",        "m2"),
    "IfcDoor":        ("COUNT",          "units"),
    "IfcWindow":      ("COUNT",          "units"),
    "IfcColumn":      ("Length",         "m"),
    "IfcBeam":        ("Length",         "m"),
}


def _storey_of(element: Any) -> str | None:
    """Return the BuildingStorey name containing `element`, or None."""
    container = ifcopenshell.util.element.get_container(element)
    if container is None:
        return None
    if container.is_a("IfcBuildingStorey"):
        return container.Name
    # Element sits in a Space/Building — walk up.
    parent = ifcopenshell.util.element.get_container(container)
    if parent is not None and parent.is_a("IfcBuildingStorey"):
        return parent.Name
    return None


def _quantity_for(element: Any, quantity_name: str) -> float | None:
    """Look up a BaseQuantity on the element via its Qto_* property set."""
    psets = ifcopenshell.util.element.get_psets(element, qtos_only=True)
    for qto in psets.values():
        if quantity_name in qto:
            value = qto[quantity_name]
            if isinstance(value, (int, float)):
                return float(value)
    return None


def extract_boq(ifc_path: str | Path, level: str | None = None) -> dict[str, Any]:
    """Read an IFC file and return BOQ lines + a per-category summary.

    Args:
        ifc_path: Path to the .ifc file.
        level: If provided, only elements on this BuildingStorey are returned.
    """
    path = Path(ifc_path)
    if not path.is_file():
        raise FileNotFoundError(f"IFC not found: {path}")

    model = ifcopenshell.open(str(path))

    lines: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    for ifc_class, (quantity_name, unit) in _QUANTITY_SOURCE.items():
        for element in model.by_type(ifc_class):
            storey = _storey_of(element)
            if level is not None and storey != level:
                continue

            if quantity_name == "COUNT":
                qty: float = 1.0
            else:
                found = _quantity_for(element, quantity_name)
                qty = found if found is not None else 0.0

            lines.append(
                {
                    "uid": element.GlobalId,
                    "category": ifc_class,
                    "name": element.Name or "",
                    "level": storey,
                    "quantity": round(qty, 4),
                    "unit": unit,
                }
            )
            counts[ifc_class] = counts.get(ifc_class, 0) + 1

    return {
        "source": "ifc",
        "ifc_schema": model.schema,
        "file": str(path),
        "level_filter": level,
        "summary": counts,
        "lines": lines,
    }


def register_ifc_tools(mcp: FastMCP) -> None:
    """Register the revit_* IFC-backed tools on `mcp`.

    Registered unconditionally (not dev-only) because IFC reads are safe:
    no writes to Revit, no writes to Odoo, no external side effects.
    """

    @mcp.tool(name="revit_extract_ifc_boq")
    async def revit_extract_ifc_boq(
        ifc_path: str,
        level: str | None = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Extract a bill-of-quantities (BOQ) from an IFC file exported from Revit.

        Use this when Revit is not reachable (Linux dev) or when you want a
        deterministic baseline against a frozen IFC export. The output matches
        the contract that `revit_extract_boq` (plugin-backed) will return.
        """
        if ctx is not None:
            await ctx.info(f"extract_ifc_boq: {ifc_path} level={level}")
        return extract_boq(ifc_path, level=level)

    @mcp.tool(name="revit_extract_ifc_boq_sample")
    async def revit_extract_ifc_boq_sample(
        level: str | None = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Run BOQ extraction against the bundled fixture `sample_house.ifc`.

        Zero-config smoke test: proves the BOQ pipeline end-to-end without the
        caller needing their own IFC file. Useful from Claude Code when
        validating that the orchestrator loaded correctly.
        """
        fixture = (
            Path(__file__).resolve().parents[2]
            / "tests"
            / "fixtures"
            / "sample_house.ifc"
        )
        if ctx is not None:
            await ctx.info(f"extract_ifc_boq_sample fixture={fixture}")
        return extract_boq(fixture, level=level)

    @mcp.tool(name="revit_create_plan_rectangle")
    async def revit_create_plan_rectangle(
        length_m: float,
        width_m: float,
        height_m: float = 3.0,
        thickness_m: float = 0.20,
        level_name: str = "Planta Baja",
        door_count: int = 1,
        window_count: int = 2,
        output_filename: str | None = None,
        backend: str = "ifc",
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Create a rectangular floor-plan layout (walls + slab + openings).

        backend="ifc" (default, Linux-safe): generates an IFC4 file that Revit
        can import as a linked IFC. backend="revit": routes to the C# plugin
        over WebSocket (not implemented until Fase 1 plugin lands; returns
        {ok: False, reason: ...} cleanly if chosen today).

        The same parameters work against both backends — the LLM does not need
        to know which one executes. Returns the output file path, the element
        UIDs created, and a summary count by category.
        """
        if backend not in {"ifc", "revit"}:
            raise ValueError(f"backend must be 'ifc' or 'revit', got {backend!r}")

        spec = PlanSpec(
            length_m=length_m,
            width_m=width_m,
            height_m=height_m,
            thickness_m=thickness_m,
            level_name=level_name,
            door_count=door_count,
            window_count=window_count,
        )

        if backend == "revit":
            return {
                "ok": False,
                "backend": "revit",
                "reason": (
                    "revit backend requires the C# plugin (Fase 1); "
                    "use backend='ifc' for now."
                ),
            }

        if output_filename is None:
            output_filename = (
                f"plan_{int(length_m)}x{int(width_m)}_{level_name.replace(' ', '_')}.ifc"
            )
        output_path = Path(tempfile.gettempdir()) / "djp-mcp-plans" / output_filename

        if ctx is not None:
            await ctx.info(
                f"create_plan_rectangle {length_m}x{width_m}m → {output_path}"
            )

        result = build_plan(spec, output_path)
        return result.to_dict()

    @mcp.tool(name="revit_render_plan_png")
    async def revit_render_plan_png_tool(
        ifc_path: str,
        output_png_path: str | None = None,
        title: str | None = None,
        show_labels: bool = True,
        show_dimensions: bool = True,
        dpi: int = 120,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Render a top-down floor-plan PNG from an IFC file.

        Use when no BIM viewer is installed: the caller gets back a PNG path
        showing slab outline, wall footprints, labels, and bounding
        dimensions. Pairs with `revit_create_plan_rectangle` — generate a
        plan, then render it to eyeball the result.
        """
        if output_png_path is None:
            stem = Path(ifc_path).stem
            output_png_path = str(
                Path(tempfile.gettempdir()) / "djp-mcp-plans" / f"{stem}.png"
            )
        if ctx is not None:
            await ctx.info(f"render_plan_png {ifc_path} → {output_png_path}")
        result = render_plan_png(
            ifc_path,
            output_png_path,
            title=title,
            show_labels=show_labels,
            show_dimensions=show_dimensions,
            dpi=dpi,
        )
        return result.to_dict()
