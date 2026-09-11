"""FastMCP tools para cómputo de materiales (material takeoff).

Genera la cuantificación que alimenta el pipeline de presupuesto Odoo:
concreto (m³), bloques (unidades), pintura/repello (m²), tiles (m²),
acero (kg) y conteos por tipo (puertas, ventanas).

Dos rutas de ingestión, una sola lógica de agregación:

1. ``revit_compute_material_takeoff`` — pide ``Query.ExtractPlan`` al plugin
   Revit (via WebSocket) y mapea muros/losas/aberturas a materiales.

2. ``revit_compute_material_takeoff_from_ifc`` — lee un IFC en Linux con
   ``ifc_tools.extract_boq`` y enriquece esas líneas con material por
   gremio (mampostería/terminaciones/etc).

Las dos retornan el mismo contrato ``{ok, summary, line_items}`` para que el
agente de presupuesto consuma sin saber el origen.

Asunciones (residencial RD baseline):
- Bloque 6": 0.40 x 0.20 m de cara (1 bloque por 0.08 m2 de muro).
- Repello: 25 mm a ambas caras (factor 2x area).
- Pintura: 1 galon rinde 30 m2 aplicado a 2 manos (m2 ya x 2 caras).
- Losa tipica: 0.12 m de espesor.
- Concreto en muro: solo si ``structural_hint`` (espesor >= 14 cm en plugin).
- Acero (cuantia aproximada): 80 kg/m3 de concreto.
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.ifc_tools import extract_boq
from djp_mcp.revit_client import (
    RevitAuthError,
    RevitClient,
    RevitCommandError,
    RevitNotConnectedError,
)

log = logging.getLogger(__name__)

# ── Constantes de cómputo ────────────────────────────────────────────────

# Bloque 6" - area de cara expuesta del bloque colocado.
_BLOCK_FACE_AREA_M2 = 0.40 * 0.20  # 0.08 m2 por bloque
# Repello (mortero) en ambas caras del muro.
_REPELLO_SIDES = 2
# Pintura: m2 x 2 caras x 2 manos ya implicito (rendimiento practico 30 m2/gal).
_PAINT_SIDES = 2
_PAINT_M2_PER_GALLON = 30.0
# Losa típica si no la trae el dato (fallback).
_DEFAULT_SLAB_THICKNESS_M = 0.12
# Cuantía de acero por m³ de concreto (kg/m³) — mampostería confinada residencial.
_STEEL_KG_PER_M3_CONCRETE = 80.0
# Wall height fallback si la query no lo entrega.
_DEFAULT_WALL_HEIGHT_M = 2.70

# ── Mapeo de gremios ─────────────────────────────────────────────────────

_TRADE_BY_MATERIAL: dict[str, str] = {
    "concreto_muro_m3": "estructura",
    "concreto_losa_m3": "estructura",
    "acero_refuerzo_kg": "estructura",
    "bloque_6in_und": "mampostería",
    "repello_m2": "terminaciones",
    "pintura_m2": "terminaciones",
    "pintura_galones": "terminaciones",
    "tiles_m2": "terminaciones",
    "puertas_und": "carpintería",
    "ventanas_und": "carpintería",
}

# Mapping IFC → bucket de material para la ruta IFC.
_IFC_CATEGORY_TO_MATERIAL: dict[str, list[tuple[str, str, float]]] = {
    # category → [(material_key, unit, multiplier_over_quantity)]
    "IfcWall": [
        ("repello_m2", "m2", float(_REPELLO_SIDES)),
        ("pintura_m2", "m2", float(_PAINT_SIDES)),
        ("bloque_6in_und", "und", 1.0 / _BLOCK_FACE_AREA_M2),
    ],
    "IfcWallStandardCase": [
        ("repello_m2", "m2", float(_REPELLO_SIDES)),
        ("pintura_m2", "m2", float(_PAINT_SIDES)),
        ("bloque_6in_und", "und", 1.0 / _BLOCK_FACE_AREA_M2),
    ],
    "IfcSlab": [
        ("concreto_losa_m3", "m3", _DEFAULT_SLAB_THICKNESS_M),
        ("tiles_m2", "m2", 1.0),
    ],
    "IfcDoor": [("puertas_und", "und", 1.0)],
    "IfcWindow": [("ventanas_und", "und", 1.0)],
}


# ── Helpers ──────────────────────────────────────────────────────────────


def _error_dict(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, RevitAuthError):
        return {"ok": False, "reason": "auth failed", "hint": str(exc)}
    if isinstance(exc, RevitNotConnectedError):
        return {"ok": False, "reason": str(exc)}
    if isinstance(exc, RevitCommandError):
        return {"ok": False, "reason": exc.code, "hint": exc.message}
    return {"ok": False, "reason": type(exc).__name__, "hint": str(exc)}


def _load_cost_catalog(country: str) -> dict[str, Any] | None:
    """Carga el catálogo de costos por país; None si el archivo no existe.

    Estructura esperada (cuando exista el archivo):
        {"currency": "DOP", "items": {"concreto_muro_m3": {"unit_cost": 7500}, ...}}
    """
    catalog_path = (
        Path(__file__).parent
        / "normativas"
        / "data"
        / country.upper()
        / "costs.json"
    )
    if not catalog_path.is_file():
        return None
    try:
        with catalog_path.open(encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        log.warning("costs.json para %s ilegible: %s", country, exc)
        return None


def _aggregate(
    line_items: list[dict[str, Any]],
    cost_catalog: dict[str, Any] | None,
) -> dict[str, Any]:
    """Colapsa line_items a totales por material y por gremio."""
    totals: dict[str, dict[str, Any]] = {}
    for item in line_items:
        key = item["type"]
        bucket = totals.setdefault(
            key,
            {
                "type": key,
                "unit": item["unit"],
                "quantity": 0.0,
                "trade": _TRADE_BY_MATERIAL.get(key, "otros"),
                "source_elements": [],
            },
        )
        bucket["quantity"] += float(item.get("quantity", 0.0))
        src = item.get("source_element")
        if src is not None:
            bucket["source_elements"].append(src)

    materiales: list[dict[str, Any]] = []
    total_by_trade: dict[str, float] = {}
    total_cost: float = 0.0
    currency: str | None = None
    items_catalog: dict[str, Any] = {}
    if cost_catalog is not None:
        currency = cost_catalog.get("currency")
        items_catalog = cost_catalog.get("items", {}) or {}

    for key, bucket in totals.items():
        bucket["quantity"] = round(bucket["quantity"], 4)
        cost_entry = items_catalog.get(key) if items_catalog else None
        if cost_entry is not None:
            unit_cost = float(cost_entry.get("unit_cost", 0.0))
            line_cost = round(bucket["quantity"] * unit_cost, 2)
            bucket["unit_cost"] = unit_cost
            bucket["line_cost"] = line_cost
            total_cost += line_cost
        materiales.append(bucket)
        total_by_trade[bucket["trade"]] = round(
            total_by_trade.get(bucket["trade"], 0.0) + bucket["quantity"], 4
        )

    # Derivada: galones de pintura desde m² de pintura.
    paint_m2 = next(
        (m["quantity"] for m in materiales if m["type"] == "pintura_m2"),
        None,
    )
    if paint_m2 is not None and paint_m2 > 0:
        gallons = math.ceil(paint_m2 / _PAINT_M2_PER_GALLON)
        materiales.append(
            {
                "type": "pintura_galones",
                "unit": "gal",
                "quantity": float(gallons),
                "trade": _TRADE_BY_MATERIAL["pintura_galones"],
                "source_elements": [],
            }
        )

    summary: dict[str, Any] = {
        "by_trade": total_by_trade,
        "total_quantity": round(sum(total_by_trade.values()), 4),
        "materials_count": len(materiales),
    }
    if cost_catalog is not None:
        summary["total_cost"] = round(total_cost, 2)
        summary["currency"] = currency
    return {"summary": summary, "materiales": materiales}


def _takeoff_from_plan(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """Convierte el payload de Query.ExtractPlan en line_items de materiales.

    Reglas:
    - Muro: longitud * espesor * altura -> concreto_muro_m3 (solo si structural_hint).
            longitud * altura * 2 caras -> repello_m2 + pintura_m2.
            (longitud * altura) / 0.08 m2 -> bloque_6in_und.
    - Losa: aproximada por bbox de cuartos (area), con espesor por defecto.
    - Puertas/ventanas: conteo por tipo.
    """
    line_items: list[dict[str, Any]] = []

    walls = plan.get("walls") or []
    for w in walls:
        wall_id = w.get("id")
        length_m = float(w.get("length_m") or 0.0)
        height_m = float(w.get("height_m") or 0.0) or _DEFAULT_WALL_HEIGHT_M
        thickness_cm = float(w.get("thickness_cm") or 0.0)
        thickness_m = thickness_cm / 100.0
        structural = bool(w.get("structural_hint", False))

        face_area = length_m * height_m
        if face_area <= 0:
            continue

        # Concreto en muro estructural.
        if structural and thickness_m > 0:
            concrete_volume = length_m * thickness_m * height_m
            line_items.append(
                {
                    "type": "concreto_muro_m3",
                    "quantity": round(concrete_volume, 4),
                    "unit": "m3",
                    "source_element": wall_id,
                }
            )
            line_items.append(
                {
                    "type": "acero_refuerzo_kg",
                    "quantity": round(
                        concrete_volume * _STEEL_KG_PER_M3_CONCRETE, 2
                    ),
                    "unit": "kg",
                    "source_element": wall_id,
                }
            )

        # Bloques (1 por 0.08 m² de cara).
        line_items.append(
            {
                "type": "bloque_6in_und",
                "quantity": round(face_area / _BLOCK_FACE_AREA_M2, 2),
                "unit": "und",
                "source_element": wall_id,
            }
        )
        # Repello + pintura: dos caras.
        line_items.append(
            {
                "type": "repello_m2",
                "quantity": round(face_area * _REPELLO_SIDES, 4),
                "unit": "m2",
                "source_element": wall_id,
            }
        )
        line_items.append(
            {
                "type": "pintura_m2",
                "quantity": round(face_area * _PAINT_SIDES, 4),
                "unit": "m2",
                "source_element": wall_id,
            }
        )

    # Losas: ExtractPlan no devuelve floors directamente; aproximamos por
    # área de rooms (es el indicador de área pisable en planta).
    rooms = plan.get("rooms") or []
    for r in rooms:
        room_id = r.get("id")
        area_m2 = float(r.get("area_m2") or 0.0)
        if area_m2 <= 0:
            continue
        slab_volume = area_m2 * _DEFAULT_SLAB_THICKNESS_M
        line_items.append(
            {
                "type": "concreto_losa_m3",
                "quantity": round(slab_volume, 4),
                "unit": "m3",
                "source_element": room_id,
            }
        )
        line_items.append(
            {
                "type": "acero_refuerzo_kg",
                "quantity": round(slab_volume * _STEEL_KG_PER_M3_CONCRETE, 2),
                "unit": "kg",
                "source_element": room_id,
            }
        )
        line_items.append(
            {
                "type": "tiles_m2",
                "quantity": round(area_m2, 4),
                "unit": "m2",
                "source_element": room_id,
            }
        )

    # Aberturas — conteo por tipo (puerta/ventana).
    for opening in plan.get("openings") or []:
        kind = opening.get("kind")
        if kind == "door":
            mat = "puertas_und"
        elif kind == "window":
            mat = "ventanas_und"
        else:
            continue
        line_items.append(
            {
                "type": mat,
                "quantity": 1.0,
                "unit": "und",
                "source_element": opening.get("id"),
            }
        )

    return line_items


def _takeoff_from_ifc_lines(ifc_lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mapea las líneas BOQ de IFC a line_items de materiales por gremio."""
    line_items: list[dict[str, Any]] = []
    for line in ifc_lines:
        category = line.get("category")
        qty = float(line.get("quantity") or 0.0)
        if category not in _IFC_CATEGORY_TO_MATERIAL or qty <= 0:
            continue
        for material_key, unit, multiplier in _IFC_CATEGORY_TO_MATERIAL[category]:
            line_items.append(
                {
                    "type": material_key,
                    "quantity": round(qty * multiplier, 4),
                    "unit": unit,
                    "source_element": line.get("uid"),
                }
            )
    return line_items


# ── Registration ─────────────────────────────────────────────────────────


def register_materials_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Registra revit_compute_material_takeoff* en el FastMCP server."""

    @mcp.tool(name="revit_compute_material_takeoff")
    async def compute_material_takeoff(
        ctx: Context,
        level_name: Annotated[
            str | None,
            Field(description="Nivel a computar. None = nivel activo del documento."),
        ] = None,
        x_min: Annotated[
            float | None,
            Field(description="Filtro 2D bbox (m). Pasar los 4 o ninguno."),
        ] = None,
        y_min: Annotated[float | None, Field(description="Ver x_min.")] = None,
        x_max: Annotated[float | None, Field(description="Ver x_min.")] = None,
        y_max: Annotated[float | None, Field(description="Ver x_min.")] = None,
        country: Annotated[
            str,
            Field(description="ISO país para catálogo de costos (RD/MX/PA)."),
        ] = "RD",
    ) -> dict[str, Any]:
        """Cómputo de materiales del modelo Revit activo.

        Pide ``Query.ExtractPlan`` al plugin, deriva cantidades por elemento
        (muros → bloques+repello+pintura+concreto, losas → concreto+tiles,
        aberturas → conteo) y agrega por gremio.

        Si existe ``normativas/data/{country}/costs.json`` añade costos
        unitarios y total; si no, devuelve sólo cantidades.

        Returns ``{ok, summary{by_trade,total_quantity,...}, line_items[...]}``.
        """
        bbox = None
        if any(v is not None for v in (x_min, y_min, x_max, y_max)):
            if None in (x_min, y_min, x_max, y_max):
                return {
                    "ok": False,
                    "reason": "bbox requires all 4 bounds or none",
                    "hint": "Pasá x_min/y_min/x_max/y_max juntos o todos None.",
                }
            bbox = {"x_min": x_min, "y_min": y_min, "x_max": x_max, "y_max": y_max}

        payload: dict[str, Any] = {"include_furniture": False}
        if level_name:
            payload["level_name"] = level_name
        if bbox:
            payload["bbox"] = bbox

        await ctx.info(
            f"revit_compute_material_takeoff level={level_name} "
            f"bbox={bbox} country={country}"
        )
        try:
            plan = await revit.call("Query.ExtractPlan", payload)
        except Exception as exc:
            return _error_dict(exc)

        line_items = _takeoff_from_plan(plan)
        if not line_items:
            return {
                "ok": True,
                "summary": {"by_trade": {}, "total_quantity": 0.0, "materials_count": 0},
                "line_items": [],
                "source": "revit",
                "level_filter": level_name,
                "bbox_filter": bbox,
                "hint": "Plan vacío o sin elementos cuantificables.",
            }

        cost_catalog = _load_cost_catalog(country)
        agg = _aggregate(line_items, cost_catalog)
        return {
            "ok": True,
            "source": "revit",
            "country": country.upper(),
            "level_filter": level_name,
            "bbox_filter": bbox,
            "cost_catalog_used": cost_catalog is not None,
            "summary": agg["summary"],
            "line_items": agg["materiales"],
        }

    @mcp.tool(name="revit_compute_material_takeoff_from_ifc")
    async def compute_material_takeoff_from_ifc(
        ctx: Context,
        ifc_path: Annotated[
            str,
            Field(description="Ruta absoluta al .ifc exportado desde Revit."),
        ],
        level: Annotated[
            str | None,
            Field(description="Nombre de BuildingStorey a filtrar (opcional)."),
        ] = None,
        country: Annotated[
            str,
            Field(description="ISO país para catálogo de costos (RD/MX/PA)."),
        ] = "RD",
    ) -> dict[str, Any]:
        """Cómputo de materiales desde un IFC (ruta Linux-safe sin Revit).

        Reusa ``ifc_tools.extract_boq`` (ya devuelve quantities por
        IFC class) y enriquece cada línea con el material del gremio:
        muros → bloques+repello+pintura, losas → concreto+tiles,
        puertas/ventanas → conteo.

        Returns el mismo contrato que la ruta Revit.
        """
        await ctx.info(
            f"revit_compute_material_takeoff_from_ifc ifc={ifc_path} "
            f"level={level} country={country}"
        )
        try:
            boq = extract_boq(ifc_path, level=level)
        except FileNotFoundError as exc:
            return {"ok": False, "reason": "ifc_not_found", "hint": str(exc)}
        except Exception as exc:
            return _error_dict(exc)

        line_items = _takeoff_from_ifc_lines(boq.get("lines", []))
        if not line_items:
            return {
                "ok": True,
                "summary": {"by_trade": {}, "total_quantity": 0.0, "materials_count": 0},
                "line_items": [],
                "source": "ifc",
                "ifc_file": boq.get("file"),
                "level_filter": level,
                "hint": "IFC sin categorías cuantificables.",
            }

        cost_catalog = _load_cost_catalog(country)
        agg = _aggregate(line_items, cost_catalog)
        return {
            "ok": True,
            "source": "ifc",
            "ifc_file": boq.get("file"),
            "ifc_schema": boq.get("ifc_schema"),
            "country": country.upper(),
            "level_filter": level,
            "cost_catalog_used": cost_catalog is not None,
            "summary": agg["summary"],
            "line_items": agg["materiales"],
        }
