"""Binary Space Partitioning (BSP) layout generator.

Distributes a list of rooms inside a single rectangular footprint using a
recursive BSP split. Generates several alternative layouts (variants) by
shuffling priority ties, scoring them and returning the best N.

Why this module exists
----------------------

The per-room helpers in `layout_engine.py` (``plan_bathroom``,
``plan_bedroom``) already handle everything *inside* a room (fixtures,
clearances, doors, R-022 minimum area). They do **not** know how to
*divide* a global footprint into multiple rooms. ChatGPT-generated demos
have put 6 rooms inside a single 4.6 x 11.65 m duplex apartment; the goal
of this module is to reproduce that distribution deterministically in
Python so the LLM can reason about variants instead of guessing
coordinates.

Strategy
--------

1.  Sort the requested rooms by priority (1 = highest), then by min area
    descending. Place big/important rooms first.
2.  Recursively split the bbox: at each node, pick the longer dimension,
    split the room list in two area-balanced groups (preserving order so
    higher-priority rooms stay closer to the entry side / facade), and
    compute the split position so the two sub-bboxes have areas matching
    the two groups.
3.  Validate every leaf bbox against R-022 min areas + min short side.
4.  Score: 30 pts compliance, 30 pts aspect ratio, 20 pts facade
    satisfaction, 20 pts area efficiency vs typical area.
5.  ``plan_house`` runs ``n_variants`` independent attempts (different
    tie-break orderings + axis preferences) and returns the top scored
    plans.

Output is JSON-serializable for both Revit batch commands and a future
NextJS canvas renderer (we expose ``id``, ``room_kind``, ``bbox_m`` and
``centroid`` per room).

Pure Python — no Revit dependency. Lints clean and runs in CI offline.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from djp_mcp.layout_engine import (
    Bbox2D,
    LayoutPlan,
    OpeningSpec,
    Point2D,
    Violation,
    WallSpec,
    plan_bathroom,
    plan_bedroom,
)
from djp_mcp.normativas import Normativa, NormativaError

Side = Literal["north", "south", "east", "west"]
Axis = Literal["x", "y"]


# ─────────────────────────────────────────────────────────────────────────
# Public dataclasses
# ─────────────────────────────────────────────────────────────────────────


@dataclass
class RoomRequest:
    """A room the architect wants placed inside a footprint.

    Attributes:
        name: User-facing label, e.g. ``"Dormitorio 1"``. Goes to RoomTag.
        kind: Normativa key, e.g. ``"dormitorio_principal"`` or
            ``"bano_completo"``. Looked up via ``Normativa(country).room(...)``.
        min_area_m2: Optional override; if 0 we fall back to the
            ``min_area_m2`` from the normativa.
        min_short_side_m: Optional override; if 0 we fall back to the
            ``min_short_side_m`` from the normativa. Useful when the user
            knowingly relaxes the rule (e.g. accepting an apartment-style
            sala with 2.4 m short side instead of the 3.0 m RD default).
        preferred_aspect_ratio: Long-side / short-side target. 1.0 = square.
            Used only for scoring, not for hard rejection.
        priority: 1 = highest. Higher-priority rooms are placed first and
            tend to land on the facade side.
        needs_facade: True if the room must touch one of the footprint's
            outer walls (e.g. bedrooms, sala). False for interior rooms
            (closets, baños interiores).
    """

    name: str
    kind: str
    min_area_m2: float = 0.0
    min_short_side_m: float = 0.0
    preferred_aspect_ratio: float = 1.5
    priority: int = 5
    needs_facade: bool = True

    def resolved_min_area(self, normativa: Normativa) -> float:
        """Return ``min_area_m2`` falling back to normativa if the user gave 0."""
        if self.min_area_m2 and self.min_area_m2 > 0:
            return float(self.min_area_m2)
        try:
            return float(normativa.room(self.kind).min_area_m2)
        except (NormativaError, AttributeError):
            return 0.0

    def resolved_min_short_side(self, normativa: Normativa) -> float:
        """Return min short side, preferring the user override if given."""
        if self.min_short_side_m and self.min_short_side_m > 0:
            return float(self.min_short_side_m)
        try:
            return float(normativa.room(self.kind).min_short_side_m)
        except (NormativaError, AttributeError):
            return 0.0


@dataclass
class BspNode:
    """A leaf of the BSP tree: one room placed in one bbox.

    Used as the intermediate output of ``partition_footprint`` before we
    expand each leaf into a full ``LayoutPlan`` via the room-specific
    planners.

    Attributes:
        room_id: Stable identifier ``r0`` … ``rN`` (used by NextJS canvas).
        request: Original ``RoomRequest`` from the caller.
        bbox: Sub-rectangle inside the footprint, in metres.
        violations: Issues detected at split time (sub-min area, short
            side, missing facade). The room planner may add more later.
    """

    room_id: str
    request: RoomRequest
    bbox: Bbox2D
    violations: list[Violation] = field(default_factory=list)

    @property
    def centroid(self) -> Point2D:
        return self.bbox.center

    def to_dict(self) -> dict[str, Any]:
        return {
            "room_id": self.room_id,
            "name": self.request.name,
            "room_kind": self.request.kind,
            "bbox_m": asdict(self.bbox),
            "centroid": asdict(self.centroid),
            "needs_facade": self.request.needs_facade,
            "priority": self.request.priority,
            "violations": [asdict(v) for v in self.violations],
        }


@dataclass
class HousePlan:
    """A full house layout: footprint + per-room ``LayoutPlan``s + score.

    Serializable for both Revit batch commands and NextJS canvas. The
    ``rooms_summary`` list is the lightweight representation a UI can
    render directly without descending into walls/openings.
    """

    country: str
    footprint: Bbox2D
    leaves: list[BspNode]
    rooms: list[LayoutPlan]
    perimeter_walls: list[WallSpec]
    partition_walls: list[WallSpec]
    openings: list[OpeningSpec]
    score: int = 0
    notes: list[str] = field(default_factory=list)
    violations: list[Violation] = field(default_factory=list)
    variant_seed: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "country": self.country,
            "footprint": asdict(self.footprint),
            "score": self.score,
            "variant_seed": self.variant_seed,
            "rooms_summary": [leaf.to_dict() for leaf in self.leaves],
            "rooms": [room.to_dict() for room in self.rooms],
            "perimeter_walls": [asdict(w) for w in self.perimeter_walls],
            "partition_walls": [asdict(w) for w in self.partition_walls],
            "openings": [asdict(o) for o in self.openings],
            "violations": [asdict(v) for v in self.violations],
            "notes": list(self.notes),
        }


# ─────────────────────────────────────────────────────────────────────────
# BSP partitioning
# ─────────────────────────────────────────────────────────────────────────


_ZONE_TO_ENTRY_DISTANCE = {
    "social": 0,        # Living rooms — closest to entry (south by convention).
    "servicio": 1,      # Kitchen/laundry — buffer between social and private.
    "circulacion": 2,   # Hallways — middle.
    "privada": 3,       # Bedrooms/baths — farthest from entry.
}


def _zone_priority(req: RoomRequest, normativa: Normativa) -> int:
    """Lower number = nearer to entry side. social=0, …, privada=3."""
    zone = normativa.zone_of(req.kind) or "privada"
    return _ZONE_TO_ENTRY_DISTANCE.get(zone, 2)


def _sort_rooms(
    rooms: list[RoomRequest], normativa: Normativa, *, rng: random.Random | None = None
) -> list[RoomRequest]:
    """Sort by zoning (social→privada), then priority, then min area desc.

    The zone key forces social rooms to be placed first (they end up in the
    BSP half closest to the entry), and private rooms last (far from entry).
    Within the same zone, normal priority + area rules apply.
    """
    rng = rng or random.Random(0)

    def key(r: RoomRequest) -> tuple[int, int, float, float]:
        return (
            _zone_priority(r, normativa),       # 1) zone band
            r.priority,                          # 2) explicit priority
            -r.resolved_min_area(normativa),     # 3) larger first within tier
            rng.random(),                        # 4) random tiebreaker
        )

    return sorted(rooms, key=key)


def _split_groups_by_area(
    rooms: list[RoomRequest], normativa: Normativa
) -> tuple[list[RoomRequest], list[RoomRequest]]:
    """Split a sorted room list into two area-balanced groups.

    Heuristic — we prefer the cut that:

    1. Puts no more than one room with strict short-side constraints
       (≥ 2.7 m) on each side. Strict-short-side rooms tend to need their
       own full-width slice, so isolating them improves later splits.
    2. Otherwise, balances total area as evenly as possible while
       preserving room order (so higher-priority rooms stay together).
    """
    if len(rooms) <= 1:
        return rooms, []
    if len(rooms) == 2:
        return [rooms[0]], [rooms[1]]

    total_area = sum(r.resolved_min_area(normativa) or 1.0 for r in rooms)
    target = total_area / 2.0

    # Try every possible split point along the order; score = how close to
    # target + penalty if both halves contain strict short-side rooms.
    best_split = 1
    best_cost = float("inf")
    for split in range(1, len(rooms)):
        left = rooms[:split]
        right = rooms[split:]
        area_left = sum(r.resolved_min_area(normativa) or 1.0 for r in left)
        balance_cost = abs(area_left - target)

        strict_left = sum(
            1 for r in left if r.resolved_min_short_side(normativa) >= 2.7
        )
        strict_right = sum(
            1 for r in right if r.resolved_min_short_side(normativa) >= 2.7
        )
        # If both sides have strict-short-side rooms, that's harder.
        # Penalty scales with how many we'd have to fit in each half.
        penalty = 0.0
        if strict_left > 1 and strict_right > 1:
            penalty = (strict_left + strict_right) * total_area * 0.25

        cost = balance_cost + penalty
        if cost < best_cost:
            best_cost = cost
            best_split = split

    return rooms[:best_split], rooms[best_split:]


def _choose_split_axis(
    bbox: Bbox2D,
    rooms: list[RoomRequest],
    normativa: Normativa,
    *,
    prefer: Axis | None = None,
) -> Axis:
    """Split along the dimension that best preserves min_short_side constraints.

    If splitting along X (vertical cut) would force the resulting rooms to
    have a width less than the strictest ``min_short_side_m`` in the group,
    prefer Y (horizontal cut) instead. We "split the long axis" by default
    but never at the cost of violating R-022 short-side rules.
    """
    n_rooms = max(1, len(rooms))
    max_short_x = max(
        (r.resolved_min_short_side(normativa) for r in rooms), default=0.0
    )

    # If we cut along X, both children share the same height (depth) and
    # widths sum to bbox.width; the smaller child's width is roughly
    # bbox.width * (1/n_rooms). Use that as a heuristic check.
    avg_width_after_x_cut = bbox.width / n_rooms
    avg_depth_after_y_cut = bbox.depth / n_rooms

    x_ok = avg_width_after_x_cut + 1e-6 >= max_short_x
    y_ok = avg_depth_after_y_cut + 1e-6 >= max_short_x

    # Prefer the longer dimension when both axes are OK.
    if x_ok and y_ok:
        if abs(bbox.width - bbox.depth) < 1e-6 and prefer is not None:
            return prefer
        return "x" if bbox.width >= bbox.depth else "y"
    if x_ok and not y_ok:
        return "x"
    if y_ok and not x_ok:
        return "y"
    # Neither axis satisfies short side — pick the longer one anyway and
    # let the leaf carry the violation.
    if abs(bbox.width - bbox.depth) < 1e-6 and prefer is not None:
        return prefer
    return "x" if bbox.width >= bbox.depth else "y"


def _split_bbox(
    bbox: Bbox2D, axis: Axis, ratio_first: float
) -> tuple[Bbox2D, Bbox2D]:
    """Cut ``bbox`` along ``axis`` so the first piece has ``ratio_first`` of the area.

    ``ratio_first`` is clamped to ``[0.05, 0.95]`` so neither side is degenerate.
    """
    ratio_first = max(0.05, min(0.95, ratio_first))
    if axis == "x":
        x_split = bbox.x_min + bbox.width * ratio_first
        return (
            Bbox2D(bbox.x_min, bbox.y_min, x_split, bbox.y_max),
            Bbox2D(x_split, bbox.y_min, bbox.x_max, bbox.y_max),
        )
    y_split = bbox.y_min + bbox.depth * ratio_first
    return (
        Bbox2D(bbox.x_min, bbox.y_min, bbox.x_max, y_split),
        Bbox2D(bbox.x_min, y_split, bbox.x_max, bbox.y_max),
    )


def _validate_leaf(node: BspNode, normativa: Normativa) -> None:
    """Append violations to ``node`` for sub-min area / short side."""
    req = node.request
    bbox = node.bbox
    min_area = req.resolved_min_area(normativa)
    if min_area > 0 and bbox.area + 1e-6 < min_area:
        node.violations.append(
            Violation(
                severity="error",
                code="R-022-min-area",
                message=(
                    f"Room {req.name!r} ({req.kind}) area {bbox.area:.2f} m² "
                    f"< min {min_area:.2f} m²."
                ),
            )
        )
    short_side = min(bbox.width, bbox.depth)
    min_short = req.resolved_min_short_side(normativa)
    if min_short > 0 and short_side + 1e-6 < min_short:
        node.violations.append(
            Violation(
                severity="error",
                code="R-022-short-side",
                message=(
                    f"Room {req.name!r} short side {short_side:.2f} m "
                    f"< min {min_short:.2f} m."
                ),
            )
        )


def partition_footprint(
    bbox: Bbox2D,
    rooms: list[RoomRequest],
    *,
    country: str = "RD",
    seed: int = 0,
) -> list[BspNode]:
    """Split ``bbox`` into one sub-bbox per room using BSP.

    Returns a list of ``BspNode`` (one per room, in placement order).
    Each leaf carries any R-022 violations its bbox triggers; the caller
    decides whether to discard / rescore the variant.

    The algorithm is *deterministic* given the same ``seed`` — the only
    randomness is the priority tie-break (so multiple variants come from
    different seeds, not from coordinate noise).
    """
    if not rooms:
        return []
    normativa = Normativa(country)
    rng = random.Random(seed)
    sorted_rooms = _sort_rooms(rooms, normativa, rng=rng)

    leaves: list[BspNode] = []
    counter = {"i": 0}

    def _new_id() -> str:
        rid = f"r{counter['i']}"
        counter["i"] += 1
        return rid

    def _recurse(sub_bbox: Bbox2D, sub_rooms: list[RoomRequest]) -> None:
        if not sub_rooms:
            return
        if len(sub_rooms) == 1:
            req = sub_rooms[0]
            node = BspNode(room_id=_new_id(), request=req, bbox=sub_bbox)
            _validate_leaf(node, normativa)
            leaves.append(node)
            return

        group_a, group_b = _split_groups_by_area(sub_rooms, normativa)
        area_a = sum(r.resolved_min_area(normativa) or 1.0 for r in group_a)
        area_b = sum(r.resolved_min_area(normativa) or 1.0 for r in group_b)
        total = area_a + area_b if (area_a + area_b) > 0 else 1.0
        ratio = area_a / total

        axis = _choose_split_axis(
            sub_bbox,
            sub_rooms,
            normativa,
            prefer="x" if seed % 2 == 0 else "y",
        )
        bbox_a, bbox_b = _split_bbox(sub_bbox, axis, ratio)
        _recurse(bbox_a, group_a)
        _recurse(bbox_b, group_b)

    _recurse(bbox, sorted_rooms)
    # Re-sort leaves by original room order so callers can match by name.
    name_order = {r.name: i for i, r in enumerate(rooms)}
    leaves.sort(key=lambda lf: name_order.get(lf.request.name, 999))
    return leaves


# ─────────────────────────────────────────────────────────────────────────
# Scoring
# ─────────────────────────────────────────────────────────────────────────


def _facade_sides(leaf: BspNode, footprint: Bbox2D, eps: float = 1e-3) -> set[Side]:
    sides: set[Side] = set()
    if abs(leaf.bbox.x_min - footprint.x_min) < eps:
        sides.add("west")
    if abs(leaf.bbox.x_max - footprint.x_max) < eps:
        sides.add("east")
    if abs(leaf.bbox.y_min - footprint.y_min) < eps:
        sides.add("south")
    if abs(leaf.bbox.y_max - footprint.y_max) < eps:
        sides.add("north")
    return sides


def _aspect_ratio(bbox: Bbox2D) -> float:
    long_side = max(bbox.width, bbox.depth)
    short_side = min(bbox.width, bbox.depth)
    if short_side <= 0:
        return float("inf")
    return long_side / short_side


def _score_house(leaves: list[BspNode], footprint: Bbox2D, normativa: Normativa) -> int:
    """Heuristic 0-100 — ``compliance + aspect + facade + efficiency``."""
    if not leaves:
        return 0

    # 30 pts compliance: -10 per error, -3 per warning.
    compliance = 30
    for leaf in leaves:
        for v in leaf.violations:
            if v.severity == "error":
                compliance -= 10
            elif v.severity == "warning":
                compliance -= 3
    compliance = max(0, compliance)

    # 30 pts aspect — average closeness to preferred ratio, capped at 3.0.
    aspect_pts = 0.0
    for leaf in leaves:
        actual = _aspect_ratio(leaf.bbox)
        target = max(1.0, leaf.request.preferred_aspect_ratio)
        # 1.0 means perfect; >3.0 means awful.
        delta = abs(actual - target)
        aspect_pts += max(0.0, 1.0 - delta / 2.0)
    aspect = round(30 * aspect_pts / len(leaves))
    aspect = max(0, min(30, aspect))

    # 20 pts facade satisfaction.
    facade_hits = 0
    facade_required = 0
    for leaf in leaves:
        if leaf.request.needs_facade:
            facade_required += 1
            if _facade_sides(leaf, footprint):
                facade_hits += 1
    facade = (
        round(20 * facade_hits / facade_required) if facade_required else 20
    )

    # 20 pts area efficiency — leaves close to typical_area_m2 score full;
    # leaves far above 2x typical waste space.
    eff_pts = 0.0
    for leaf in leaves:
        try:
            typical = float(normativa.room(leaf.request.kind).typical_area_m2)
        except (NormativaError, AttributeError):
            typical = leaf.request.resolved_min_area(normativa) or leaf.bbox.area
        if typical <= 0:
            eff_pts += 1.0
            continue
        ratio = leaf.bbox.area / typical
        # 1.0 → 1.0; 0.5 or 2.0 → 0.5; 0.0 or >=3.0 → 0.0
        eff_pts += max(0.0, 1.0 - abs(math.log(max(ratio, 1e-3))) / math.log(3))
    efficiency = round(20 * eff_pts / len(leaves))
    efficiency = max(0, min(20, efficiency))

    return min(100, compliance + aspect + facade + efficiency)


# ─────────────────────────────────────────────────────────────────────────
# Per-room expansion + house assembly
# ─────────────────────────────────────────────────────────────────────────


def _expand_leaf_to_layout(
    leaf: BspNode,
    *,
    country: str,
    entry_side: Side,
) -> LayoutPlan:
    """Promote a leaf bbox to a full ``LayoutPlan`` using the existing planners."""
    kind = leaf.request.kind
    bbox = leaf.bbox
    if kind in ("bano_completo", "bathroom_completo"):
        return plan_bathroom(
            bbox, entry_side=entry_side, country=country, variant="completo"
        )
    if kind in ("bano_medio_toilette", "bathroom_medio"):
        return plan_bathroom(
            bbox, entry_side=entry_side, country=country, variant="medio"
        )
    if kind in ("dormitorio_principal", "bedroom_principal"):
        return plan_bedroom(
            bbox, entry_side=entry_side, country=country, is_principal=True
        )
    if kind in ("dormitorio_secundario", "bedroom_secundario"):
        return plan_bedroom(
            bbox, entry_side=entry_side, country=country, is_principal=False
        )
    # Generic room — perimeter walls only, no fixtures. Used for sala,
    # comedor, cocina until we write specialized planners.
    plan = LayoutPlan(room_kind=kind, country=country, bbox=bbox)
    plan.perimeter_walls = _generic_perimeter(bbox)
    plan.notes.append(
        f"Generic placeholder for {kind!r} — perimeter only, no fixtures yet."
    )
    return plan


def _generic_perimeter(bbox: Bbox2D, thickness_cm: float = 15.0) -> list[WallSpec]:
    return [
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_min),
            end=Point2D(bbox.x_max, bbox.y_min),
            thickness_cm=thickness_cm,
            wall_type="15CM",
            role="perimeter_south",
        ),
        WallSpec(
            start=Point2D(bbox.x_max, bbox.y_min),
            end=Point2D(bbox.x_max, bbox.y_max),
            thickness_cm=thickness_cm,
            wall_type="15CM",
            role="perimeter_east",
        ),
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_max),
            end=Point2D(bbox.x_max, bbox.y_max),
            thickness_cm=thickness_cm,
            wall_type="15CM",
            role="perimeter_north",
        ),
        WallSpec(
            start=Point2D(bbox.x_min, bbox.y_min),
            end=Point2D(bbox.x_min, bbox.y_max),
            thickness_cm=thickness_cm,
            wall_type="15CM",
            role="perimeter_west",
        ),
    ]


def _entry_side_for_leaf(leaf: BspNode, footprint: Bbox2D) -> Side:
    """Heuristic: door faces the central pasillo (interior side, not facade).

    If a leaf has at least one interior face (not on the footprint edge),
    we put the door on the longer of those interior faces. If all faces
    are facade, we pick the south face by default (same as the per-room
    helpers' default).
    """
    facade = _facade_sides(leaf, footprint)
    interior_sides: list[Side] = [
        s for s in ("south", "east", "north", "west") if s not in facade
    ]
    if not interior_sides:
        return "south"
    # Pick the longest interior wall.
    side_lengths: dict[Side, float] = {
        "south": leaf.bbox.width,
        "north": leaf.bbox.width,
        "east": leaf.bbox.depth,
        "west": leaf.bbox.depth,
    }
    interior_sides.sort(key=lambda s: side_lengths[s], reverse=True)
    return interior_sides[0]


def _house_perimeter(footprint: Bbox2D) -> list[WallSpec]:
    return _generic_perimeter(footprint)


def _internal_partitions(
    leaves: list[BspNode], footprint: Bbox2D
) -> list[WallSpec]:
    """Walls between adjacent leaves — one ``WallSpec`` per shared edge.

    We dedupe by hashing the segment so a wall shared between rooms A and
    B isn't emitted twice.
    """
    seen: set[tuple[float, float, float, float]] = set()
    walls: list[WallSpec] = []
    eps = 1e-3
    for leaf in leaves:
        bbox = leaf.bbox
        # Each interior face becomes a partition.
        edges: list[tuple[Side, Point2D, Point2D]] = [
            ("south", Point2D(bbox.x_min, bbox.y_min), Point2D(bbox.x_max, bbox.y_min)),
            ("north", Point2D(bbox.x_min, bbox.y_max), Point2D(bbox.x_max, bbox.y_max)),
            ("west", Point2D(bbox.x_min, bbox.y_min), Point2D(bbox.x_min, bbox.y_max)),
            ("east", Point2D(bbox.x_max, bbox.y_min), Point2D(bbox.x_max, bbox.y_max)),
        ]
        facade = _facade_sides(leaf, footprint, eps=eps)
        for side, p0, p1 in edges:
            if side in facade:
                continue
            key = (
                round(min(p0.x, p1.x), 3),
                round(min(p0.y, p1.y), 3),
                round(max(p0.x, p1.x), 3),
                round(max(p0.y, p1.y), 3),
            )
            if key in seen:
                continue
            seen.add(key)
            walls.append(
                WallSpec(
                    start=p0,
                    end=p1,
                    thickness_cm=10.0,
                    wall_type="Partición con capa de yeso",
                    role=f"partition_{leaf.room_id}_{side}",
                )
            )
    return walls


def _house_openings(
    leaves: list[BspNode], footprint: Bbox2D, normativa: Normativa
) -> list[OpeningSpec]:
    """Entry door + per-room interior door + per-facade-room window.

    Heuristic:
    - Entry door: south face of the footprint, centred.
    - Per-room door: facing the central pasillo (longest interior face).
    - Window: only if needs_facade — placed on the leaf's facade side
      (preferring north/east for RD bioclim).
    """
    openings: list[OpeningSpec] = []
    try:
        entry_door_w = float(
            normativa.door("entrada_principal_vivienda").typical_width_m
        )
    except NormativaError:
        entry_door_w = 0.90

    openings.append(
        OpeningSpec(
            kind="door",
            host_wall_role="house_perimeter_south",
            offset_from_wall_start_m=footprint.width / 2.0,
            width_m=entry_door_w,
            height_m=2.10,
            sill_height_m=None,
            opens="inward",
            flip_facing=False,
            type_hint="90 x 210 cm",
            why_here="Entrada principal centrada en fachada sur.",
        )
    )

    bioclim_pref = {"north": 0, "east": 1, "south": 2, "west": 3}
    for leaf in leaves:
        # Per-room interior door.
        entry_side = _entry_side_for_leaf(leaf, footprint)
        try:
            door_use = (
                "bano_no_accesible"
                if "bano" in leaf.request.kind
                else leaf.request.kind
                if leaf.request.kind in {"dormitorio_principal", "dormitorio_secundario", "cocina"}
                else "dormitorio_secundario"
            )
            door_w = float(normativa.door(door_use).typical_width_m)
            opens = normativa.door(door_use).opens
        except NormativaError:
            door_w = 0.80
            opens = "inward"

        is_horizontal = entry_side in ("south", "north")
        wall_len = leaf.bbox.width if is_horizontal else leaf.bbox.depth
        offset = max(0.15 + door_w / 2, min(wall_len - 0.15 - door_w / 2, wall_len / 2))
        openings.append(
            OpeningSpec(
                kind="door",
                host_wall_role=f"{leaf.room_id}_perimeter_{entry_side}",
                offset_from_wall_start_m=offset,
                width_m=door_w,
                height_m=2.10,
                sill_height_m=None,
                opens=opens if opens in ("inward", "outward") else "inward",
                flip_facing=False,
                type_hint=f"{int(door_w * 100)} x 210 cm",
                why_here=(
                    f"Puerta de '{leaf.request.name}' hacia pasillo central "
                    f"({entry_side}, lado más corto)."
                ),
            )
        )

        # Window — only if needs_facade and there is a facade side.
        if not leaf.request.needs_facade:
            continue
        facade = sorted(_facade_sides(leaf, footprint), key=lambda s: bioclim_pref.get(s, 99))
        if not facade:
            continue
        win_side = facade[0]
        is_horizontal_win = win_side in ("south", "north")
        wall_len_w = leaf.bbox.width if is_horizontal_win else leaf.bbox.depth
        openings.append(
            OpeningSpec(
                kind="window",
                host_wall_role=f"{leaf.room_id}_perimeter_{win_side}",
                offset_from_wall_start_m=wall_len_w / 2.0,
                width_m=1.20,
                height_m=1.40,
                sill_height_m=1.00,
                opens="outward",
                flip_facing=False,
                type_hint="120 x 140 cm",
                why_here=(
                    f"Ventana en fachada {win_side} de '{leaf.request.name}' "
                    "(preferencia bioclim N/E sobre S/W)."
                ),
            )
        )
    return openings


# ─────────────────────────────────────────────────────────────────────────
# Top-level API
# ─────────────────────────────────────────────────────────────────────────


def plan_house(
    footprint: Bbox2D,
    program: list[RoomRequest],
    *,
    country: str = "RD",
    n_variants: int = 3,
) -> list[HousePlan]:
    """Generate ``n_variants`` candidate layouts for ``footprint`` + ``program``.

    Returns plans sorted by score descending. Always returns at least one
    plan (even if all variants have violations); the caller is responsible
    for inspecting ``score`` / ``violations``.
    """
    if n_variants <= 0:
        raise ValueError("n_variants must be >= 1")
    if not program:
        raise ValueError("program must contain at least one RoomRequest")

    normativa = Normativa(country)

    # Generate ``max(8, n_variants*3)`` candidates with different seeds so
    # priority ties + axis preferences vary. We then keep the top N by score.
    pool: list[HousePlan] = []
    n_seeds = max(8, n_variants * 3)
    for seed in range(n_seeds):
        leaves = partition_footprint(footprint, program, country=country, seed=seed)
        if not leaves:
            continue
        rooms_layouts: list[LayoutPlan] = []
        for leaf in leaves:
            entry = _entry_side_for_leaf(leaf, footprint)
            try:
                room_plan = _expand_leaf_to_layout(
                    leaf, country=country, entry_side=entry
                )
            except Exception as exc:
                # Surface as a violation on the leaf instead of raising.
                leaf.violations.append(
                    Violation(
                        severity="error",
                        code="planner-error",
                        message=f"{type(exc).__name__}: {exc}",
                    )
                )
                room_plan = LayoutPlan(
                    room_kind=leaf.request.kind, country=country, bbox=leaf.bbox
                )
                room_plan.perimeter_walls = _generic_perimeter(leaf.bbox)
            rooms_layouts.append(room_plan)

        score = _score_house(leaves, footprint, normativa)
        violations: list[Violation] = []
        for leaf in leaves:
            violations.extend(leaf.violations)
        for rp in rooms_layouts:
            violations.extend(rp.violations)

        plan = HousePlan(
            country=country,
            footprint=footprint,
            leaves=leaves,
            rooms=rooms_layouts,
            perimeter_walls=_house_perimeter(footprint),
            partition_walls=_internal_partitions(leaves, footprint),
            openings=_house_openings(leaves, footprint, normativa),
            score=score,
            notes=[
                f"BSP variant seed={seed}, rooms={len(leaves)}.",
            ],
            violations=violations,
            variant_seed=seed,
        )
        pool.append(plan)

    # Dedupe by signature (rounded bbox tuples) so identical seeds collapse.
    unique: dict[tuple[tuple[float, float, float, float], ...], HousePlan] = {}
    for hp in pool:
        sig = tuple(
            (
                round(leaf.bbox.x_min, 3),
                round(leaf.bbox.y_min, 3),
                round(leaf.bbox.x_max, 3),
                round(leaf.bbox.y_max, 3),
            )
            for leaf in hp.leaves
        )
        if sig not in unique or unique[sig].score < hp.score:
            unique[sig] = hp

    ranked = sorted(unique.values(), key=lambda p: p.score, reverse=True)
    return ranked[:n_variants]
