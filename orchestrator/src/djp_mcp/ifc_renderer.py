"""Top-down floor-plan PNG renderer for IFC files.

Useful when no BIM viewer is available: from Claude Code or CI the caller
gets back a path to a PNG that shows the building outline, wall footprints,
dimensions, and element labels. Not a substitute for Bonsai/BIMvision/Revit
for real QA, but enough to confirm at a glance that a generated plan looks
right.

Implementation uses ifcopenshell.geom with world coordinates to get the
triangulated mesh of every element, projects it to XY, and renders each
category as filled polygons in matplotlib.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import ifcopenshell
import ifcopenshell.geom
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon

_STYLES: dict[str, dict[str, Any]] = {
    "IfcSlab": {"facecolor": "#e8e4dc", "edgecolor": "none", "linewidth": 0, "zorder": 1},
    "IfcWall": {"facecolor": "#4a4a4a", "edgecolor": "none", "linewidth": 0, "zorder": 3},
    "IfcWallStandardCase": {
        "facecolor": "#4a4a4a",
        "edgecolor": "none",
        "linewidth": 0,
        "zorder": 3,
    },
    "IfcColumn": {"facecolor": "#303030", "edgecolor": "none", "linewidth": 0, "zorder": 4},
    "IfcBeam": {"facecolor": "#5a5a5a", "edgecolor": "none", "linewidth": 0, "zorder": 2},
}


@dataclass
class RenderResult:
    ok: bool
    png_path: str
    size_bytes: int
    bbox: tuple[float, float, float, float]  # xmin, ymin, xmax, ymax
    element_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "png_path": self.png_path,
            "size_bytes": self.size_bytes,
            "bbox": list(self.bbox),
            "element_count": self.element_count,
        }


def _collect_shapes(model: ifcopenshell.file) -> list[tuple[str, str, np.ndarray, np.ndarray]]:
    """Return (ifc_class, name, verts_xy, faces) for every element with geometry."""
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    out: list[tuple[str, str, np.ndarray, np.ndarray]] = []
    iterator = ifcopenshell.geom.iterator(settings, model)
    if not iterator.initialize():
        return out

    while True:
        shape = iterator.get()
        element = model.by_guid(shape.guid)
        verts = np.array(shape.geometry.verts).reshape(-1, 3)
        faces = np.array(shape.geometry.faces).reshape(-1, 3)
        out.append((element.is_a(), element.Name or "", verts[:, :2], faces))
        if not iterator.next():
            break
    return out


def _label_point(verts_xy: np.ndarray) -> tuple[float, float]:
    return (float(verts_xy[:, 0].mean()), float(verts_xy[:, 1].mean()))


def render_plan_png(
    ifc_path: str | Path,
    output_png_path: str | Path,
    *,
    title: str | None = None,
    show_labels: bool = True,
    show_dimensions: bool = True,
    dpi: int = 120,
) -> RenderResult:
    ifc_p = Path(ifc_path)
    if not ifc_p.is_file():
        raise FileNotFoundError(f"IFC not found: {ifc_p}")
    out_p = Path(output_png_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    model = ifcopenshell.open(str(ifc_p))
    shapes = _collect_shapes(model)

    if not shapes:
        raise RuntimeError(f"No renderable geometry in {ifc_p}")

    fig, ax = plt.subplots(figsize=(8, 8), dpi=dpi)

    by_class: dict[str, list[Polygon]] = {}
    all_xy: list[np.ndarray] = []
    labels: list[tuple[str, float, float]] = []

    for ifc_class, name, verts_xy, faces in shapes:
        all_xy.append(verts_xy)
        for face in faces:
            triangle = verts_xy[face]
            by_class.setdefault(ifc_class, []).append(Polygon(triangle, closed=True))
        if show_labels and name:
            lx, ly = _label_point(verts_xy)
            labels.append((name, lx, ly))

    for ifc_class, patches in by_class.items():
        style = _STYLES.get(ifc_class, {"facecolor": "#999", "edgecolor": "#555"})
        ax.add_collection(PatchCollection(patches, **style, match_original=False))

    for name, lx, ly in labels:
        ax.annotate(
            name,
            (lx, ly),
            ha="center",
            va="center",
            fontsize=7,
            color="white",
            zorder=10,
            bbox={
                "boxstyle": "round,pad=0.15",
                "facecolor": "#222",
                "alpha": 0.65,
                "edgecolor": "none",
            },
        )

    stacked = np.vstack(all_xy)
    xmin, ymin = stacked.min(axis=0)
    xmax, ymax = stacked.max(axis=0)
    pad = max(0.5, 0.08 * max(xmax - xmin, ymax - ymin))
    ax.set_xlim(xmin - pad, xmax + pad)
    ax.set_ylim(ymin - pad, ymax + pad)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.25, linewidth=0.4)
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")

    plan_title = title or f"{ifc_p.name} — planta {xmax - xmin:.2f} x {ymax - ymin:.2f} m"
    ax.set_title(plan_title, fontsize=10)

    if show_dimensions:
        ax.annotate(
            f"{xmax - xmin:.2f} m",
            xy=((xmin + xmax) / 2, ymin - pad / 2),
            ha="center",
            va="top",
            fontsize=8,
            color="#444",
        )
        ax.annotate(
            f"{ymax - ymin:.2f} m",
            xy=(xmin - pad / 2, (ymin + ymax) / 2),
            ha="right",
            va="center",
            fontsize=8,
            color="#444",
            rotation=90,
        )

    fig.tight_layout()
    fig.savefig(out_p, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    return RenderResult(
        ok=True,
        png_path=str(out_p),
        size_bytes=out_p.stat().st_size,
        bbox=(float(xmin), float(ymin), float(xmax), float(ymax)),
        element_count=len(shapes),
    )
