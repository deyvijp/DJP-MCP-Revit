# -*- coding: utf-8 -*-
"""Volcado (IronPython, dentro de Revit) de ventanas, puertas, coches, arboles y plantas de una opcion a built/opNN_elems.json,
en coordenadas locales de la opcion (metros). Lo consume presentacion.py."""
import json, math, os
M = 0.3048
def dump(D, DB, opt, ox, oy, W, H, z0):
    out = {"windows": [], "doors": [], "cars": [], "trees": [], "plants": []}
    def local(b): return [round(b.Min.X * M - ox, 3), round(b.Min.Y * M - oy, 3), round(b.Max.X * M - ox, 3), round(b.Max.Y * M - oy, 3)]
    def inside(b):
        # la BASE del elemento decide el nivel (una maceta de 5 m de alto del nivel 1 tenia el centro dentro del nivel 2)
        cx, cy, bz = (b.Min.X + b.Max.X) / 2 * M - ox, (b.Min.Y + b.Max.Y) / 2 * M - oy, b.Min.Z * M - z0
        return -0.5 <= cx <= W + 0.5 and -0.5 <= cy <= H + 1.5 and -0.6 <= bz < 2.4
    for cat, key in ((DB.BuiltInCategory.OST_Windows, "windows"), (DB.BuiltInCategory.OST_Doors, "doors")):
        for i in DB.FilteredElementCollector(D).OfCategory(cat).WhereElementIsNotElementType().ToElements():
            b = i.get_BoundingBox(None)
            if b is None or not inside(b): continue
            rec = {"bbox": local(b)}
            if key == "windows":
                try:
                    p = i.Location.Point
                    w = i.Symbol.get_Parameter(DB.BuiltInParameter.WINDOW_WIDTH) or i.Symbol.get_Parameter(DB.BuiltInParameter.FAMILY_WIDTH_PARAM)
                    rec.update({"pt": [round(p.X * M - ox, 3), round(p.Y * M - oy, 3)], "width": round(w.AsDouble() * M, 3) if w else 1.2,
                                "facing": [round(i.FacingOrientation.X, 3), round(i.FacingOrientation.Y, 3)]})
                except Exception: pass
            if key == "doors":
                p = i.Location.Point
                w = i.Symbol.get_Parameter(DB.BuiltInParameter.DOOR_WIDTH) or i.Symbol.get_Parameter(DB.BuiltInParameter.FAMILY_WIDTH_PARAM)
                rec.update({"pt": [round(p.X * M - ox, 3), round(p.Y * M - oy, 3)], "width": round(w.AsDouble() * M, 3) if w else 0.8,
                            "facing": [round(i.FacingOrientation.X, 3), round(i.FacingOrientation.Y, 3)], "hand": [round(i.HandOrientation.X, 3), round(i.HandOrientation.Y, 3)]})
            out[key].append(rec)
    # Por categoria: coches, arboles y plantas viven en estas; recorrer todo el
    # modelo sobra.
    candidatos = []
    for cat in (DB.BuiltInCategory.OST_Parking, DB.BuiltInCategory.OST_Entourage, DB.BuiltInCategory.OST_Planting,
                DB.BuiltInCategory.OST_GenericModel, DB.BuiltInCategory.OST_Site):
        candidatos.extend(DB.FilteredElementCollector(D).OfCategory(cat).WhereElementIsNotElementType().ToElements())
    for i in candidatos:
        if not isinstance(i, DB.FamilyInstance): continue
        fn = i.Symbol.FamilyName
        b = i.get_BoundingBox(None)
        if b is None or not inside(b): continue
        if fn.startswith("CAR_"):
            p = i.Location.Point; f = i.FacingOrientation
            out["cars"].append({"pt": [round(p.X * M - ox, 3), round(p.Y * M - oy, 3)], "bbox": local(b), "facing": [round(f.X, 3), round(f.Y, 3)]})
        elif fn.startswith("M_RPC"):
            p = i.Location.Point
            out["trees"].append({"pt": [round(p.X * M - ox, 3), round(p.Y * M - oy, 3)], "r": 1.6})
        elif fn.startswith("3d_flower"):
            out["plants"].append({"bbox": local(b)})
    out["furniture"] = []
    for cat in (DB.BuiltInCategory.OST_Furniture, DB.BuiltInCategory.OST_Casework, DB.BuiltInCategory.OST_FurnitureSystems, DB.BuiltInCategory.OST_SpecialityEquipment, DB.BuiltInCategory.OST_ElectricalEquipment):
        for i in DB.FilteredElementCollector(D).OfCategory(cat).WhereElementIsNotElementType().ToElements():
            if not isinstance(i, DB.FamilyInstance): continue
            b = i.get_BoundingBox(None)
            if b is None or not inside(b): continue
            p = i.Location.Point if (i.Location and hasattr(i.Location, "Point")) else None
            rec = {"bbox": local(b), "fam": "".join(ch for ch in i.Symbol.FamilyName[:40] if ord(ch) < 128),
                   "facing": [round(i.FacingOrientation.X, 3), round(i.FacingOrientation.Y, 3)], "hand": [round(i.HandOrientation.X, 3), round(i.HandOrientation.Y, 3)]}
            if p is not None: rec["pt"] = [round(p.X * M - ox, 3), round(p.Y * M - oy, 3)]
            try:
                for pn in ("Longitud - Pata 1", "Longitud - Pata  2", "Ubicacion de fregadero", u"Ubicaci\u00f3n de fregadero"):
                    q = i.LookupParameter(pn)
                    if q: rec[pn.replace("  ", " ").replace(u"\u00f3", "o")] = round(q.AsDouble() * M, 3)
            except Exception: pass
            out["furniture"].append(rec)
    out["plumbing"] = []
    for i in DB.FilteredElementCollector(D).OfCategory(DB.BuiltInCategory.OST_PlumbingFixtures).WhereElementIsNotElementType().ToElements():
        b = i.get_BoundingBox(None)
        if b is None or not inside(b): continue
        out["plumbing"].append({"bbox": local(b), "fam": "".join(ch for ch in i.Symbol.FamilyName[:24] if ord(ch) < 128)})   # solo ASCII: la enie rompe json en IronPython
    out["stairs"] = []
    try:
        from Autodesk.Revit.DB import Architecture as ARCH
        for st in DB.FilteredElementCollector(D).OfClass(ARCH.Stairs).ToElements():
            b = st.get_BoundingBox(None)
            if b is None: continue
            cx, cy = (b.Min.X + b.Max.X) / 2 * M - ox, (b.Min.Y + b.Max.Y) / 2 * M - oy
            if not (-0.5 <= cx <= W + 0.5 and -0.5 <= cy <= H + 1.5): continue
            base = st.get_Parameter(DB.BuiltInParameter.STAIRS_BASE_LEVEL_PARAM)
            bl = D.GetElement(base.AsElementId()) if base else None
            rec = {"base_z": round((bl.Elevation * M - z0) if bl else (b.Min.Z * M - z0), 2), "runs": [], "landings": []}
            for rid in st.GetStairsRuns():
                run = D.GetElement(rid); rb = run.get_BoundingBox(None)
                d0 = d1 = None
                try:
                    path = run.GetStairsPath()
                    crv = list(path)
                    p0, p1 = crv[0].GetEndPoint(0), crv[-1].GetEndPoint(1)
                    d0, d1 = [round(p0.X * M - ox, 3), round(p0.Y * M - oy, 3)], [round(p1.X * M - ox, 3), round(p1.Y * M - oy, 3)]
                except Exception: pass
                rec["runs"].append({"bbox": local(rb), "risers": run.ActualRisersNumber, "p0": d0, "p1": d1})
            for lid in st.GetStairsLandings():
                lb = D.GetElement(lid).get_BoundingBox(None); rec["landings"].append({"bbox": local(lb)})
            out["stairs"].append(rec)
    except Exception as e:
        out["stairs_error"] = str(e)[:120]
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "built")   # junto al motor, en cualquier equipo
    if not os.path.isdir(folder): os.makedirs(folder)
    path = os.path.join(folder, "op%02d_elems.json" % opt)
    with open(path, "w") as f: f.write(json.dumps(out))
    return "elems op%d: %d ventanas, %d puertas, %d coches, %d arboles, %d plantas, %d escaleras %s" % (opt, len(out["windows"]), len(out["doors"]), len(out["cars"]), len(out["trees"]), len(out["plants"]), len(out["stairs"]), out.get("stairs_error", ""))
