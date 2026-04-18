"""IFC-based plan generator — Linux-native creation path.

Mirror of `ifc_tools` but for writes. When the C# Revit plugin exists, the
`revit_create_plan_rectangle` tool routes to WebSocket. Until then, this
module builds a real IFC4 file that Revit imports as an IFC Link.

Contract for the returned BuildResult:
    {
        "ok": True,
        "backend": "ifc",
        "file": "<abs path>",
        "size_bytes": int,
        "level": str,
        "element_uids": {                # IFC GlobalIds
            "walls": [str, ...],
            "slab":  str,
            "doors": [str, ...],
            "windows": [str, ...],
        },
        "summary": {"IfcWall": int, "IfcSlab": int, "IfcDoor": int, "IfcWindow": int},
    }
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import ifcopenshell
import ifcopenshell.api
import numpy as np

run = ifcopenshell.api.run


def _placement_matrix(x: float, y: float, angle_deg: float) -> np.ndarray:
    """Return a 4x4 transform: translate (x,y) then rotate around Z by angle_deg."""
    c = math.cos(math.radians(angle_deg))
    s = math.sin(math.radians(angle_deg))
    return np.array(
        [
            [c, -s, 0.0, float(x)],
            [s, c, 0.0, float(y)],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


@dataclass(frozen=True)
class PlanSpec:
    """Rectangular floor plan spec. Units are meters throughout."""

    length_m: float
    width_m: float
    height_m: float = 3.0
    thickness_m: float = 0.20
    level_name: str = "Planta Baja"
    door_count: int = 1
    window_count: int = 2
    project_name: str = "DJP MCP Plan"
    building_name: str = "Edificio"

    def __post_init__(self) -> None:
        if self.length_m <= 0 or self.width_m <= 0:
            raise ValueError(f"length and width must be > 0, got {self.length_m} x {self.width_m}")
        if self.height_m <= 0:
            raise ValueError(f"height must be > 0, got {self.height_m}")
        if self.thickness_m <= 0:
            raise ValueError(f"thickness must be > 0, got {self.thickness_m}")
        if self.door_count < 0 or self.window_count < 0:
            raise ValueError("door_count and window_count must be >= 0")


@dataclass
class BuildResult:
    ok: bool
    backend: str
    file: str
    size_bytes: int
    level: str
    element_uids: dict[str, Any] = field(default_factory=dict)
    summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "backend": self.backend,
            "file": self.file,
            "size_bytes": self.size_bytes,
            "level": self.level,
            "element_uids": self.element_uids,
            "summary": self.summary,
        }


def _wall_layout_for_rectangle(
    length: float, width: float
) -> list[tuple[str, float, float, float, float]]:
    """Four walls forming a closed rectangle.

    Each entry: (name, wall_length, tx, ty, angle_deg).

    Walls are swept along their local +X axis from their placement origin, so:
    - South and North walls extend along global X with angle 0.
    - East and West walls extend along global Y with angle 90.
    """
    return [
        ("W-Sur", length, 0.0, 0.0, 0.0),
        ("W-Norte", length, 0.0, width, 0.0),
        ("W-Oeste", width, 0.0, 0.0, 90.0),
        ("W-Este", width, length, 0.0, 90.0),
    ]


@dataclass(frozen=True)
class Partition:
    """Interior wall segment. Units in meters, angle in degrees (0 = along +X)."""

    name: str
    length_m: float
    tx: float
    ty: float
    angle_deg: float = 0.0
    thickness_m: float = 0.15


@dataclass(frozen=True)
class Room:
    """Named rectangular room (used to emit IfcSpace labels)."""

    name: str
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    @property
    def area_m2(self) -> float:
        return (self.x_max - self.x_min) * (self.y_max - self.y_min)


@dataclass(frozen=True)
class DistributedPlanSpec:
    """Spec for a rectangle with interior partitions and named rooms."""

    length_m: float
    width_m: float
    height_m: float = 2.70
    thickness_m: float = 0.20
    level_name: str = "Planta Baja"
    project_name: str = "DJP MCP Plan"
    building_name: str = "Edificio"
    partitions: tuple[Partition, ...] = ()
    rooms: tuple[Room, ...] = ()

    def __post_init__(self) -> None:
        if self.length_m <= 0 or self.width_m <= 0:
            raise ValueError(f"length and width must be > 0, got {self.length_m} x {self.width_m}")
        if self.height_m <= 0:
            raise ValueError(f"height must be > 0, got {self.height_m}")
        if self.thickness_m <= 0:
            raise ValueError(f"thickness must be > 0, got {self.thickness_m}")


def build_plan(spec: PlanSpec, output_path: str | Path) -> BuildResult:
    """Generate a rectangular floor plan as an IFC4 file at `output_path`."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    model = run("project.create_file")
    project = run(
        "root.create_entity", model, ifc_class="IfcProject", name=spec.project_name
    )
    run("unit.assign_unit", model)

    model_ctx = run("context.add_context", model, context_type="Model")
    body_ctx = run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_ctx,
    )

    site = run("root.create_entity", model, ifc_class="IfcSite", name="Site")
    building = run(
        "root.create_entity", model, ifc_class="IfcBuilding", name=spec.building_name
    )
    storey = run(
        "root.create_entity",
        model,
        ifc_class="IfcBuildingStorey",
        name=spec.level_name,
    )
    run("aggregate.assign_object", model, products=[site], relating_object=project)
    run("aggregate.assign_object", model, products=[building], relating_object=site)
    run("aggregate.assign_object", model, products=[storey], relating_object=building)

    wall_uids: list[str] = []
    for name, wall_length, tx, ty, angle in _wall_layout_for_rectangle(
        spec.length_m, spec.width_m
    ):
        wall = run("root.create_entity", model, ifc_class="IfcWall", name=name)
        representation = run(
            "geometry.add_wall_representation",
            model,
            context=body_ctx,
            length=wall_length,
            height=spec.height_m,
            thickness=spec.thickness_m,
        )
        run(
            "geometry.assign_representation",
            model,
            product=wall,
            representation=representation,
        )
        run(
            "geometry.edit_object_placement",
            model,
            product=wall,
            matrix=_placement_matrix(tx, ty, angle),
        )
        run("spatial.assign_container", model, products=[wall], relating_structure=storey)
        qto = run("pset.add_qto", model, product=wall, name="Qto_WallBaseQuantities")
        run(
            "pset.edit_qto",
            model,
            qto=qto,
            properties={
                "Length": float(wall_length),
                "Height": float(spec.height_m),
                "Width": float(spec.thickness_m),
                "NetSideArea": float(wall_length * spec.height_m),
                "GrossSideArea": float(wall_length * spec.height_m),
                "NetVolume": float(wall_length * spec.height_m * spec.thickness_m),
                "GrossVolume": float(wall_length * spec.height_m * spec.thickness_m),
            },
        )
        wall_uids.append(wall.GlobalId)

    slab = run("root.create_entity", model, ifc_class="IfcSlab", name="Losa-Piso")
    slab_rep = run(
        "geometry.add_slab_representation",
        model,
        context=body_ctx,
        depth=spec.thickness_m,
        polyline=[
            (0.0, 0.0),
            (spec.length_m, 0.0),
            (spec.length_m, spec.width_m),
            (0.0, spec.width_m),
        ],
    )
    run("geometry.assign_representation", model, product=slab, representation=slab_rep)
    run("spatial.assign_container", model, products=[slab], relating_structure=storey)
    slab_qto = run("pset.add_qto", model, product=slab, name="Qto_SlabBaseQuantities")
    run(
        "pset.edit_qto",
        model,
        qto=slab_qto,
        properties={
            "Width": float(spec.width_m),
            "Length": float(spec.length_m),
            "Depth": float(spec.thickness_m),
            "NetArea": float(spec.length_m * spec.width_m),
            "GrossArea": float(spec.length_m * spec.width_m),
            "NetVolume": float(spec.length_m * spec.width_m * spec.thickness_m),
            "GrossVolume": float(spec.length_m * spec.width_m * spec.thickness_m),
        },
    )

    door_uids: list[str] = []
    for i in range(spec.door_count):
        door = run(
            "root.create_entity", model, ifc_class="IfcDoor", name=f"Puerta-{i + 1}"
        )
        run("spatial.assign_container", model, products=[door], relating_structure=storey)
        door_uids.append(door.GlobalId)

    window_uids: list[str] = []
    for i in range(spec.window_count):
        window = run(
            "root.create_entity", model, ifc_class="IfcWindow", name=f"Ventana-{i + 1}"
        )
        run("spatial.assign_container", model, products=[window], relating_structure=storey)
        window_uids.append(window.GlobalId)

    model.write(str(out))

    return BuildResult(
        ok=True,
        backend="ifc",
        file=str(out),
        size_bytes=out.stat().st_size,
        level=spec.level_name,
        element_uids={
            "walls": wall_uids,
            "slab": slab.GlobalId,
            "doors": door_uids,
            "windows": window_uids,
        },
        summary={
            "IfcWall": len(wall_uids),
            "IfcSlab": 1,
            "IfcDoor": len(door_uids),
            "IfcWindow": len(window_uids),
        },
    )


def build_distributed_plan(
    spec: DistributedPlanSpec, output_path: str | Path
) -> BuildResult:
    """Generate a rectangular plan with interior partitions and named rooms."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    model = run("project.create_file")
    project = run(
        "root.create_entity", model, ifc_class="IfcProject", name=spec.project_name
    )
    run("unit.assign_unit", model)

    model_ctx = run("context.add_context", model, context_type="Model")
    body_ctx = run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_ctx,
    )

    site = run("root.create_entity", model, ifc_class="IfcSite", name="Site")
    building = run(
        "root.create_entity", model, ifc_class="IfcBuilding", name=spec.building_name
    )
    storey = run(
        "root.create_entity",
        model,
        ifc_class="IfcBuildingStorey",
        name=spec.level_name,
    )
    run("aggregate.assign_object", model, products=[site], relating_object=project)
    run("aggregate.assign_object", model, products=[building], relating_object=site)
    run("aggregate.assign_object", model, products=[storey], relating_object=building)

    wall_uids: list[str] = []

    def _emit_wall(
        name: str,
        wall_length: float,
        tx: float,
        ty: float,
        angle_deg: float,
        thickness: float,
    ) -> None:
        wall = run("root.create_entity", model, ifc_class="IfcWall", name=name)
        representation = run(
            "geometry.add_wall_representation",
            model,
            context=body_ctx,
            length=wall_length,
            height=spec.height_m,
            thickness=thickness,
        )
        run(
            "geometry.assign_representation",
            model,
            product=wall,
            representation=representation,
        )
        run(
            "geometry.edit_object_placement",
            model,
            product=wall,
            matrix=_placement_matrix(tx, ty, angle_deg),
        )
        run("spatial.assign_container", model, products=[wall], relating_structure=storey)
        qto = run("pset.add_qto", model, product=wall, name="Qto_WallBaseQuantities")
        run(
            "pset.edit_qto",
            model,
            qto=qto,
            properties={
                "Length": float(wall_length),
                "Height": float(spec.height_m),
                "Width": float(thickness),
                "NetSideArea": float(wall_length * spec.height_m),
                "GrossSideArea": float(wall_length * spec.height_m),
                "NetVolume": float(wall_length * spec.height_m * thickness),
                "GrossVolume": float(wall_length * spec.height_m * thickness),
            },
        )
        wall_uids.append(wall.GlobalId)

    for name, wall_length, tx, ty, angle in _wall_layout_for_rectangle(
        spec.length_m, spec.width_m
    ):
        _emit_wall(name, wall_length, tx, ty, angle, spec.thickness_m)

    for p in spec.partitions:
        _emit_wall(p.name, p.length_m, p.tx, p.ty, p.angle_deg, p.thickness_m)

    slab = run("root.create_entity", model, ifc_class="IfcSlab", name="Losa-Piso")
    slab_rep = run(
        "geometry.add_slab_representation",
        model,
        context=body_ctx,
        depth=spec.thickness_m,
        polyline=[
            (0.0, 0.0),
            (spec.length_m, 0.0),
            (spec.length_m, spec.width_m),
            (0.0, spec.width_m),
        ],
    )
    run("geometry.assign_representation", model, product=slab, representation=slab_rep)
    run("spatial.assign_container", model, products=[slab], relating_structure=storey)
    slab_qto = run("pset.add_qto", model, product=slab, name="Qto_SlabBaseQuantities")
    run(
        "pset.edit_qto",
        model,
        qto=slab_qto,
        properties={
            "Width": float(spec.width_m),
            "Length": float(spec.length_m),
            "Depth": float(spec.thickness_m),
            "NetArea": float(spec.length_m * spec.width_m),
            "GrossArea": float(spec.length_m * spec.width_m),
            "NetVolume": float(spec.length_m * spec.width_m * spec.thickness_m),
            "GrossVolume": float(spec.length_m * spec.width_m * spec.thickness_m),
        },
    )

    space_uids: list[str] = []
    for room in spec.rooms:
        space = run("root.create_entity", model, ifc_class="IfcSpace", name=room.name)
        run(
            "geometry.edit_object_placement",
            model,
            product=space,
            matrix=_placement_matrix(room.x_min, room.y_min, 0.0),
        )
        run("aggregate.assign_object", model, products=[space], relating_object=storey)
        space_qto = run(
            "pset.add_qto", model, product=space, name="Qto_SpaceBaseQuantities"
        )
        run(
            "pset.edit_qto",
            model,
            qto=space_qto,
            properties={
                "NetFloorArea": float(room.area_m2),
                "GrossFloorArea": float(room.area_m2),
                "Height": float(spec.height_m),
            },
        )
        space_uids.append(space.GlobalId)

    model.write(str(out))

    return BuildResult(
        ok=True,
        backend="ifc",
        file=str(out),
        size_bytes=out.stat().st_size,
        level=spec.level_name,
        element_uids={
            "walls": wall_uids,
            "slab": slab.GlobalId,
            "spaces": space_uids,
        },
        summary={
            "IfcWall": len(wall_uids),
            "IfcSlab": 1,
            "IfcSpace": len(space_uids),
        },
    )
