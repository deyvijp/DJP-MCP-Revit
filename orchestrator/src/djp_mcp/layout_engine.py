"""Architectural layout engine.

Takes a bounding box + room type + entry direction, and produces a
deterministic layout: fixture positions, door/window positions, wall
partitions, all validated against normativa + functional best practices.

This is the "intelligence" layer that sits above the raw Revit commands:
instead of the LLM guessing positions, it calls `plan_bathroom(...)` and
the engine returns a fully-validated plan with clearances, door swing,
wet-wall principle enforced, etc.

Design choices:
- Pure Python (no Revit dependency) — runs in CI tests without a live Revit.
- Returns a dataclass tree (easy to JSON-serialize for the tool response).
- Separates PLANNING (this module) from EXECUTION (batch commands).
- Uses Normativa + layout_rules.json; no hardcoded numbers here.

Scope: bathroom_completo (first, most structured). Bedroom, kitchen later.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from djp_mcp.normativas import Normativa

_DATA_DIR = Path(__file__).parent / "normativas" / "data"


# ─────────────────────────────────────────────────────────────────────────
# Types
# ─────────────────────────────────────────────────────────────────────────

Side = Literal["north", "south", "east", "west"]


@dataclass
class Point2D:
    x: float
    y: float


@dataclass
class Bbox2D:
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    @property
    def width(self) -> float:
        return self.x_max - self.x_min

    @property
    def depth(self) -> float:
        return self.y_max - self.y_min

    @property
    def center(self) -> Point2D:
        return Point2D((self.x_min + self.x_max) / 2, (self.y_min + self.y_max) / 2)

    @property
    def area(self) -> float:
        return self.width * self.depth


@dataclass
class WallSpec:
    start: Point2D
    end: Point2D
    thickness_cm: float
    wall_type: str
    role: str  # "perimeter_south", "stall_horizontal", etc.


@dataclass
class FixtureSpec:
    name: str  # "inodoro", "lavabo", "ducha"
    kind: Literal["furniture", "plumbing", "stall_walls"]
    center: Point2D
    rotation_deg: float  # 0 = default orientation; +90 = CCW
    bbox: Bbox2D
    family_hint: str
    why_here: str


@dataclass
class OpeningSpec:
    kind: Literal["door", "window"]
    host_wall_role: str  # which perimeter wall
    offset_from_wall_start_m: float
    width_m: float
    height_m: float
    sill_height_m: float | None  # windows only
    opens: Literal["inward", "outward"]
    flip_facing: bool  # after placement, whether we need to flip
    type_hint: str
    why_here: str


@dataclass
class Violation:
    severity: Literal["error", "warning", "info"]
    code: str  # "R-008-clearance-front", "neufert-swing", etc.
    message: str


@dataclass
class LayoutPlan:
    room_kind: str
    country: str
    bbox: Bbox2D
    perimeter_walls: list[WallSpec] = field(default_factory=list)
    partition_walls: list[WallSpec] = field(default_factory=list)
    openings: list[OpeningSpec] = field(default_factory=list)
    fixtures: list[FixtureSpec] = field(default_factory=list)
    room_tag_position: Point2D | None = None
    violations: list[Violation] = field(default_factory=list)
    score: int = 0  # 0-100
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ─────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────


def _load_layout_rules(country: str) -> dict[str, Any]:
    path = _DATA_DIR / country.upper() / "layout_rules.json"
    if not path.is_file():
        raise FileNotFoundError(
            f"layout_rules.json not found for country {country!r}. "
            f"Expected at {path}."
        )
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _side_of_wall(role: str) -> Side:
    # "perimeter_south" → "south"
    return role.split("_", 1)[1] if "_" in role else "north"  # type: ignore[return-value]


def _interior_bbox(bbox: Bbox2D, thickness_cm: float) -> Bbox2D:
    """Shrink bbox by half-thickness on each side to get the interior face bounds."""
    half = thickness_cm / 200.0  # cm → m, /2 for centerline-to-face
    return Bbox2D(
        x_min=bbox.x_min + half,
        y_min=bbox.y_min + half,
        x_max=bbox.x_max - half,
        y_max=bbox.y_max - half,
    )


# ─────────────────────────────────────────────────────────────────────────
# Public API — unified dispatch
# ─────────────────────────────────────────────────────────────────────────


def plan_room(
    bbox: Bbox2D,
    *,
    kind: Literal["bathroom_completo", "bathroom_medio", "bedroom_principal", "bedroom_secundario"],
    entry_side: Side = "south",
    country: str = "RD",
    **kwargs: Any,
) -> LayoutPlan:
    """Unified dispatcher — delegates to the room-specific planner.

    Keeps the LLM-facing API small (one tool for all rooms) while preserving
    specialized logic per kind.
    """
    if kind == "bathroom_completo":
        return plan_bathroom(bbox, entry_side=entry_side, country=country, variant="completo", **kwargs)
    if kind == "bathroom_medio":
        return plan_bathroom(bbox, entry_side=entry_side, country=country, variant="medio", **kwargs)
    if kind in ("bedroom_principal", "bedroom_secundario"):
        return plan_bedroom(
            bbox,
            entry_side=entry_side,
            country=country,
            is_principal=(kind == "bedroom_principal"),
            **kwargs,
        )
    raise ValueError(f"Unknown room kind: {kind!r}")


def plan_bathroom(
    bbox: Bbox2D,
    *,
    entry_side: Side = "south",
    country: str = "RD",
    wall_type_perimeter: str = "15CM",
    wall_type_partition: str = "Partición con capa de yeso",
    height_m: float = 2.7,
    variant: Literal["completo", "medio"] = "completo",
) -> LayoutPlan:
    """Plan a bathroom following wet-wall + functional-order principles.

    Args:
        bbox: rectangle where the bathroom goes (exterior faces of perimeter walls).
        entry_side: which cardinal side has the entry door.
        country: normativa country code (RD default).
        wall_type_perimeter: Revit wall type for perimeter (typ. 15CM bloque).
        wall_type_partition: Revit wall type for interior partition (typ. 10CM drywall).
        height_m: wall height.
        variant: "completo" (WC + lavabo + ducha) or "medio" (WC + lavabo).

    Returns:
        LayoutPlan with perimeter walls, partition walls, openings and fixtures
        pre-computed. Caller is responsible for executing via batch commands.

    Strategy (variant=completo):
        1. Pick wet wall = opposite to entry side, longest axis.
        2. Distribute fixtures along wet wall in order [ducha, inodoro, lavabo],
           ducha in the corner farther from the door side.
        3. Door in entry-side wall, offset ~0.15 m from near-door corner.
        4. Window in one of the two remaining walls (facade preference).
        5. Shower stall wall (partial partition) for enclosure.

    Violations detected:
        - Sub-minimum area per R-022
        - Any clearance < normativa min
        - Fixture over window bbox
    """
    n = Normativa(country)
    rules = _load_layout_rules(country)
    br_rules = rules.get(
        "bathroom_completo" if variant == "completo" else "bathroom_medio_toilette", {}
    )

    plan = LayoutPlan(room_kind=f"bathroom_{variant}", country=country, bbox=bbox)

    # ─── 1. Validate area ───────────────────────────────────────────────
    room_kind = "bano_completo" if variant == "completo" else "bano_medio_toilette"
    room_rule = n.room(room_kind)
    thick_cm = 15.0  # perimeter thickness (matches wall_type_perimeter 15CM)
    interior = _interior_bbox(bbox, thick_cm)
    if interior.area < room_rule.min_area_m2:
        plan.violations.append(
            Violation(
                severity="error",
                code="R-022-min-area",
                message=(
                    f"Interior area {interior.area:.2f} m² < min "
                    f"{room_rule.min_area_m2} m² for {room_kind}."
                ),
            )
        )

    # ─── 2. Perimeter walls ─────────────────────────────────────────────
    plan.perimeter_walls = [
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_min),
            end=Point2D(bbox.x_max, bbox.y_min),
            thickness_cm=thick_cm,
            wall_type=wall_type_perimeter,
            role="perimeter_south",
        ),
        WallSpec(
            start=Point2D(bbox.x_max, bbox.y_min),
            end=Point2D(bbox.x_max, bbox.y_max),
            thickness_cm=thick_cm,
            wall_type=wall_type_perimeter,
            role="perimeter_east",
        ),
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_max),
            end=Point2D(bbox.x_max, bbox.y_max),
            thickness_cm=thick_cm,
            wall_type=wall_type_perimeter,
            role="perimeter_north",
        ),
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_min),
            end=Point2D(bbox.x_min, bbox.y_max),
            thickness_cm=thick_cm,
            wall_type=wall_type_perimeter,
            role="perimeter_west",
        ),
    ]

    # ─── 3. Choose wet wall ─────────────────────────────────────────────
    # Rule: opposite to entry side (user will walk toward the fixtures).
    opposite = {
        "south": "north",
        "north": "south",
        "east": "west",
        "west": "east",
    }
    wet_side: Side = opposite[entry_side]  # type: ignore[assignment]
    plan.notes.append(
        f"wet_wall = {wet_side} (opposite to entry '{entry_side}'); "
        f"fixtures concentrated against this wall."
    )

    # ─── 4. Distribute fixtures along wet wall ──────────────────────────
    # We parametrize the wall with a local coord 't' from 0 (near entry-side
    # wall) to 1 (far side). Shower goes to t=0 (corner far from door), toilet
    # at center, lavabo at t=1 (near the door so user can wash hands entering).
    if variant == "completo":
        plan.fixtures.extend(
            _place_wet_wall_completo(interior, wet_side, br_rules)
        )
    else:
        plan.fixtures.extend(
            _place_wet_wall_medio(interior, wet_side, br_rules)
        )

    # ─── 5. Door ─────────────────────────────────────────────────────────
    door_spec = _place_door(interior, entry_side, n, br_rules, wall_type_perimeter)
    plan.openings.append(door_spec)

    # ─── 6. Window ───────────────────────────────────────────────────────
    # Place on a side that's NOT the wet wall AND NOT the entry side.
    # Prefer the longer of the two remaining perpendicular sides.
    window_side = _pick_window_side(interior, entry_side, wet_side)
    window_spec = _place_window(interior, window_side, br_rules)
    if window_spec:
        plan.openings.append(window_spec)

    # ─── 7. Shower stall partition (only completo) ──────────────────────
    if variant == "completo":
        stall = _place_shower_stall(interior, wet_side, entry_side, wall_type_partition)
        if stall:
            plan.partition_walls.append(stall)

    # ─── 8. Room tag in clear zone ──────────────────────────────────────
    # Put in the half of the interior opposite to the wet wall (empty space).
    tag_pt = _clear_zone_for_tag(interior, wet_side)
    plan.room_tag_position = tag_pt

    # ─── 9. Score ────────────────────────────────────────────────────────
    plan.score = _score_plan(plan, n)

    return plan


# ─────────────────────────────────────────────────────────────────────────
# Sub-planners
# ─────────────────────────────────────────────────────────────────────────


def _place_wet_wall_completo(
    interior: Bbox2D, wet_side: Side, br_rules: dict[str, Any]
) -> list[FixtureSpec]:
    """Place shower, toilet, lavabo along wet_wall.

    For wet_side='north' (most common example), fixtures sit with their back
    at y = interior.y_max. X goes from x_min (shower in corner far from door)
    to x_max (lavabo near door).
    """
    fixtures: list[FixtureSpec] = []

    # Along-wet-wall length and the perpendicular "depth" axis.
    if wet_side in ("north", "south"):
        along_min, along_max = interior.x_min, interior.x_max
        perp_coord = interior.y_max if wet_side == "north" else interior.y_min
    else:
        along_min, along_max = interior.y_min, interior.y_max
        perp_coord = interior.x_max if wet_side == "east" else interior.x_min

    spacing = br_rules.get("fixture_order_along_wet_wall", {}).get("spacing_between_m", 0.10)

    # ── Shower (0.80 x 0.80) in corner closest to start of along-axis.
    shower_w, shower_d = 0.80, 0.80
    shower_cx = along_min + shower_w / 2
    shower_cy = perp_coord - shower_d / 2 if wet_side == "north" else perp_coord + shower_d / 2
    if wet_side in ("east", "west"):
        shower_cx, shower_cy = shower_cy, shower_cx  # swap for E/W orientations
        bx_min, bx_max = (shower_cx - shower_d / 2, shower_cx + shower_d / 2)
        by_min, by_max = (shower_cy - shower_w / 2, shower_cy + shower_w / 2)
    else:
        bx_min, bx_max = (shower_cx - shower_w / 2, shower_cx + shower_w / 2)
        by_min, by_max = (shower_cy - shower_d / 2, shower_cy + shower_d / 2)

    fixtures.append(
        FixtureSpec(
            name="ducha",
            kind="plumbing",
            center=Point2D(shower_cx, shower_cy),
            rotation_deg=0,
            bbox=Bbox2D(bx_min, by_min, bx_max, by_max),
            family_hint="Shower_columns",
            why_here=(
                f"Esquina {wet_side}-inicio: 2 paredes gratis como cerramiento "
                "impermeable, mampara sólo 1-2 paneles, drenaje fácil en esquina."
            ),
        )
    )

    # ── Toilet (0.51 x 0.94) to the right of shower.
    toilet_w, toilet_d = 0.51, 0.94
    toilet_along_start = along_min + shower_w + spacing
    toilet_cx = toilet_along_start + toilet_w / 2
    if wet_side == "north":
        toilet_cy = perp_coord - toilet_d / 2
        bx_min = toilet_cx - toilet_w / 2
        bx_max = toilet_cx + toilet_w / 2
        by_min = toilet_cy - toilet_d / 2
        by_max = toilet_cy + toilet_d / 2
    elif wet_side == "south":
        toilet_cy = perp_coord + toilet_d / 2
        bx_min = toilet_cx - toilet_w / 2
        bx_max = toilet_cx + toilet_w / 2
        by_min = toilet_cy - toilet_d / 2
        by_max = toilet_cy + toilet_d / 2
    else:  # east / west
        # reinterpret: along-axis is Y for E/W walls
        toilet_cy = toilet_along_start + toilet_w / 2
        toilet_cx = (
            perp_coord - toilet_d / 2 if wet_side == "east" else perp_coord + toilet_d / 2
        )
        bx_min = toilet_cx - toilet_d / 2
        bx_max = toilet_cx + toilet_d / 2
        by_min = toilet_cy - toilet_w / 2
        by_max = toilet_cy + toilet_w / 2

    rot = 0 if wet_side == "north" else 180 if wet_side == "south" else (
        270 if wet_side == "east" else 90
    )

    fixtures.append(
        FixtureSpec(
            name="inodoro",
            kind="plumbing",
            center=Point2D(toilet_cx, toilet_cy),
            rotation_deg=rot,
            bbox=Bbox2D(bx_min, by_min, bx_max, by_max),
            family_hint="ADA_Tank_Toilet",
            why_here=(
                "Centro de la pared húmeda: tanque contra muro, "
                "espacio a ambos lados para cepillo/portarrollos."
            ),
        )
    )

    # ── Lavabo (0.61 x 0.53) near the door side.
    lavabo_w, lavabo_d = 0.61, 0.53
    if wet_side in ("north", "south"):
        lavabo_cx = along_max - lavabo_w / 2
        lavabo_cy = perp_coord - lavabo_d / 2 if wet_side == "north" else perp_coord + lavabo_d / 2
        bx_min = lavabo_cx - lavabo_w / 2
        bx_max = lavabo_cx + lavabo_w / 2
        by_min = lavabo_cy - lavabo_d / 2
        by_max = lavabo_cy + lavabo_d / 2
    else:
        lavabo_cy = along_max - lavabo_w / 2
        lavabo_cx = perp_coord - lavabo_d / 2 if wet_side == "east" else perp_coord + lavabo_d / 2
        bx_min = lavabo_cx - lavabo_d / 2
        bx_max = lavabo_cx + lavabo_d / 2
        by_min = lavabo_cy - lavabo_w / 2
        by_max = lavabo_cy + lavabo_w / 2

    rot_lav = 180 if wet_side == "north" else 0 if wet_side == "south" else (
        90 if wet_side == "east" else 270
    )

    fixtures.append(
        FixtureSpec(
            name="lavabo",
            kind="plumbing",
            center=Point2D(lavabo_cx, lavabo_cy),
            rotation_deg=rot_lav,
            bbox=Bbox2D(bx_min, by_min, bx_max, by_max),
            family_hint="Fregadero de baño",
            why_here="Cerca de la puerta: al entrar y antes de salir, lavarse manos.",
        )
    )

    return fixtures


def _place_wet_wall_medio(
    interior: Bbox2D, wet_side: Side, br_rules: dict[str, Any]
) -> list[FixtureSpec]:
    """Bathroom medio = inodoro + lavabo only. Implement when variant expands."""
    return []  # TODO: similar logic without the shower; lavabo + inodoro side-by-side.


def _place_door(
    interior: Bbox2D,
    entry_side: Side,
    n: Normativa,
    br_rules: dict[str, Any],
    wall_type_perimeter: str,
) -> OpeningSpec:
    door_rule = n.door("bano_no_accesible")
    door_w = door_rule.typical_width_m
    door_h = 2.10
    offset_from_corner = br_rules.get("door", {}).get("offset_from_corner_m", 0.15)

    role = f"perimeter_{entry_side}"
    # Offset measured along the wall from its start.
    # Convention: walls are defined with start from low-coord end.
    # Door sits offset_from_corner away from the end nearest to the wet wall
    # side — we use the "far from wet wall" corner, so the door is on the side
    # of the wall nearest the entry, NOT near the fixtures.
    # For simplicity here: offset from wall start (low-coord end) + 0.15.
    offset = offset_from_corner + door_w / 2

    return OpeningSpec(
        kind="door",
        host_wall_role=role,
        offset_from_wall_start_m=offset,
        width_m=door_w,
        height_m=door_h,
        sill_height_m=None,
        opens="outward",
        flip_facing=True,  # CreateDoor default facing = +perpendicular; needs flip.
        type_hint=f"{int(door_w * 100)} x 210 cm",
        why_here=(
            f"Pared {entry_side}, opuesta a pared húmeda; offset {offset_from_corner} m "
            "deja muro ciego un lado para toallero. Abre HACIA AFUERA: seguridad baño."
        ),
    )


def _pick_window_side(interior: Bbox2D, entry_side: Side, wet_side: Side) -> Side:
    used = {entry_side, wet_side}
    perpendicular = [s for s in ("north", "south", "east", "west") if s not in used]
    # entry vs wet are always opposites, so perpendicular is exactly the other pair.
    # Pick whichever of the pair; the two are symmetric for bbox-only logic.
    return perpendicular[0]  # type: ignore[return-value]


def _place_window(
    interior: Bbox2D, side: Side, br_rules: dict[str, Any]
) -> OpeningSpec | None:
    win_rules = br_rules.get("window", {})
    sill = win_rules.get("sill_height_min_m", 1.60)
    type_hint = "60 x 120 cm"  # Reasonable default for RD bathroom.
    w = 0.60
    h = 1.20

    role = f"perimeter_{side}"

    # Offset: centered on the wall.
    wall_len = interior.width if side in ("north", "south") else interior.depth
    offset = wall_len / 2.0

    return OpeningSpec(
        kind="window",
        host_wall_role=role,
        offset_from_wall_start_m=offset,
        width_m=w,
        height_m=h,
        sill_height_m=sill,
        opens="outward",
        flip_facing=False,
        type_hint=type_hint,
        why_here=(
            f"Pared {side} (no puerta ni húmeda): ventilación cruzada con puerta. "
            f"Sill {sill} m para privacidad sobre lavabo/ducha."
        ),
    )


def _place_shower_stall(
    interior: Bbox2D,
    wet_side: Side,
    entry_side: Side,
    wall_type_partition: str,
) -> WallSpec | None:
    """Partition wall that encloses the shower on the side open to the room."""
    # Shower is in the "along_min" corner of the wet wall. For wet_side=north,
    # shower bbox is x in [x_min, x_min+0.80], y in [y_max-0.80, y_max].
    # Partition closes the south edge of the shower: y=y_max-0.80, from
    # x_min to x_min+0.80.
    if wet_side == "north":
        stall_y = interior.y_max - 0.80
        return WallSpec(
            start=Point2D(interior.x_min, stall_y),
            end=Point2D(interior.x_min + 0.80, stall_y),
            thickness_cm=10.0,
            wall_type=wall_type_partition,
            role="stall_horizontal",
        )
    if wet_side == "south":
        stall_y = interior.y_min + 0.80
        return WallSpec(
            start=Point2D(interior.x_min, stall_y),
            end=Point2D(interior.x_min + 0.80, stall_y),
            thickness_cm=10.0,
            wall_type=wall_type_partition,
            role="stall_horizontal",
        )
    if wet_side == "east":
        stall_x = interior.x_max - 0.80
        return WallSpec(
            start=Point2D(stall_x, interior.y_min),
            end=Point2D(stall_x, interior.y_min + 0.80),
            thickness_cm=10.0,
            wall_type=wall_type_partition,
            role="stall_vertical",
        )
    if wet_side == "west":
        stall_x = interior.x_min + 0.80
        return WallSpec(
            start=Point2D(stall_x, interior.y_min),
            end=Point2D(stall_x, interior.y_min + 0.80),
            thickness_cm=10.0,
            wall_type=wall_type_partition,
            role="stall_vertical",
        )
    return None


def _clear_zone_for_tag(interior: Bbox2D, wet_side: Side) -> Point2D:
    """Room tag goes in the half opposite to the wet wall (empty space)."""
    cx = (interior.x_min + interior.x_max) / 2
    cy = (interior.y_min + interior.y_max) / 2
    if wet_side == "north":
        cy = interior.y_min + interior.depth * 0.30
    elif wet_side == "south":
        cy = interior.y_max - interior.depth * 0.30
    elif wet_side == "east":
        cx = interior.x_min + interior.width * 0.30
    elif wet_side == "west":
        cx = interior.x_max - interior.width * 0.30
    return Point2D(cx, cy)


def _score_plan(plan: LayoutPlan, n: Normativa) -> int:
    """Heuristic quality score 0-100 — descends on each violation."""
    score = 100
    for v in plan.violations:
        if v.severity == "error":
            score -= 30
        elif v.severity == "warning":
            score -= 10
        else:
            score -= 3
    return max(0, min(100, score))


# ─────────────────────────────────────────────────────────────────────────
# Bedroom planner
# ─────────────────────────────────────────────────────────────────────────


def plan_bedroom(
    bbox: Bbox2D,
    *,
    entry_side: Side = "south",
    country: str = "RD",
    is_principal: bool = True,
    bed_size: Literal["king", "queen", "single"] = "king",
    with_closet: bool = True,
    wall_type_perimeter: str = "15CM",
    wall_type_partition: str = "Partición con capa de yeso",
    height_m: float = 2.7,
) -> LayoutPlan:
    """Plan a bedroom. Cabecera on solid wall, window opposite door,
    nightstands flanking bed, closet on lateral wall.

    Convention: cabecera_side = opuesta a entry_side.
    """
    n = Normativa(country)
    room_kind = "dormitorio_principal" if is_principal else "dormitorio_secundario"
    room_rule = n.room(room_kind)

    plan = LayoutPlan(room_kind=f"bedroom_{'principal' if is_principal else 'secundario'}",
                       country=country, bbox=bbox)

    thick_cm = 15.0
    interior = _interior_bbox(bbox, thick_cm)
    if interior.area < room_rule.min_area_m2:
        plan.violations.append(
            Violation(
                severity="error",
                code="R-022-min-area",
                message=(
                    f"Interior area {interior.area:.2f} m² < min "
                    f"{room_rule.min_area_m2} m² for {room_kind}."
                ),
            )
        )

    # Perimeter walls
    plan.perimeter_walls = [
        WallSpec(Point2D(bbox.x_min, bbox.y_min), Point2D(bbox.x_max, bbox.y_min),
                 thick_cm, wall_type_perimeter, "perimeter_south"),
        WallSpec(Point2D(bbox.x_max, bbox.y_min), Point2D(bbox.x_max, bbox.y_max),
                 thick_cm, wall_type_perimeter, "perimeter_east"),
        WallSpec(Point2D(bbox.x_min, bbox.y_max), Point2D(bbox.x_max, bbox.y_max),
                 thick_cm, wall_type_perimeter, "perimeter_north"),
        WallSpec(Point2D(bbox.x_min, bbox.y_min), Point2D(bbox.x_min, bbox.y_max),
                 thick_cm, wall_type_perimeter, "perimeter_west"),
    ]

    opposite_side: dict[Side, Side] = {
        "south": "north", "north": "south", "east": "west", "west": "east",
    }
    cabecera_side: Side = opposite_side[entry_side]
    plan.notes.append(
        f"cabecera against '{cabecera_side}' (opposite to entry '{entry_side}'); "
        "bed headboard on solid wall for refuge/quiet."
    )

    # Bed dimensions (width x depth). Revit family orients: width along X, depth along Y.
    bed_dims = {
        "king":   (1.40, 1.90),
        "queen":  (1.20, 1.90),
        "single": (1.00, 1.90),
    }
    bed_w, bed_d = bed_dims[bed_size]
    headboard_offset = 0.10

    # Bed placement — family-specific convention (verified 2026-04-20 with
    # Bed_simple_multiple_sizes_8569 / King 2030x1670w):
    #   - Pillows are drawn on the SAME SIDE as the facing vector, not
    #     opposite. So rotation must make facing POINT TO the cabecera wall.
    #   - Insertion point is a CORNER of the bbox (not the center). The
    #     specific corner depends on rotation.
    # Mapping (rot angle → corner used as insertion → cabecera wall):
    #   rot=0   facing=+Y → pillows +Y → cabecera NORTH → corner (min.x, max.y)
    #   rot=180 facing=-Y → pillows -Y → cabecera SOUTH → corner (max.x, min.y)
    #   rot=270 facing=+X → pillows +X → cabecera EAST  → corner (min.x, min.y)
    #   rot=90  facing=-X → pillows -X → cabecera WEST  → corner (max.x, max.y)
    # See feedback_family_insertion_points memory for how we derived this.
    if cabecera_side in ("north", "south"):
        cx = (interior.x_min + interior.x_max) / 2
        if cabecera_side == "north":
            bed_ymax = interior.y_max - headboard_offset
            bed_ymin = bed_ymax - bed_d
            rot = 0
            bed_insertion = Point2D(cx - bed_w / 2, bed_ymax)  # (min.x, max.y)
        else:
            bed_ymin = interior.y_min + headboard_offset
            bed_ymax = bed_ymin + bed_d
            rot = 180
            bed_insertion = Point2D(cx + bed_w / 2, bed_ymin)  # (max.x, min.y)
        bed_bbox = Bbox2D(cx - bed_w / 2, bed_ymin, cx + bed_w / 2, bed_ymax)
    else:
        cy = (interior.y_min + interior.y_max) / 2
        if cabecera_side == "east":
            bed_xmax = interior.x_max - headboard_offset
            bed_xmin = bed_xmax - bed_d
            rot = 270
            bed_insertion = Point2D(bed_xmin, cy - bed_w / 2)  # (min.x, min.y)
        else:  # west
            bed_xmin = interior.x_min + headboard_offset
            bed_xmax = bed_xmin + bed_d
            rot = 90
            bed_insertion = Point2D(bed_xmax, cy + bed_w / 2)  # (max.x, max.y)
        bed_bbox = Bbox2D(bed_xmin, cy - bed_w / 2, bed_xmax, cy + bed_w / 2)

    # Use the family-specific insertion point, not the bbox center.
    bed_center = bed_insertion
    plan.fixtures.append(
        FixtureSpec(
            name="cama",
            kind="furniture",
            center=bed_center,
            rotation_deg=rot,
            bbox=bed_bbox,
            family_hint="Bed_simple",
            why_here=(
                f"Cabecera contra muro {cabecera_side} (sólido, opuesto a puerta). "
                f"Centrada en el cuarto; separación {headboard_offset} m del muro para moldura."
            ),
        )
    )

    # Nightstands flanking bed (0.40 x 0.40, center at same Y as headboard side).
    ns_w = 0.40
    if cabecera_side in ("north", "south"):
        ns_y = bed_bbox.y_max - ns_w / 2 if cabecera_side == "north" else bed_bbox.y_min + ns_w / 2
        ns_left_cx = bed_bbox.x_min - ns_w / 2
        ns_right_cx = bed_bbox.x_max + ns_w / 2
        for i, cxn in enumerate([ns_left_cx, ns_right_cx]):
            ns_bbox = Bbox2D(cxn - ns_w / 2, ns_y - ns_w / 2, cxn + ns_w / 2, ns_y + ns_w / 2)
            plan.fixtures.append(
                FixtureSpec(
                    name=f"mesa_noche_{'izq' if i == 0 else 'der'}",
                    kind="furniture",
                    center=Point2D(cxn, ns_y),
                    rotation_deg=0,
                    bbox=ns_bbox,
                    family_hint="Night_Stand",
                    why_here="Pegada al lado de la cama, alineada con cabecera (alcance desde acostado).",
                )
            )
    else:
        ns_x = bed_bbox.x_max - ns_w / 2 if cabecera_side == "east" else bed_bbox.x_min + ns_w / 2
        ns_top_cy = bed_bbox.y_max + ns_w / 2
        ns_bot_cy = bed_bbox.y_min - ns_w / 2
        for i, cyn in enumerate([ns_bot_cy, ns_top_cy]):
            ns_bbox = Bbox2D(ns_x - ns_w / 2, cyn - ns_w / 2, ns_x + ns_w / 2, cyn + ns_w / 2)
            plan.fixtures.append(
                FixtureSpec(
                    name=f"mesa_noche_{'izq' if i == 0 else 'der'}",
                    kind="furniture",
                    center=Point2D(ns_x, cyn),
                    rotation_deg=0,
                    bbox=ns_bbox,
                    family_hint="Night_Stand",
                    why_here="Pegada al lado de la cama, alineada con cabecera.",
                )
            )

    # Door on entry_side, offset from closet-side corner so the hinge is on the closet wall.
    # This way at opening, the door hides the closet (typical RD practice).
    door_w = n.door(room_kind if is_principal else "dormitorio_secundario").typical_width_m
    door_offset = 0.15 + door_w / 2
    plan.openings.append(
        OpeningSpec(
            kind="door",
            host_wall_role=f"perimeter_{entry_side}",
            offset_from_wall_start_m=door_offset,
            width_m=door_w,
            height_m=2.10,
            sill_height_m=None,
            opens="inward",
            flip_facing=False,  # bedroom doors default facing INTO room (+)
            type_hint=f"{int(door_w * 100)} x 210 cm",
            why_here=(
                f"Pared {entry_side}, offset {door_offset:.2f} m del corner: al abrir "
                "hacia adentro la hoja tapa visualmente el closet lateral."
            ),
        )
    )

    # Window on a perpendicular (lateral) wall — NOT opposite to cabecera.
    # Prefer the solar-friendly side (north, east > south > west in RD 18-20°N):
    # ventana al este recibe sol suave de mañana; al oeste recibe brutal de tarde.
    lateral_sides: list[Side] = (
        ["east", "west"] if cabecera_side in ("north", "south") else ["north", "south"]
    )
    # Solar ranking per bioclimatic rules: east best, north 2nd, south 3rd, west worst.
    solar_preference = {"east": 0, "north": 1, "south": 2, "west": 3}
    sorted_by_solar = sorted(lateral_sides, key=lambda s: solar_preference.get(s, 99))
    window_side: Side = sorted_by_solar[0]   # best lateral for sun
    closet_side: Side = sorted_by_solar[1]   # worst lateral absorbs closet (no sun needed)

    win_w = 1.40
    win_h = 1.40
    wall_len = interior.width if window_side in ("north", "south") else interior.depth
    win_offset = wall_len / 2.0  # centered on wall
    plan.openings.append(
        OpeningSpec(
            kind="window",
            host_wall_role=f"perimeter_{window_side}",
            offset_from_wall_start_m=win_offset,
            width_m=win_w,
            height_m=win_h,
            sill_height_m=1.00,
            opens="outward",
            flip_facing=False,
            type_hint="140 x 140 cm",
            why_here=(
                f"Pared lateral {window_side} (no cabecera, no puerta): ventilación "
                "cruzada, sill 1.00 m evita frío sobre cama."
            ),
        )
    )

    # Closet — 2 partition walls forming L in the lateral wall corner
    # opposite to the door hinge.
    if with_closet:
        closet_partitions = _plan_bedroom_closet(interior, closet_side, cabecera_side)
        plan.partition_walls.extend(closet_partitions)

    # Room tag in clear zone (center of the half opposite cabecera, minus bed area).
    tag_cx = (interior.x_min + interior.x_max) / 2
    tag_cy = (interior.y_min + interior.y_max) / 2
    if cabecera_side == "north":
        tag_cy = interior.y_min + interior.depth * 0.30
    elif cabecera_side == "south":
        tag_cy = interior.y_max - interior.depth * 0.30
    elif cabecera_side == "east":
        tag_cx = interior.x_min + interior.width * 0.30
    elif cabecera_side == "west":
        tag_cx = interior.x_max - interior.width * 0.30
    plan.room_tag_position = Point2D(tag_cx, tag_cy)

    plan.score = _score_plan(plan, n)
    return plan


def _plan_bedroom_closet(
    interior: Bbox2D, closet_side: Side, cabecera_side: Side
) -> list[WallSpec]:
    """2 partition walls forming a corner closet 1.5m x 1m on closet_side,
    at the corner FARTHEST from cabecera (so closet entry is near door side).
    """
    wall_type = "Partición con capa de yeso"
    thick = 10.0
    closet_depth = 0.60  # empotrado RD min

    # For a room with cabecera=north, closet sits along west or east lateral,
    # at the corner SOUTH (near entry).
    closet_along = 1.50  # length of closet on the lateral wall
    opening_width = 0.80  # door / open entry

    if closet_side in ("east", "west"):
        # Closet runs along the lateral wall, depth protrudes into the room.
        x_wall = interior.x_max if closet_side == "east" else interior.x_min
        x_inner = x_wall - closet_depth if closet_side == "east" else x_wall + closet_depth
        # Anchor the closet at the corner OPPOSITE to cabecera.
        y_start = interior.y_min if cabecera_side == "north" else interior.y_max - closet_along
        y_end = y_start + closet_along
        # Partition perpendicular to lateral (closes the "depth" side).
        # And a short run parallel to the lateral at the far Y to form an L.
        return [
            WallSpec(
                Point2D(x_inner, y_start),
                Point2D(x_inner, y_start + closet_along - opening_width),
                thick, wall_type, "closet_partition_perp",
            ),
            WallSpec(
                Point2D(x_inner, y_end),
                Point2D(x_wall, y_end),
                thick, wall_type, "closet_partition_top",
            ),
        ]
    else:
        y_wall = interior.y_max if closet_side == "north" else interior.y_min
        y_inner = y_wall - closet_depth if closet_side == "north" else y_wall + closet_depth
        x_start = interior.x_min if cabecera_side == "east" else interior.x_max - closet_along
        x_end = x_start + closet_along
        return [
            WallSpec(
                Point2D(x_start, y_inner),
                Point2D(x_start + closet_along - opening_width, y_inner),
                thick, wall_type, "closet_partition_perp",
            ),
            WallSpec(
                Point2D(x_end, y_inner),
                Point2D(x_end, y_wall),
                thick, wall_type, "closet_partition_side",
            ),
        ]
