from __future__ import annotations

from pathlib import Path

import pytest

from djp_mcp.ifc_builder import PlanSpec, build_plan
from djp_mcp.ifc_renderer import render_plan_png


@pytest.fixture
def rect_plan(tmp_path: Path) -> Path:
    ifc_path = tmp_path / "rect.ifc"
    build_plan(PlanSpec(length_m=5, width_m=4), ifc_path)
    return ifc_path


def test_renders_png_with_reasonable_size(rect_plan: Path, tmp_path: Path) -> None:
    out = tmp_path / "plan.png"
    result = render_plan_png(rect_plan, out)

    assert result.ok is True
    assert Path(result.png_path) == out
    assert out.is_file()
    # A real plan renders to tens of KB at 120 dpi. Anything below 5KB means
    # an empty or corrupted image.
    assert out.stat().st_size > 5_000
    assert result.element_count == 5  # 4 walls + 1 slab


def test_bbox_matches_plan_dimensions(rect_plan: Path, tmp_path: Path) -> None:
    result = render_plan_png(rect_plan, tmp_path / "plan.png")
    xmin, ymin, xmax, ymax = result.bbox
    # Slab is 5x4 at origin; walls extend thickness=0.20 outside on W/E sides,
    # so X bounds are [-0.20, 5.00] and Y bounds are [0, 4.20].
    assert xmin == pytest.approx(-0.20, abs=0.01)
    assert xmax == pytest.approx(5.00, abs=0.01)
    assert ymin == pytest.approx(0.0, abs=0.01)
    assert ymax == pytest.approx(4.20, abs=0.01)


def test_missing_ifc_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        render_plan_png(tmp_path / "nope.ifc", tmp_path / "out.png")


def test_creates_parent_directories(rect_plan: Path, tmp_path: Path) -> None:
    out = tmp_path / "deep" / "nested" / "plan.png"
    render_plan_png(rect_plan, out)
    assert out.is_file()
