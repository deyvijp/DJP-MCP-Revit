from __future__ import annotations

from pathlib import Path

import pytest

from djp_mcp.ifc_tools import extract_boq

FIXTURE = Path(__file__).parent / "fixtures" / "sample_house.ifc"


@pytest.fixture(scope="module")
def boq() -> dict:
    assert FIXTURE.is_file(), (
        "Fixture missing — run `uv run python tests/fixtures/generate_sample_ifc.py`"
    )
    return extract_boq(FIXTURE)


def test_schema_is_ifc4(boq: dict) -> None:
    assert boq["ifc_schema"] == "IFC4"


def test_summary_counts(boq: dict) -> None:
    assert boq["summary"] == {"IfcWall": 4, "IfcSlab": 1, "IfcDoor": 2, "IfcWindow": 3}


def test_total_wall_area_matches_spec(boq: dict) -> None:
    walls = [line for line in boq["lines"] if line["category"] == "IfcWall"]
    total = sum(w["quantity"] for w in walls)
    # Two 5x3 exterior + two 3x2.7 interior = 46.2 m2
    assert total == pytest.approx(46.2, abs=0.01)


def test_slab_area(boq: dict) -> None:
    slabs = [line for line in boq["lines"] if line["category"] == "IfcSlab"]
    assert len(slabs) == 1
    assert slabs[0]["quantity"] == pytest.approx(25.0, abs=0.01)
    assert slabs[0]["unit"] == "m2"


def test_doors_are_counted(boq: dict) -> None:
    doors = [line for line in boq["lines"] if line["category"] == "IfcDoor"]
    assert len(doors) == 2
    assert all(d["unit"] == "units" for d in doors)
    assert all(d["quantity"] == 1.0 for d in doors)


def test_every_line_on_planta_baja(boq: dict) -> None:
    assert all(line["level"] == "Planta Baja" for line in boq["lines"])


def test_uid_is_populated(boq: dict) -> None:
    assert all(line["uid"] for line in boq["lines"])


def test_level_filter_matches(tmp_path: Path) -> None:
    filtered = extract_boq(FIXTURE, level="Planta Baja")
    unfiltered = extract_boq(FIXTURE)
    assert len(filtered["lines"]) == len(unfiltered["lines"])


def test_level_filter_misses_when_wrong_level() -> None:
    filtered = extract_boq(FIXTURE, level="Azotea")
    assert filtered["lines"] == []
    assert filtered["summary"] == {}


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_boq(tmp_path / "does-not-exist.ifc")
