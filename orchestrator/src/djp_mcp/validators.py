"""Architectural validators — the 'Skills' (quality filters) of the MCP.

Each validator takes a plan (or proposed placement) + the Normativa for a
country and returns a list of Violations with severity. They're pure
functions so they can be called from inside the layout engine OR
standalone from FastMCP tools.

Design: mirrors the `layout_engine.Violation` dataclass. Adding a new
rule = adding a function here, not touching the planner.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from djp_mcp.normativas import Normativa

Severity = Literal["error", "warning", "info"]


@dataclass
class SkillViolation:
    """Rich violation — designed to teach the LLM.

    Required: severity, code, message. Optional rich fields help the LLM
    reason about *how* to fix the problem, not just *that* there is one.
    """
    severity: Severity
    code: str
    message: str
    suggestion: str | None = None
    value_actual: float | None = None
    value_required: float | None = None
    unit: str | None = None
    reference: str | None = None
    why_matters: str | None = None
    element_refs: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }
        if self.suggestion is not None:
            out["suggestion"] = self.suggestion
        if self.value_actual is not None:
            out["value_actual"] = self.value_actual
        if self.value_required is not None:
            out["value_required"] = self.value_required
        if self.unit is not None:
            out["unit"] = self.unit
        if self.reference is not None:
            out["reference"] = self.reference
        if self.why_matters is not None:
            out["why_matters"] = self.why_matters
        if self.element_refs is not None:
            out["element_refs"] = self.element_refs
        return out


# ─────────────────────────────────────────────────────────────────────────
# Bioclimatic (solar orientation)
# ─────────────────────────────────────────────────────────────────────────


def validate_bioclimatic_window(
    window_side: str,
    room_kind: str,
    country: str = "RD",
    has_west_protection: bool = False,
) -> list[SkillViolation]:
    """Warn when a window is placed on a solar-unfriendly side.

    Args:
        window_side: 'north' | 'south' | 'east' | 'west'
        room_kind: 'bedroom_principal', 'living_room', 'kitchen', etc.
        country: normativa country.
        has_west_protection: if True, west windows have overhangs/persianas.
    """
    violations: list[SkillViolation] = []
    n = Normativa(country)
    rules = n.solar_rules("windows").raw

    avoid = rules.get("avoid_sides", [])
    if window_side in avoid and not has_west_protection:
        protections = rules.get("if_must_use_west", {}).get("protections_required_any_of", [])
        violations.append(
            SkillViolation(
                severity="warning",
                code="BIO-west-sun",
                message=(
                    f"Ventana en pared {window_side}: sol de tarde brutal en "
                    f"latitudes 18-20°N (RD). Temp interior +5-10°C, "
                    f"deslumbramiento fuerte 13-18h."
                ),
                suggestion=(
                    f"Si es inevitable la pared {window_side}, agregar protección: "
                    + ", ".join(protections[:3])
                ),
            )
        )

    # Room-kind specific rules.
    try:
        kind_map = {
            "bedroom_principal": "bedrooms",
            "bedroom_secundario": "bedrooms",
            "living_room": "living_rooms",
            "kitchen": "kitchens",
        }
        rk = kind_map.get(room_kind)
        if rk:
            kind_rules = n.solar_rules(rk).raw
            if window_side in kind_rules.get("avoid", []):
                violations.append(
                    SkillViolation(
                        severity="warning",
                        code=f"BIO-{rk}-orientation",
                        message=(
                            f"{room_kind}: ventana {window_side} sub-óptima. "
                            + kind_rules.get("why_avoid_west", "")
                        ),
                        suggestion=(
                            f"Orientación ideal para {rk}: "
                            + ", ".join(kind_rules.get("acceptable", []))
                        ),
                    )
                )
    except Exception:
        pass

    return violations


# ─────────────────────────────────────────────────────────────────────────
# Zoning (privacy + noise)
# ─────────────────────────────────────────────────────────────────────────


def validate_room_adjacency_zoning(
    room_a_kind: str,
    room_b_kind: str,
    are_directly_connected: bool,
    country: str = "RD",
) -> list[SkillViolation]:
    """Validate a proposed adjacency between two rooms.

    Args:
        room_a_kind, room_b_kind: room kinds (keys in zonificacion.room_to_zone).
        are_directly_connected: True if they share a door/opening, False if
            they share only a wall (acoustic adjacency only).
    """
    violations: list[SkillViolation] = []
    n = Normativa(country)

    zone_a = n.zone_of(room_a_kind)
    zone_b = n.zone_of(room_b_kind)
    if zone_a is None or zone_b is None:
        return violations  # unknown room kinds — skip.

    # Check must_not / should_not adjacencies (geometric, regardless of door).
    rel = n.required_adjacency(room_a_kind, room_b_kind)
    if rel == "must_not":
        violations.append(
            SkillViolation(
                severity="error",
                code="ZONE-must-not-adjacent",
                message=f"{room_a_kind} y {room_b_kind} NO deben ser adyacentes.",
                suggestion="Insertar cuarto buffer (pasillo, hall) o reubicar.",
            )
        )
    elif rel == "should_not":
        violations.append(
            SkillViolation(
                severity="warning",
                code="ZONE-should-not-adjacent",
                message=f"{room_a_kind} y {room_b_kind} NO deberían ser adyacentes.",
                suggestion="Revisar: ¿es estrictamente necesario?",
            )
        )

    # Check direct-connection rules (door between them).
    if are_directly_connected and zone_a != zone_b:
        transition = n.transition_rule(zone_a, zone_b)
        if transition and transition.raw.get("allowed") is False:
            required = transition.raw.get("required_transition", [])
            violations.append(
                SkillViolation(
                    severity="error",
                    code=f"ZONE-{zone_a}-to-{zone_b}-direct",
                    message=(
                        f"Conexión directa {zone_a} → {zone_b} no permitida. "
                        + transition.raw.get("why", "")
                    ),
                    suggestion=(
                        f"Insertar transición: {', '.join(required)}"
                    ),
                )
            )

    return violations


# ─────────────────────────────────────────────────────────────────────────
# Adjacency graph (bubble diagram)
# ─────────────────────────────────────────────────────────────────────────


def validate_program_adjacencies(
    rooms_in_program: list[str],
    actual_adjacencies: list[tuple[str, str]],
    country: str = "RD",
) -> list[SkillViolation]:
    """Check that MUST adjacencies exist and MUST_NOT ones don't.

    Args:
        rooms_in_program: list of room_kinds present in the floor plan.
        actual_adjacencies: list of tuples of room_kinds that share a wall or door.
    """
    violations: list[SkillViolation] = []
    n = Normativa(country)
    actual_set = {frozenset(a) for a in actual_adjacencies}
    rooms_set = set(rooms_in_program)

    for edge in n.adjacency_edges():
        a, b = edge.get("a"), edge.get("b")
        if a not in rooms_set or b not in rooms_set:
            continue
        rel = edge.get("relation")
        pair = frozenset((a, b))
        is_adjacent = pair in actual_set

        if rel == "must" and not is_adjacent:
            violations.append(
                SkillViolation(
                    severity="error",
                    code="ADJ-must-missing",
                    message=f"{a} y {b} DEBEN ser adyacentes. {edge.get('why', '')}",
                    suggestion=f"Reubicar {a} o {b} para que compartan un muro.",
                )
            )
        elif rel == "should" and not is_adjacent:
            violations.append(
                SkillViolation(
                    severity="info",
                    code="ADJ-should-missing",
                    message=f"{a} y {b} DEBERÍAN ser adyacentes. {edge.get('why', '')}",
                )
            )
        elif rel == "must_not" and is_adjacent:
            violations.append(
                SkillViolation(
                    severity="error",
                    code="ADJ-must-not-adjacent",
                    message=f"{a} y {b} NO DEBEN ser adyacentes. {edge.get('why', '')}",
                    suggestion="Reubicar o insertar buffer.",
                )
            )
        elif rel == "should_not" and is_adjacent:
            violations.append(
                SkillViolation(
                    severity="warning",
                    code="ADJ-should-not-adjacent",
                    message=f"{a} y {b} NO DEBERÍAN ser adyacentes. {edge.get('why', '')}",
                )
            )
    return violations


# ─────────────────────────────────────────────────────────────────────────
# Structural (grid + R-001)
# ─────────────────────────────────────────────────────────────────────────


def validate_grid_alignment(
    walls: list[tuple[float, float, float, float]],
    grid_x_spacing_m: float,
    grid_y_spacing_m: float,
    grid_origin: tuple[float, float] = (0.0, 0.0),
    tolerance_m: float = 0.15,
    country: str = "RD",
) -> list[SkillViolation]:
    """Check that walls align to a structural grid (column spacing).

    Args:
        walls: list of (x1, y1, x2, y2) in meters.
        grid_x_spacing_m / grid_y_spacing_m: typical 4.0m for residential.
        tolerance_m: 0.15m default = column 30cm can absorb the wall.
    """
    violations: list[SkillViolation] = []
    ox, oy = grid_origin

    for idx, (x1, y1, x2, y2) in enumerate(walls):
        # For each wall endpoint, check distance to nearest grid intersection.
        for px, py, endpoint in [(x1, y1, "start"), (x2, y2, "end")]:
            grid_x = ox + round((px - ox) / grid_x_spacing_m) * grid_x_spacing_m
            grid_y = oy + round((py - oy) / grid_y_spacing_m) * grid_y_spacing_m
            dx = abs(px - grid_x)
            dy = abs(py - grid_y)
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > tolerance_m:
                violations.append(
                    SkillViolation(
                        severity="warning",
                        code="STRUCT-off-grid",
                        message=(
                            f"Wall #{idx} {endpoint} ({px:.2f}, {py:.2f}) está "
                            f"a {dist:.2f}m del eje de columnas más cercano "
                            f"({grid_x:.2f}, {grid_y:.2f})."
                        ),
                        suggestion=(
                            f"Snap a ({grid_x:.2f}, {grid_y:.2f}) o aceptar "
                            f"viga voladiza (requiere cálculo estructural)."
                        ),
                    )
                )
    return violations


def validate_circulation_width(
    corridor_width_m: float,
    country: str = "RD",
    accessible: bool = False,
) -> list[SkillViolation]:
    """Check that a corridor meets R-001 min width (0.90m residential, 1.20m accessible)."""
    violations: list[SkillViolation] = []
    n = Normativa(country)
    rule = n.R_001("pasillo_residencial").raw
    required = rule.get("ancho_accesible_R007_m" if accessible else "ancho_util_min_m", 0.90)
    if corridor_width_m < required:
        violations.append(
            SkillViolation(
                severity="error",
                code="R-001-corridor-narrow",
                message=(
                    f"Ancho pasillo {corridor_width_m:.2f}m < mínimo R-001 "
                    f"{required}m ({'accesible' if accessible else 'residencial'})."
                ),
                suggestion=f"Ampliar pasillo a mínimo {required}m.",
            )
        )
    return violations


# ─────────────────────────────────────────────────────────────────────────
# Minimum Measurements (R-008 clearances, R-022 ventilation, etc.)
# ─────────────────────────────────────────────────────────────────────────


def _bbox_overlap(a: dict, b: dict) -> bool:
    """2D bbox overlap check. Each dict has x_min, y_min, x_max, y_max."""
    return not (
        a["x_max"] < b["x_min"]
        or a["x_min"] > b["x_max"]
        or a["y_max"] < b["y_min"]
        or a["y_min"] > b["y_max"]
    )


def _bbox_distance_m(a: dict, b: dict) -> float:
    """Minimum planar distance between two axis-aligned 2D bboxes.
    Returns 0 if they overlap."""
    dx = max(a["x_min"] - b["x_max"], b["x_min"] - a["x_max"], 0)
    dy = max(a["y_min"] - b["y_max"], b["y_min"] - a["y_max"], 0)
    return (dx * dx + dy * dy) ** 0.5


def validate_bathroom_measurements(
    fixtures: list[dict[str, Any]],
    room_bbox: dict[str, float],
    country: str = "RD",
) -> list[SkillViolation]:
    """Validate R-008 minimum distances in a bathroom layout.

    Args:
        fixtures: list of {name, bbox: {x_min,y_min,x_max,y_max}}. Expected
            names: 'inodoro', 'lavabo', 'ducha'.
        room_bbox: interior bbox of the room.

    Rich error example:
        value_actual 0.40, value_required 0.60, reference 'MIVED R-008 + Neufert'
    """
    violations: list[SkillViolation] = []
    n = Normativa(country)
    baths = n.category("bathrooms").get("fixture_clearances", {})

    by_name = {f["name"]: f for f in fixtures}
    inodoro = by_name.get("inodoro")
    lavabo = by_name.get("lavabo")
    ducha = by_name.get("ducha")

    # Toilet front clearance (toward interior, away from wet wall).
    if inodoro is not None:
        toilet_rule = baths.get("inodoro", {})
        min_front = toilet_rule.get("min_front_m", 0.60)
        # Approximate front distance: from inodoro bbox to the opposite wall
        # of the room (shortest perpendicular clearance).
        distances_to_room_sides = {
            "south": inodoro["bbox"]["y_min"] - room_bbox["y_min"],
            "north": room_bbox["y_max"] - inodoro["bbox"]["y_max"],
            "west": inodoro["bbox"]["x_min"] - room_bbox["x_min"],
            "east": room_bbox["x_max"] - inodoro["bbox"]["x_max"],
        }
        front_clearance = max(distances_to_room_sides.values())
        if front_clearance < min_front:
            violations.append(
                SkillViolation(
                    severity="error",
                    code="R-008-toilet-front-clearance",
                    message=(
                        f"Frente del inodoro: {front_clearance:.2f} m libres. "
                        f"Mínimo R-008: {min_front} m."
                    ),
                    value_actual=round(front_clearance, 3),
                    value_required=min_front,
                    unit="m",
                    reference="MIVED R-008 + Neufert",
                    why_matters="Permite sentarse, levantarse y realizar aseo frontal sin tocar muro/mueble.",
                    suggestion=(
                        f"Mover inodoro {min_front - front_clearance:.2f} m hacia "
                        "el lado donde haya más espacio."
                    ),
                    element_refs=["inodoro"],
                )
            )

    # Lavabo front clearance.
    if lavabo is not None:
        lav_rule = baths.get("lavabo", {})
        min_front = lav_rule.get("min_front_m", 0.70)
        distances_to_room_sides = {
            "south": lavabo["bbox"]["y_min"] - room_bbox["y_min"],
            "north": room_bbox["y_max"] - lavabo["bbox"]["y_max"],
            "west": lavabo["bbox"]["x_min"] - room_bbox["x_min"],
            "east": room_bbox["x_max"] - lavabo["bbox"]["x_max"],
        }
        front_clearance = max(distances_to_room_sides.values())
        if front_clearance < min_front:
            violations.append(
                SkillViolation(
                    severity="error",
                    code="R-008-lavabo-front-clearance",
                    message=(
                        f"Frente del lavabo: {front_clearance:.2f} m libres. "
                        f"Mínimo R-008: {min_front} m."
                    ),
                    value_actual=round(front_clearance, 3),
                    value_required=min_front,
                    unit="m",
                    reference="MIVED R-008 + Neufert",
                    why_matters="Permite agacharse, girar y alcanzar toallas/espejo con holgura.",
                    suggestion="Mover lavabo a una pared con más fondo o reducir otro sanitario.",
                    element_refs=["lavabo"],
                )
            )

    # Inter-fixture clearances (inodoro ↔ ducha, etc.).
    pairs = [
        ("inodoro", "ducha", 0.60, "R-008-toilet-shower"),
        ("inodoro", "lavabo", 0.10, "R-008-toilet-lavabo"),
        ("lavabo", "ducha", 0.20, "R-008-lavabo-shower"),
    ]
    for a_name, b_name, min_m, code in pairs:
        a = by_name.get(a_name)
        b = by_name.get(b_name)
        if a is None or b is None:
            continue
        dist = _bbox_distance_m(a["bbox"], b["bbox"])
        if dist < min_m:
            violations.append(
                SkillViolation(
                    severity="error",
                    code=code,
                    message=(
                        f"Distancia {a_name} ↔ {b_name}: {dist:.2f} m. "
                        f"Mínimo: {min_m} m."
                    ),
                    value_actual=round(dist, 3),
                    value_required=min_m,
                    unit="m",
                    reference="MIVED R-008 + Neufert",
                    why_matters="Separación mínima entre sanitarios para uso simultáneo y limpieza.",
                    suggestion=f"Separar {a_name} y {b_name} al menos {min_m - dist:.2f} m más.",
                    element_refs=[a_name, b_name],
                )
            )

    return violations


def validate_ventilation_ratio(
    room_area_m2: float,
    window_area_m2: float,
    room_kind: str,
    country: str = "RD",
) -> list[SkillViolation]:
    """Check R-022: natural ventilation ≥ 10% of room area."""
    violations: list[SkillViolation] = []
    n = Normativa(country)
    try:
        rule = n.room(room_kind).raw
    except Exception:
        return violations

    required_ratio = rule.get("ventilation_min_ratio") or rule.get(
        "ventilation_ratio"
    )
    if required_ratio is None:
        return violations

    required_area = room_area_m2 * required_ratio
    if window_area_m2 < required_area:
        violations.append(
            SkillViolation(
                severity="error",
                code="R-022-ventilation",
                message=(
                    f"Ventilación natural: {window_area_m2:.2f} m² de ventana "
                    f"en cuarto de {room_area_m2:.2f} m². Mínimo "
                    f"{required_ratio*100:.0f}% = {required_area:.2f} m²."
                ),
                value_actual=round(window_area_m2, 3),
                value_required=round(required_area, 3),
                unit="m2",
                reference="MIVED R-022",
                why_matters=(
                    "R-022 exige área de ventilación ≥ 10% del área del cuarto "
                    "para evitar humedad, hongos y mala calidad del aire."
                ),
                suggestion=(
                    f"Usar ventana de al menos {required_area:.2f} m² "
                    "o agregar una segunda ventana."
                ),
                element_refs=["window", "room"],
            )
        )
    return violations


def validate_door_swing_clearance(
    door_swing_bbox: dict[str, float],
    obstacles: list[dict[str, Any]],
    country: str = "RD",
) -> list[SkillViolation]:
    """Check that the door's swing arc doesn't collide with any furniture.

    Args:
        door_swing_bbox: bbox of the 90° sweep (approximated as rectangle).
        obstacles: [{name, bbox}] of fixtures/walls inside the room.
    """
    violations: list[SkillViolation] = []
    for obs in obstacles:
        if _bbox_overlap(door_swing_bbox, obs["bbox"]):
            violations.append(
                SkillViolation(
                    severity="error",
                    code="NEUFERT-door-swing-collision",
                    message=(
                        f"Arco de puerta choca con '{obs['name']}'. "
                        "La puerta no abre completo."
                    ),
                    reference="Neufert — arco puerta radio = ancho hoja",
                    why_matters=(
                        "Una puerta que no abre 90° reduce circulación y "
                        "fuerza al usuario a forzar el mueble."
                    ),
                    suggestion=(
                        f"Mover '{obs['name']}' al menos 0.50 m o cambiar "
                        "el lado de apertura de la puerta (hand flip)."
                    ),
                    element_refs=["door", obs["name"]],
                )
            )
    return violations


def validate_plan_measurements(
    plan_dict: dict[str, Any],
    country: str = "RD",
) -> dict[str, Any]:
    """Run all relevant measurement validators on a LayoutPlan dict.

    One-stop call: the LLM passes the plan (from propose_bathroom/bedroom)
    and gets back a consolidated, rich violation report.
    """
    all_violations: list[SkillViolation] = []
    bbox = plan_dict.get("bbox", {})
    room_interior = {
        "x_min": bbox.get("x_min", 0) + 0.075,
        "y_min": bbox.get("y_min", 0) + 0.075,
        "x_max": bbox.get("x_max", 0) - 0.075,
        "y_max": bbox.get("y_max", 0) - 0.075,
    }
    room_kind = plan_dict.get("room_kind", "")

    # Bathroom-specific measurement checks.
    if "bathroom" in room_kind:
        fixtures = plan_dict.get("fixtures", [])
        all_violations.extend(
            validate_bathroom_measurements(fixtures, room_interior, country=country)
        )

    # Ventilation ratio.
    total_window_area = 0.0
    for op in plan_dict.get("openings", []):
        if op.get("kind") == "window":
            total_window_area += op.get("width_m", 0) * op.get("height_m", 0)
    room_area = (room_interior["x_max"] - room_interior["x_min"]) * (
        room_interior["y_max"] - room_interior["y_min"]
    )
    # Map plan.room_kind → normativa room kind.
    norm_kind = {
        "bathroom_completo": "bano_completo",
        "bathroom_medio": "bano_medio_toilette",
        "bedroom_principal": "dormitorio_principal",
        "bedroom_secundario": "dormitorio_secundario",
    }.get(room_kind)
    if norm_kind:
        all_violations.extend(
            validate_ventilation_ratio(room_area, total_window_area, norm_kind, country)
        )

    err = sum(1 for v in all_violations if v.severity == "error")
    warn = sum(1 for v in all_violations if v.severity == "warning")
    info = sum(1 for v in all_violations if v.severity == "info")

    return {
        "ok": err == 0,
        "summary": {"errors": err, "warnings": warn, "info": info},
        "violations": [v.to_dict() for v in all_violations],
    }
