from __future__ import annotations

from pathlib import Path

import pytest

from djp_mcp.ifc_builder import BuildResult, PlanSpec, build_plan
from djp_mcp.ifc_tools import extract_boq


def test_plan_spec_rejects_non_positive_dimensions() -> None:
    with pytest.raises(ValueError, match="length and width"):
        PlanSpec(length_m=0, width_m=5)
    with pytest.raises(ValueError, match="height"):
        PlanSpec(length_m=5, width_m=4, height_m=0)
    with pytest.raises(ValueError, match="thickness"):
        PlanSpec(length_m=5, width_m=4, thickness_m=-0.1)
    with pytest.raises(ValueError, match="door_count"):
        PlanSpec(length_m=5, width_m=4, door_count=-1)


def test_build_plan_writes_valid_ifc(tmp_path: Path) -> None:
    out = tmp_path / "plan.ifc"
    result = build_plan(PlanSpec(length_m=5, width_m=4), out)

    assert isinstance(result, BuildResult)
    assert result.ok is True
    assert result.backend == "ifc"
    assert Path(result.file) == out
    assert result.size_bytes > 1000
    assert result.level == "Planta Baja"
    assert len(result.element_uids["walls"]) == 4
    assert result.summary == {"IfcWall": 4, "IfcSlab": 1, "IfcDoor": 1, "IfcWindow": 2}


def test_round_trip_rectangle_5x4(tmp_path: Path) -> None:
    """Create a 5x4 plan → reopen the IFC → assert BOQ matches the spec."""
    out = tmp_path / "rect_5x4.ifc"
    build_plan(PlanSpec(length_m=5, width_m=4, height_m=3, door_count=1, window_count=2), out)

    boq = extract_boq(out)
    assert boq["ifc_schema"] == "IFC4"
    assert boq["summary"] == {"IfcWall": 4, "IfcSlab": 1, "IfcDoor": 1, "IfcWindow": 2}

    walls = [line for line in boq["lines"] if line["category"] == "IfcWall"]
    # Perimeter walls: 2*(5 + 4) = 18 m; times 3m height = 54 m2 of wall surface
    total_wall_area = sum(w["quantity"] for w in walls)
    assert total_wall_area == pytest.approx(54.0, abs=0.01)

    slab = next(line for line in boq["lines"] if line["category"] == "IfcSlab")
    assert slab["quantity"] == pytest.approx(5 * 4, abs=0.01)


def test_custom_level_name_propagates(tmp_path: Path) -> None:
    out = tmp_path / "second_floor.ifc"
    build_plan(PlanSpec(length_m=3, width_m=3, level_name="Segundo Piso"), out)
    boq = extract_boq(out)
    levels = {line["level"] for line in boq["lines"]}
    assert levels == {"Segundo Piso"}


def test_zero_openings(tmp_path: Path) -> None:
    out = tmp_path / "no_openings.ifc"
    result = build_plan(
        PlanSpec(length_m=4, width_m=3, door_count=0, window_count=0), out
    )
    assert result.element_uids["doors"] == []
    assert result.element_uids["windows"] == []
    assert result.summary == {"IfcWall": 4, "IfcSlab": 1, "IfcDoor": 0, "IfcWindow": 0}


def test_creates_parent_directories(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "dir" / "plan.ifc"
    result = build_plan(PlanSpec(length_m=3, width_m=3), out)
    assert out.is_file()
    assert result.ok
