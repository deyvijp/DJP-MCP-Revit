"""Tests for the BSP layout generator (`djp_mcp.bsp_layout`).

The BSP module distributes rooms inside a single footprint and must:
- Honour R-022 minimum areas when the footprint is large enough.
- Mark the plan with violations when the footprint is impossible.
- Produce JSON-serializable output (HousePlan.to_dict).

These tests run offline (no Revit, no network).
"""

from __future__ import annotations

import json

import pytest

from djp_mcp.bsp_layout import (
    HousePlan,
    RoomRequest,
    partition_footprint,
    plan_house,
)
from djp_mcp.layout_engine import Bbox2D

# ─────────────────────────────────────────────────────────────────────────
# 1. Two rooms split correctly
# ─────────────────────────────────────────────────────────────────────────


def test_two_rooms_split_correctly() -> None:
    """4 x 8 m footprint with 2 secondary bedrooms (9 m² each) — expect both ≥9 m²."""
    bbox = Bbox2D(0, 0, 4, 8)
    program = [
        RoomRequest(
            name="Dorm A",
            kind="dormitorio_secundario",
            preferred_aspect_ratio=1.5,
            priority=1,
            needs_facade=True,
        ),
        RoomRequest(
            name="Dorm B",
            kind="dormitorio_secundario",
            preferred_aspect_ratio=1.5,
            priority=1,
            needs_facade=True,
        ),
    ]
    leaves = partition_footprint(bbox, program, country="RD", seed=0)
    assert len(leaves) == 2

    for leaf in leaves:
        assert leaf.bbox.area >= 9.0 - 1e-6, (
            f"{leaf.request.name} area={leaf.bbox.area:.2f} m², expected ≥9"
        )
        # Each leaf should not have a min-area violation.
        codes = {v.code for v in leaf.violations}
        assert "R-022-min-area" not in codes

    # Sub-bboxes should tile the footprint without overlap and without gap.
    total_area = sum(leaf.bbox.area for leaf in leaves)
    assert total_area == pytest.approx(bbox.area, abs=1e-6)


# ─────────────────────────────────────────────────────────────────────────
# 2. ChatGPT replication — 4.6 x 11.65 m duplex apartment
# ─────────────────────────────────────────────────────────────────────────


def test_chatgpt_replication() -> None:
    """ChatGPT's 6-room program in 4.6 x 11.65 m — every room must meet R-022.

    The footprint is narrow (4.6 m), so we pass apartment-style short-side
    overrides where the RD default would be impossible (sala ≥3.0 m, comedor
    ≥2.7 m). The user explicitly accepts 2.3 m and 2.4 m respectively for
    this duplex layout.
    """
    bbox = Bbox2D(0, 0, 4.6, 11.65)
    program = [
        RoomRequest(
            name="Dormitorio Principal",
            kind="dormitorio_principal",
            min_area_m2=11.0,
            min_short_side_m=2.6,
            priority=1,
            needs_facade=True,
        ),
        RoomRequest(
            name="Sala",
            kind="sala_estar",
            min_area_m2=10.0,
            min_short_side_m=2.3,  # apartment-style override
            priority=2,
            needs_facade=True,
        ),
        RoomRequest(
            name="Dormitorio 2",
            kind="dormitorio_secundario",
            min_area_m2=9.0,
            min_short_side_m=2.4,
            priority=2,
            needs_facade=True,
        ),
        RoomRequest(
            name="Cocina",
            kind="cocina",
            min_area_m2=8.0,
            min_short_side_m=1.5,
            priority=3,
            needs_facade=False,
        ),
        RoomRequest(
            name="Comedor",
            kind="comedor",
            min_area_m2=8.0,
            min_short_side_m=2.4,  # apartment-style override
            priority=3,
            needs_facade=False,
        ),
        RoomRequest(
            name="Baño",
            kind="bano_completo",
            min_area_m2=3.0,
            min_short_side_m=1.2,
            priority=4,
            needs_facade=False,
        ),
    ]
    plans = plan_house(bbox, program, country="RD", n_variants=3)
    assert plans, "plan_house should return at least one variant"
    assert len(plans) <= 3

    best = plans[0]
    assert isinstance(best, HousePlan)
    assert len(best.leaves) == 6

    # The BSP itself should not produce sub-min leaves under the user's
    # explicit overrides; check leaf-level violations (the BSP's job).
    leaf_violations = [
        v
        for leaf in best.leaves
        for v in leaf.violations
        if v.code in ("R-022-min-area", "R-022-short-side")
    ]
    assert not leaf_violations, (
        f"Best variant has leaf R-022 violations: "
        f"{[v.message for v in leaf_violations]}"
    )

    # Every leaf should meet its declared min area + min short side.
    for leaf in best.leaves:
        assert leaf.bbox.area + 1e-6 >= leaf.request.min_area_m2, (
            f"{leaf.request.name} area={leaf.bbox.area:.2f} m² "
            f"< requested {leaf.request.min_area_m2} m²"
        )
        short = min(leaf.bbox.width, leaf.bbox.depth)
        assert short + 1e-6 >= leaf.request.min_short_side_m, (
            f"{leaf.request.name} short side {short:.2f} m "
            f"< requested {leaf.request.min_short_side_m} m"
        )

    # Plans should be sorted by score desc.
    scores = [p.score for p in plans]
    assert scores == sorted(scores, reverse=True)


# ─────────────────────────────────────────────────────────────────────────
# 3. Violations returned when footprint is too small
# ─────────────────────────────────────────────────────────────────────────


def test_violations_returned_when_too_small() -> None:
    """3 x 3 m footprint (9 m²) with 4 dorms — should mark violations, not crash."""
    bbox = Bbox2D(0, 0, 3, 3)
    program = [
        RoomRequest(
            name=f"Dorm {i}",
            kind="dormitorio_secundario",
            priority=1,
            needs_facade=True,
        )
        for i in range(4)
    ]
    plans = plan_house(bbox, program, country="RD", n_variants=2)
    assert plans, "plan_house should still return a plan even when impossible"

    for plan in plans:
        # All four rooms got placed (we don't drop rooms silently)…
        assert len(plan.leaves) == 4
        # …and at least one leaf should carry an R-022 violation.
        all_violations = [v for leaf in plan.leaves for v in leaf.violations]
        assert any(
            v.code in ("R-022-min-area", "R-022-short-side") for v in all_violations
        ), "Expected at least one R-022 violation in this impossible layout."

    # Score should reflect the failures (well under 100).
    assert plans[0].score < 80


# ─────────────────────────────────────────────────────────────────────────
# Extra: JSON round-trip for the canvas / Revit batch consumer.
# ─────────────────────────────────────────────────────────────────────────


def test_house_plan_is_json_serializable() -> None:
    bbox = Bbox2D(0, 0, 4, 8)
    program = [
        RoomRequest(
            name="Dorm A", kind="dormitorio_secundario", priority=1, needs_facade=True
        ),
        RoomRequest(
            name="Dorm B", kind="dormitorio_secundario", priority=1, needs_facade=True
        ),
    ]
    plans = plan_house(bbox, program, country="RD", n_variants=1)
    payload = json.dumps([p.to_dict() for p in plans])
    assert "rooms_summary" in payload
    assert "bbox_m" in payload
    assert "centroid" in payload
