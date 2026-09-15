# -*- coding: utf-8 -*-
"""Paleta de materiales del modelo (IronPython, dentro de Revit): los materiales que
mas superficie ocupan en muros, suelos, cubiertas, techos y carpinterias, con su
color de Revit. Es lo que lleva la columna "Paleta de materiales" de una lamina.

    import paleta
    print(json.dumps(paleta.materiales(doc, DB)))   # [{"nombre", "rgb", "m2"}, ...]
"""
M2 = 0.09290304
CATEGORIAS = ("OST_Walls", "OST_Floors", "OST_Roofs", "OST_Ceilings", "OST_Doors", "OST_Windows",
              "OST_StructuralColumns", "OST_Stairs")


def materiales(doc, DB, n=6):
    areas = {}
    for nombre in CATEGORIAS:
        bic = getattr(DB.BuiltInCategory, nombre, None)
        if bic is None:
            continue
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            try:
                for mid in e.GetMaterialIds(False):
                    areas[mid.IntegerValue] = areas.get(mid.IntegerValue, 0.0) + e.GetMaterialArea(mid, False)
            except Exception:
                pass
    salida = []
    for mid, area in sorted(areas.items(), key=lambda kv: -kv[1]):
        m = doc.GetElement(DB.ElementId(mid))
        if m is None or not m.Color.IsValid:
            continue
        # Los materiales analiticos (superficie de losa o muro analitico) no son acabados.
        bajo = m.Name.lower()
        if "anal" in bajo and ("tic" in bajo or "tica" in bajo or "tique" in bajo):
            continue
        # int(): Revit da cada canal como Byte de .NET y json no lo sabe escribir.
        salida.append({"nombre": m.Name, "rgb": [int(m.Color.Red), int(m.Color.Green), int(m.Color.Blue)],
                       "m2": round(area * M2, 1)})
        if len(salida) >= n:
            break
    return salida
