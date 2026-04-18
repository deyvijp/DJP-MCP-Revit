"""Generate a 200 m² distributed house as IFC4 and render a preview PNG.

One-shot demo script invoked while `revit_create_plan_distributed` is not yet
wired as a FastMCP tool (that lands in Ola 1). Uses the same primitives
(`ifc_builder.build_distributed_plan`) that the future tool will call.

Layout (10 m × 20 m = 200 m² net):

    y=10 +-----------+-----------+-----+-----------------+
         |           |           |     |                 |
         | Dorm 1    | Dorm 2    |Baño | Dorm Principal  |
         |  22.5 m²  |  22.5 m²  |13.5 |     31.5 m²     |
    y=5.5+-----------+-----------+-----+-----------------+
         |                 Pasillo / Hall  (30 m²)       |
    y=4  +-------------------+-----------+---------------+
         |                   |           |               |
         |      Living       | Cocina +  | Estacionamto. |
         |       32 m²       | Comedor   |   cubierto    |
         |                   |  24 m²    |     24 m²     |
    y=0  +-------------------+-----------+---------------+
         x=0                x=8         x=14             x=20

Net sum: 200.0 m². Exterior walls 0.20 m, particiones 0.15 m.
"""

from __future__ import annotations

from pathlib import Path

from djp_mcp.ifc_builder import (
    DistributedPlanSpec,
    Partition,
    Room,
    build_distributed_plan,
)
from djp_mcp.ifc_renderer import render_plan_png


OUT_IFC = Path("/tmp/djp-mcp-plans/casa_200m2_distributed.ifc")
OUT_PNG = Path("/tmp/djp-mcp-plans/casa_200m2_distributed.png")


SPEC = DistributedPlanSpec(
    length_m=20.0,
    width_m=10.0,
    height_m=2.70,
    thickness_m=0.20,
    level_name="Planta Baja",
    project_name="Casa 200 m² — demo distribución",
    building_name="Vivienda unifamiliar",
    partitions=(
        Partition(name="P-Living/Cocina",     length_m=4.0,  tx=8.0,  ty=0.0, angle_deg=90.0),
        Partition(name="P-Cocina/Garage",     length_m=4.0,  tx=14.0, ty=0.0, angle_deg=90.0),
        Partition(name="P-Social/Pasillo",    length_m=20.0, tx=0.0,  ty=4.0, angle_deg=0.0),
        Partition(name="P-Pasillo/Privada",   length_m=20.0, tx=0.0,  ty=5.5, angle_deg=0.0),
        Partition(name="P-Dorm1/Dorm2",       length_m=4.5,  tx=5.0,  ty=5.5, angle_deg=90.0),
        Partition(name="P-Dorm2/Baño",        length_m=4.5,  tx=10.0, ty=5.5, angle_deg=90.0),
        Partition(name="P-Baño/DormMaster",   length_m=4.5,  tx=13.0, ty=5.5, angle_deg=90.0),
    ),
    rooms=(
        Room(name="Living",            x_min=0.0,  y_min=0.0,  x_max=8.0,  y_max=4.0),
        Room(name="Cocina-Comedor",    x_min=8.0,  y_min=0.0,  x_max=14.0, y_max=4.0),
        Room(name="Estacionamiento",   x_min=14.0, y_min=0.0,  x_max=20.0, y_max=4.0),
        Room(name="Pasillo",           x_min=0.0,  y_min=4.0,  x_max=20.0, y_max=5.5),
        Room(name="Dormitorio 1",      x_min=0.0,  y_min=5.5,  x_max=5.0,  y_max=10.0),
        Room(name="Dormitorio 2",      x_min=5.0,  y_min=5.5,  x_max=10.0, y_max=10.0),
        Room(name="Baño",              x_min=10.0, y_min=5.5,  x_max=13.0, y_max=10.0),
        Room(name="Dormitorio Principal", x_min=13.0, y_min=5.5, x_max=20.0, y_max=10.0),
    ),
)


def main() -> None:
    result = build_distributed_plan(SPEC, OUT_IFC)
    total_area = sum(r.area_m2 for r in SPEC.rooms)
    print(f"IFC    : {result.file} ({result.size_bytes:,} bytes)")
    print(f"Walls  : {result.summary['IfcWall']}")
    print(f"Spaces : {result.summary['IfcSpace']}")
    print(f"Total  : {total_area:.1f} m² (suma ambientes)")

    render = render_plan_png(
        ifc_path=str(OUT_IFC),
        output_png_path=str(OUT_PNG),
        title=f"Casa 200 m² — distribución {len(SPEC.rooms)} ambientes",
        show_dimensions=True,
        show_labels=True,
    )
    print(f"PNG    : {render.png_path} ({render.size_bytes:,} bytes)")


if __name__ == "__main__":
    main()
