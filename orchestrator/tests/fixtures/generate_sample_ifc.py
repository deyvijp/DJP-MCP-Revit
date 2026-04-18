"""Generate a tiny deterministic IFC4 fixture for BOQ tests.

Idempotent: re-running overwrites the fixture with the same content. Keeps the
repo free of mystery binaries — anyone can regenerate with
`uv run python tests/fixtures/generate_sample_ifc.py`.
"""

from __future__ import annotations

from pathlib import Path

import ifcopenshell
import ifcopenshell.api

OUT = Path(__file__).parent / "sample_house.ifc"
run = ifcopenshell.api.run


def build() -> ifcopenshell.file:
    model = run("project.create_file")
    project = run("root.create_entity", model, ifc_class="IfcProject", name="DJP BOQ Fixture")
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
    building = run("root.create_entity", model, ifc_class="IfcBuilding", name="Casa")
    storey = run(
        "root.create_entity", model, ifc_class="IfcBuildingStorey", name="Planta Baja"
    )
    run("aggregate.assign_object", model, products=[site], relating_object=project)
    run("aggregate.assign_object", model, products=[building], relating_object=site)
    run("aggregate.assign_object", model, products=[storey], relating_object=building)

    wall_specs = [
        ("W-Ext-Norte", 5.0, 3.0, 0.20),
        ("W-Ext-Sur", 5.0, 3.0, 0.20),
        ("W-Int-A", 3.0, 2.7, 0.10),
        ("W-Int-B", 3.0, 2.7, 0.10),
    ]
    for name, length, height, thickness in wall_specs:
        wall = run("root.create_entity", model, ifc_class="IfcWall", name=name)
        representation = run(
            "geometry.add_wall_representation",
            model,
            context=body_ctx,
            length=length,
            height=height,
            thickness=thickness,
        )
        run("geometry.assign_representation", model, product=wall, representation=representation)
        run("spatial.assign_container", model, products=[wall], relating_structure=storey)
        qto = run("pset.add_qto", model, product=wall, name="Qto_WallBaseQuantities")
        run(
            "pset.edit_qto",
            model,
            qto=qto,
            properties={
                "Length": float(length),
                "Height": float(height),
                "Width": float(thickness),
                "NetSideArea": float(length * height),
                "GrossSideArea": float(length * height),
                "NetVolume": float(length * height * thickness),
                "GrossVolume": float(length * height * thickness),
            },
        )

    slab = run("root.create_entity", model, ifc_class="IfcSlab", name="Losa-Piso")
    slab_rep = run(
        "geometry.add_slab_representation",
        model,
        context=body_ctx,
        depth=0.20,
        polyline=[(0.0, 0.0), (5.0, 0.0), (5.0, 5.0), (0.0, 5.0)],
    )
    run("geometry.assign_representation", model, product=slab, representation=slab_rep)
    run("spatial.assign_container", model, products=[slab], relating_structure=storey)
    slab_qto = run("pset.add_qto", model, product=slab, name="Qto_SlabBaseQuantities")
    run(
        "pset.edit_qto",
        model,
        qto=slab_qto,
        properties={
            "Width": 5.0,
            "Length": 5.0,
            "Depth": 0.20,
            "NetArea": 25.0,
            "GrossArea": 25.0,
            "NetVolume": 5.0,
            "GrossVolume": 5.0,
        },
    )

    for i in range(2):
        door = run("root.create_entity", model, ifc_class="IfcDoor", name=f"Puerta-{i + 1}")
        run("spatial.assign_container", model, products=[door], relating_structure=storey)

    for i in range(3):
        window = run(
            "root.create_entity", model, ifc_class="IfcWindow", name=f"Ventana-{i + 1}"
        )
        run("spatial.assign_container", model, products=[window], relating_structure=storey)

    return model


def main() -> None:
    model = build()
    model.write(str(OUT))
    print(f"wrote fixture: {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
