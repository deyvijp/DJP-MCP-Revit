"""Habitability audit tool — tests a live Revit room from MCP.

Combines ExtractPlan geometry (walls, openings, furniture) with
architectural normativa checks (RNE A.010, Neufert) to score the room
0-100 and explain WHY each check passed or failed.

Checks:
  area_minimum         — RNE A.010 per room type
  dimension_minor      — dimensión menor interior (RNE A.010)
  natural_light        — ≥ 20% vano/piso (RNE A.010 Art. 22)
  door_corner          — holgura hoja puerta vs esquina (Neufert)
  bed_lateral          — circulación lateral cama (Neufert 0.60/0.90m)
  bed_foot             — circulación pie de cama (Neufert 0.60/1.20m)
  closet               — lineal mínimo de closet (Neufert 1.80m dorm. ppal.)
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.revit_client import RevitClient

# ── Normativa constants ────────────────────────────────────────────────────

# RNE A.010 minimum area and minimum minor dimension per room type.
_ROOM_MINIMUMS: dict[str, tuple[float, float]] = {
    "dormitorio_principal": (12.0, 3.0),
    "dormitorio":           (8.0,  2.5),
    "sala":                 (14.0, 3.0),
    "comedor":              (10.0, 2.5),
    "cocina":               (5.5,  1.8),
    "bano_principal":       (4.5,  1.5),
    "bano":                 (3.5,  1.2),
    "estudio":              (6.0,  2.0),
    "generic":              (8.0,  2.5),
}

_NATURAL_LIGHT_MIN_RATIO = 0.20   # RNE A.010 Art. 22
_BED_LATERAL_MIN_M       = 0.60   # Neufert minimum
_BED_LATERAL_REC_M       = 0.90   # Neufert recommended
_BED_FOOT_MIN_M          = 0.60
_BED_FOOT_REC_M          = 1.20
_DOOR_CORNER_FAIL_M      = 0.10   # absolute minimum
_DOOR_CORNER_WARN_M      = 0.30   # practical discomfort threshold
_CLOSET_LINEAR_DORM_PPAL = 1.80   # Neufert dormitorio principal
_CLOSET_LINEAR_DORM      = 1.20

# Bed dimensions (width x length) keyed by name fragment.
_BED_DIMS: dict[str, tuple[float, float]] = {
    "king":        (1.67, 2.03),
    "queen":       (1.53, 2.03),
    "matrimonial": (1.40, 1.90),
    "double":      (1.40, 1.90),
    "full":        (1.40, 1.90),
    "individual":  (0.90, 1.90),
    "twin":        (0.90, 1.90),
    "1.5":         (1.05, 1.90),
}

CheckStatus = Literal["pass", "warn", "fail", "skip"]


# ── Data container ─────────────────────────────────────────────────────────

@dataclass
class HabitabilityCheck:
    check: str
    status: CheckStatus
    label: str
    value: str
    requirement: str
    why_matters: str
    suggestion: str = ""
    value_num: float | None = None
    required_num: float | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "check": self.check,
            "status": self.status,
            "label": self.label,
            "value": self.value,
            "requirement": self.requirement,
        }
        if self.why_matters:
            d["why_matters"] = self.why_matters
        if self.suggestion:
            d["suggestion"] = self.suggestion
        return d


# ── Room-type inference ────────────────────────────────────────────────────

def _infer_room_type(name: str) -> str:
    n = name.lower()
    is_principal = "principal" in n or "master" in n
    if ("dorm" in n or "hab" in n or "cuarto" in n or "bedroom" in n):
        return "dormitorio_principal" if is_principal else "dormitorio"
    if "sala" in n:
        return "sala"
    if "comedor" in n or "dining" in n:
        return "comedor"
    if "cocina" in n or "kitchen" in n:
        return "cocina"
    if "baño" in n or "bano" in n or "wc" in n or "bath" in n or "toilet" in n:
        return "bano_principal" if is_principal else "bano"
    if "estudio" in n or "office" in n or "oficina" in n:
        return "estudio"
    return "generic"


# ── Opening geometry helpers ───────────────────────────────────────────────

def _parse_dims_from_type(type_name: str | None) -> tuple[float, float] | None:
    """Extract (a_m, b_m) from type strings like '140 x 140 cm' or '0.9 x 2.1'."""
    if not type_name:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*[xXx]\s*(\d+(?:[.,]\d+)?)", type_name)
    if not m:
        return None
    try:
        a = float(m.group(1).replace(",", "."))
        b = float(m.group(2).replace(",", "."))
        if a >= 20:   # values look like cm
            a /= 100.0
            b /= 100.0
        return (a, b)
    except ValueError:
        return None


def _window_area_m2(opening: dict[str, Any]) -> float:
    dims = _parse_dims_from_type(opening.get("type"))
    if dims:
        return round(dims[0] * dims[1], 4)
    bb = opening.get("bbox_m") or {}
    w = abs(bb.get("x_max", 0) - bb.get("x_min", 0))
    d = abs(bb.get("y_max", 0) - bb.get("y_min", 0))
    return round(max(w, d) * min(w, d), 4) if (w or d) else 0.0


def _door_width_m(opening: dict[str, Any]) -> float:
    dims = _parse_dims_from_type(opening.get("type"))
    return dims[0] if dims else 0.90


# ── Bed detection ──────────────────────────────────────────────────────────

def _detect_bed(furniture: list[dict[str, Any]]) -> tuple[float, float] | None:
    """Return (width_m, length_m) of the largest detected bed, or None."""
    best: tuple[float, float] | None = None
    best_area = 0.0
    for item in furniture:
        label = f"{item.get('family') or ''} {item.get('type') or ''}".lower()
        for key, dims in _BED_DIMS.items():
            if key in label:
                area = dims[0] * dims[1]
                if area > best_area:
                    best_area = area
                    best = dims
                break
    return best


# ── Interior dimensions ────────────────────────────────────────────────────

def _interior_dims(
    bounds: dict[str, Any], walls: list[dict[str, Any]]
) -> tuple[float, float]:
    """(width_m, depth_m) inside the perimeter walls."""
    gross_w = bounds.get("x_max", 0) - bounds.get("x_min", 0)
    gross_d = bounds.get("y_max", 0) - bounds.get("y_min", 0)
    max_thick = max(
        ((w.get("thickness_cm") or 0) / 100.0 for w in walls),
        default=0.15,
    )
    if max_thick < 0.05:
        max_thick = 0.15
    return (
        round(max(0.0, gross_w - 2 * max_thick), 3),
        round(max(0.0, gross_d - 2 * max_thick), 3),
    )


# ── Internal-partition detection (closet walls) ───────────────────────────

def _has_inside_endpoint(
    w: dict[str, Any], bx1: float, by1: float, bx2: float, by2: float, margin: float = 0.20
) -> bool:
    for key in ("start", "end"):
        pt = w.get(key, {})
        x, y = pt.get("x", 0), pt.get("y", 0)
        if (x > bx1 + margin and x < bx2 - margin
                and y > by1 + margin and y < by2 - margin):
            return True
    return False


def _closet_linear_m(
    walls: list[dict[str, Any]], furniture: list[dict[str, Any]],
    bx1: float, by1: float, bx2: float, by2: float,
) -> tuple[float, str]:
    """Estimate closet linear width and return (meters, source_description)."""
    # Casework takes precedence over partition heuristics.
    casework = [
        f for f in furniture
        if ("casework" in (f.get("category_builtin") or "").lower()
            or any(k in (f.get("family") or "").lower()
                   for k in ("armario", "wardrobe", "closet", "ropero")))
    ]
    if casework:
        total = sum(
            max(c.get("bbox_m", {}).get("width_m", 0),
                c.get("bbox_m", {}).get("depth_m", 0))
            for c in casework
        )
        return round(total, 3), f"{len(casework)} mueble(s) de tipo casework"

    partitions = [w for w in walls if _has_inside_endpoint(w, bx1, by1, bx2, by2)]
    if not partitions:
        return 0.0, "no detectado"

    # Combined bbox of internal partition walls → larger dimension = closet linear
    all_xs = [p["start"]["x"] for p in partitions] + [p["end"]["x"] for p in partitions]
    all_ys = [p["start"]["y"] for p in partitions] + [p["end"]["y"] for p in partitions]
    h_span = max(all_xs) - min(all_xs)
    v_span = max(all_ys) - min(all_ys)
    return round(max(h_span, v_span), 3), f"{len(partitions)} partición(es) interior"


# ── Door corner clearance ─────────────────────────────────────────────────

def _door_corner_gap_m(
    door: dict[str, Any], walls: list[dict[str, Any]]
) -> float:
    loc = door.get("location", {})
    dx, dy = loc.get("x", 0), loc.get("y", 0)
    half_w = _door_width_m(door) / 2.0
    host_id = door.get("host_wall")
    wall = next((w for w in walls if w.get("id") == host_id), None)
    if wall:
        sx, sy = wall["start"]["x"], wall["start"]["y"]
        ex, ey = wall["end"]["x"],   wall["end"]["y"]
        d_to_start = math.hypot(dx - sx, dy - sy)
        d_to_end   = math.hypot(dx - ex, dy - ey)
        return round(max(0.0, min(d_to_start, d_to_end) - half_w), 3)
    return 999.0  # no host wall found → skip


# ── Individual checks ─────────────────────────────────────────────────────

def _chk_area(area_m2: float, room_type: str) -> HabitabilityCheck:
    req, _ = _ROOM_MINIMUMS.get(room_type, _ROOM_MINIMUMS["generic"])
    if area_m2 >= req * 1.10:
        status: CheckStatus = "pass"
    elif area_m2 >= req:
        status = "warn"
    else:
        status = "fail"
    return HabitabilityCheck(
        check="area_minimum",
        status=status,
        label="Área mínima",
        value=f"{area_m2:.2f} m²",
        requirement=f"≥ {req:.1f} m² (RNE A.010)",
        why_matters="Área insuficiente impide colocar el mobiliario mínimo con circulación libre.",
        suggestion=(
            f"Ampliar {req - area_m2:.2f} m² para cumplir RNE." if area_m2 < req
            else f"Cumple RNE pero por poco ({area_m2 - req:.2f} m² sobre el min.)."
            if status == "warn" else ""
        ),
        value_num=area_m2, required_num=req,
    )


def _chk_dim_minor(int_w: float, int_d: float, room_type: str) -> HabitabilityCheck:
    _, req = _ROOM_MINIMUMS.get(room_type, _ROOM_MINIMUMS["generic"])
    minor = min(int_w, int_d)
    if minor >= req * 1.05:
        status: CheckStatus = "pass"
    elif minor >= req:
        status = "warn"
    else:
        status = "fail"
    return HabitabilityCheck(
        check="dimension_minor",
        status=status,
        label="Dimensión menor interior",
        value=f"{minor:.2f} m (interior {int_w:.2f} x {int_d:.2f} m)",
        requirement=f"≥ {req:.1f} m (RNE A.010)",
        why_matters=(
            "Dimensión corta insuficiente impide colocar "
            "el mobiliario estándar con circulación."
        ),
        suggestion=f"Ampliar {req - minor:.2f} m en la dimensión corta." if minor < req else "",
        value_num=round(minor, 3), required_num=req,
    )


def _chk_natural_light(area_m2: float, openings: list[dict[str, Any]]) -> HabitabilityCheck:
    windows = [o for o in openings if o.get("kind") == "window"]
    win_area = sum(_window_area_m2(w) for w in windows)
    ratio = win_area / area_m2 if area_m2 > 0 else 0.0
    req_area = area_m2 * _NATURAL_LIGHT_MIN_RATIO
    if ratio >= _NATURAL_LIGHT_MIN_RATIO * 1.10:
        status: CheckStatus = "pass"
    elif ratio >= _NATURAL_LIGHT_MIN_RATIO:
        status = "warn"
    else:
        status = "fail"
    return HabitabilityCheck(
        check="natural_light",
        status=status,
        label="Iluminación natural",
        value=f"{win_area:.2f} m² vano ({ratio*100:.1f}% del piso) — {len(windows)} ventana(s)",
        requirement=f"≥ 20% del área = {req_area:.2f} m² (RNE A.010 Art. 22)",
        why_matters="Luz natural insuficiente genera ambientes oscuros y aumenta humedad.",
        suggestion=(
            f"Ampliar ventana {req_area - win_area:.2f} m² mas "
            "(ej: ensanchar o agregar ventana)."
            if ratio < _NATURAL_LIGHT_MIN_RATIO else ""
        ),
        value_num=round(ratio * 100, 1), required_num=20.0,
    )


def _chk_door_corner(
    openings: list[dict[str, Any]], walls: list[dict[str, Any]]
) -> HabitabilityCheck:
    doors = [o for o in openings if o.get("kind") == "door"]
    if not doors:
        return HabitabilityCheck(
            check="door_corner_clearance", status="skip",
            label="Holgura puerta-esquina", value="sin puertas detectadas",
            requirement=f"≥ {_DOOR_CORNER_WARN_M:.2f} m", why_matters="",
        )
    gaps = [_door_corner_gap_m(d, walls) for d in doors]
    min_gap = min(gaps)
    if min_gap >= _DOOR_CORNER_WARN_M:
        status: CheckStatus = "pass"
    elif min_gap >= _DOOR_CORNER_FAIL_M:
        status = "warn"
    else:
        status = "fail"
    return HabitabilityCheck(
        check="door_corner_clearance",
        status=status,
        label="Holgura puerta-esquina",
        value=f"{min_gap:.2f} m entre borde de hoja y rincón más cercano",
        requirement=f"≥ {_DOOR_CORNER_WARN_M:.2f} m (buenas prácticas Neufert)",
        why_matters=(
            "Poca holgura hace que el ingreso parezca apretado "
            "y el filo del muro golpea la hoja."
        ),
        suggestion=(
            "Mover la puerta >=30 cm del rincon, o centrarla en el muro."
            if min_gap < _DOOR_CORNER_WARN_M else ""
        ),
        value_num=round(min_gap * 100, 1), required_num=_DOOR_CORNER_WARN_M * 100,
    )


def _chk_bed_clearances(
    int_w: float, int_d: float,
    openings: list[dict[str, Any]],
    furniture: list[dict[str, Any]],
) -> list[HabitabilityCheck]:
    bed = _detect_bed(furniture)
    if not bed:
        return [HabitabilityCheck(
            check="bed_lateral_clearance", status="skip",
            label="Holgura lateral cama", value="sin cama detectada en el modelo",
            requirement=f"≥ {_BED_LATERAL_MIN_M} m/lado (Neufert)", why_matters="",
        )]
    bed_w, bed_l = bed
    minor = min(int_w, int_d)
    major = max(int_w, int_d)

    # Lateral: symmetric placement across the minor dimension
    lateral = (minor - bed_w) / 2.0
    lat_status: CheckStatus = (
        "pass" if lateral >= _BED_LATERAL_REC_M
        else "warn" if lateral >= _BED_LATERAL_MIN_M
        else "fail"
    )

    checks = [HabitabilityCheck(
        check="bed_lateral_clearance",
        status=lat_status,
        label=f"Holgura lateral cama ({bed_w*100:.0f}cm ancho)",
        value=f"{lateral:.2f} m/lado (dim.corta {minor:.2f}m - cama {bed_w}m)/2",
        requirement=(
            f">={_BED_LATERAL_MIN_M}m min · "
            f">={_BED_LATERAL_REC_M}m recomendado (Neufert)"
        ),
        why_matters=(
            "Sin espacio lateral no se puede entrar/salir de la cama "
            "desde ambos lados."
        ),
        suggestion=(
            f"Ampliar dim.corta {_BED_LATERAL_MIN_M*2+bed_w-minor:.2f}m, "
            "o usar cama doble (1.40m) en lugar de king."
            if lateral < _BED_LATERAL_MIN_M
            else
            f"Para comodidad plena ampliar "
            f"{_BED_LATERAL_REC_M*2+bed_w-minor:.2f}m."
            if lateral < _BED_LATERAL_REC_M
            else ""
        ),
        value_num=round(lateral * 100, 1), required_num=_BED_LATERAL_MIN_M * 100,
    )]

    # Foot clearance: along major dimension
    foot = major - bed_l
    foot_status: CheckStatus = (
        "pass" if foot >= _BED_FOOT_REC_M
        else "warn" if foot >= _BED_FOOT_MIN_M
        else "fail"
    )
    checks.append(HabitabilityCheck(
        check="bed_foot_clearance",
        status=foot_status,
        label=f"Circulación al pie de cama ({bed_l*100:.0f}cm largo)",
        value=f"{foot:.2f} m libre al pie (dim. larga {major:.2f}m - cama {bed_l}m)",
        requirement=(
            f">={_BED_FOOT_MIN_M}m min · "
            f">={_BED_FOOT_REC_M}m recomendado (Neufert)"
        ),
        why_matters=(
            "Circulacion insuficiente al pie impide abrir la puerta "
            "o acceder al closet sin rodear la cama."
        ),
        suggestion=(
            "Mover la cama contra la pared opuesta a la puerta."
            if foot < _BED_FOOT_MIN_M else ""
        ),
        value_num=round(foot * 100, 1), required_num=_BED_FOOT_MIN_M * 100,
    ))
    return checks


def _chk_closet(
    room_type: str, int_w: float, int_d: float,
    walls: list[dict[str, Any]], furniture: list[dict[str, Any]],
    bx1: float, by1: float, bx2: float, by2: float,
) -> HabitabilityCheck:
    if room_type not in ("dormitorio_principal", "dormitorio"):
        return HabitabilityCheck(
            check="closet", status="skip",
            label="Closet / ropero", value="N/A para este tipo de ambiente",
            requirement="", why_matters="",
        )
    req = _CLOSET_LINEAR_DORM_PPAL if room_type == "dormitorio_principal" else _CLOSET_LINEAR_DORM
    linear, source = _closet_linear_m(walls, furniture, bx1, by1, bx2, by2)

    if linear == 0.0:
        return HabitabilityCheck(
            check="closet", status="warn",
            label="Closet / ropero", value="No detectado en el modelo",
            requirement=f"≥ {req:.1f} m lineal (Neufert)",
            why_matters="Un dormitorio sin closet no es funcional para uso permanente.",
            suggestion="Agregar armario empotrado ≥ 60 cm profundidad a lo largo de un muro.",
        )
    if linear >= req:
        status: CheckStatus = "pass"
    elif linear >= req * 0.75:
        status = "warn"
    else:
        status = "fail"
    return HabitabilityCheck(
        check="closet",
        status=status,
        label="Closet / ropero",
        value=f"{linear:.2f} m lineal ({source})",
        requirement=f"≥ {req:.1f} m lineal (Neufert)",
        why_matters="Closet insuficiente fuerza roperos portátiles que obstruyen la circulación.",
        suggestion=f"Ampliar closet {req - linear:.2f} m más." if linear < req else "",
        value_num=round(linear, 3), required_num=req,
    )


# ── Score ─────────────────────────────────────────────────────────────────

def _score(checks: list[HabitabilityCheck]) -> tuple[int, str]:
    pts = 100
    for c in checks:
        if c.status == "fail":
            pts -= 20
        elif c.status == "warn":
            pts -= 8
    pts = max(0, pts)
    if pts >= 90:
        grade = "A"
    elif pts >= 80:
        grade = "B"
    elif pts >= 70:
        grade = "C"
    elif pts >= 60:
        grade = "D"
    else:
        grade = "F"
    return pts, grade


# ── Tool registration ─────────────────────────────────────────────────────

def register_habitability_tools(mcp: FastMCP, revit: RevitClient) -> None:
    @mcp.tool(name="revit_test_room_habitability")
    async def test_room_habitability(
        ctx: Context,
        room_id: Annotated[int, Field(description="Revit element ID of the room to audit.")],
        country: Annotated[
            str,
            Field(description="Normativa country code (PE = Perú RNE, RD, MX…). Default PE."),
        ] = "PE",
    ) -> dict[str, Any]:
        """Full habitability audit of a Revit room.

        Reads live geometry from Revit (walls, openings, furniture) via
        ExtractPlan and runs 7 architectural checks against RNE A.010 (Perú)
        and Neufert benchmarks.

        Returns a scored report:
          score  0-100
          grade  A (≥90) / B (≥80) / C (≥70) / D (≥60) / F (<60)
          checks [ {check, status, label, value, requirement, why_matters, suggestion} ]

        Checks: area_minimum · dimension_minor · natural_light ·
                door_corner_clearance · bed_lateral_clearance ·
                bed_foot_clearance · closet
        """
        await ctx.info(f"revit_test_room_habitability room_id={room_id} country={country}")

        # 1. Locate room
        try:
            raw = await revit.call("Query.ListRooms")
        except Exception as exc:
            return {"ok": False, "reason": str(exc)}

        target = next((r for r in raw.get("rooms", []) if r.get("id") == room_id), None)
        if target is None:
            return {"ok": False, "reason": f"Room {room_id} not found in document."}

        area_m2    = float(target.get("area_m2") or 0)
        room_name  = str(target.get("name") or "")
        room_type  = _infer_room_type(room_name)
        rx: float  = float(target.get("x") or 0)
        ry: float  = float(target.get("y") or 0)

        # 2. Extract plan geometry centred on the room (±6m covers any typical room)
        search_r = 6.0
        try:
            plan = await revit.call("Query.ExtractPlan", {
                "bbox": {
                    "x_min": rx - search_r, "y_min": ry - search_r,
                    "x_max": rx + search_r, "y_max": ry + search_r,
                },
                "include_furniture": True,
            })
        except Exception as exc:
            return {"ok": False, "reason": str(exc)}

        # Prefer bounds_m from extract (includes real Revit room bbox).
        room_plan  = next((r for r in plan.get("rooms", []) if r.get("id") == room_id), None)
        bounds     = (room_plan or {}).get("bounds_m") or {
            "x_min": rx - 2.0, "y_min": ry - 2.0,
            "x_max": rx + 2.0, "y_max": ry + 2.0,
        }
        bx1 = float(bounds["x_min"])
        by1 = float(bounds["y_min"])
        bx2 = float(bounds["x_max"])
        by2 = float(bounds["y_max"])

        # 3. Filter elements to those belonging to this room
        pad = 0.10  # tolerance: openings sit ON the wall, so slightly outside bounds

        def _in(loc: dict[str, Any]) -> bool:
            x, y = loc.get("x", 0), loc.get("y", 0)
            return bx1 - pad <= x <= bx2 + pad and by1 - pad <= y <= by2 + pad

        all_walls = plan.get("walls", [])
        all_openings = plan.get("openings", [])
        all_furniture = plan.get("furniture", [])

        room_walls = [
            w for w in all_walls
            if _in(w.get("start", {})) or _in(w.get("end", {}))
        ]
        room_openings = [o for o in all_openings if _in(o.get("location", {}))]
        room_furniture = [f for f in all_furniture if _in(f.get("location", {}))]

        # 4. Interior dimensions
        int_w, int_d = _interior_dims(bounds, room_walls)

        # 5. Run checks
        checks: list[HabitabilityCheck] = [
            _chk_area(area_m2, room_type),
            _chk_dim_minor(int_w, int_d, room_type),
            _chk_natural_light(area_m2, room_openings),
            _chk_door_corner(room_openings, room_walls),
            *_chk_bed_clearances(int_w, int_d, room_openings, room_furniture),
            _chk_closet(room_type, int_w, int_d, room_walls, room_furniture, bx1, by1, bx2, by2),
        ]

        pts, grade = _score(checks)
        n_pass = sum(1 for c in checks if c.status == "pass")
        n_warn = sum(1 for c in checks if c.status == "warn")
        n_fail = sum(1 for c in checks if c.status == "fail")

        return {
            "ok": True,
            "room_id": room_id,
            "room_name": room_name,
            "room_type": room_type,
            "area_m2": area_m2,
            "interior_dims_m": {"width": int_w, "depth": int_d},
            "score": pts,
            "grade": grade,
            "summary": f"{n_pass} pass · {n_warn} warn · {n_fail} fail",
            "checks": [c.to_dict() for c in checks],
        }
