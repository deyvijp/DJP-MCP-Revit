# -*- coding: utf-8 -*-
"""Volcado de CANTIDADES de obra desde un documento de Revit (IronPython, dentro de Revit via execute_revit_code).
Salida: JSON ASCII en built/cantidades_<slug>.json, junto a este archivo, con:
  niveles, suelos (area/volumen por nivel y tipo), muros (longitud, area neta, por tipo y nivel), puertas y ventanas (por tipo/medidas),
  escaleras, estructura (zapatas, columnas, vigas: conteo, volumen), estancias (habitaciones o textos de planta) y derivados
  (excavacion, relleno, empanete, pintura, impermeabilizacion).
Uso dentro de Revit:
    import cantidades; reload(cantidades)
    print(cantidades.dump(D, DB, "casa_sobrina", xmin=85.0, xmax=101.0))   # limites opcionales en metros para aislar una casa
Lo consume presupuesto.py y memoria.py (CPython)."""
import json, os, math
M = 0.3048

def _ascii(s):
    try: return "".join(ch if ord(ch) < 128 else {u"\u00f1": "n", u"\u00d1": "N", u"\u00e1": "a", u"\u00e9": "e", u"\u00ed": "i", u"\u00f3": "o", u"\u00fa": "u", u"\u00c1": "A", u"\u00c9": "E", u"\u00cd": "I", u"\u00d3": "O", u"\u00da": "U", u"\u00b2": "2", u"\u00b3": "3"}.get(ch, "?") for ch in s)
    except Exception: return str(s)

def _tn(el, DB):
    try: return _ascii(el.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString())
    except Exception: return "?"

def _inside(b, xmin, xmax, ymin, ymax):
    if b is None: return False
    cx, cy = (b.Min.X + b.Max.X) / 2 * M, (b.Min.Y + b.Max.Y) / 2 * M
    return xmin <= cx <= xmax and ymin <= cy <= ymax

def _vol(el, DB):
    p = el.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
    if p and p.HasValue: return p.AsDouble() * M ** 3
    b = el.get_BoundingBox(None)
    return (b.Max.X - b.Min.X) * (b.Max.Y - b.Min.Y) * (b.Max.Z - b.Min.Z) * M ** 3 if b else 0.0

def _area(el, DB):
    p = el.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
    return p.AsDouble() * M * M if (p and p.HasValue) else 0.0

def dump(D, DB, slug, xmin=-1e9, xmax=1e9, ymin=-1e9, ymax=1e9, exclude_wall_types=("Muro cortina",)):
    out = {"proyecto": _ascii(D.Title), "slug": slug, "limites": [xmin, ymin, xmax, ymax], "niveles": [], "suelos": [], "muros": [], "puertas": [], "ventanas": [],
           "escaleras": 0, "estructura": {"zapatas": [], "columnas": [], "vigas": []}, "estancias": [], "info": {}}
    pi = D.ProjectInformation
    for bip, k in ((DB.BuiltInParameter.PROJECT_NAME, "nombre"), (DB.BuiltInParameter.PROJECT_ADDRESS, "direccion"), (DB.BuiltInParameter.CLIENT_NAME, "cliente"), (DB.BuiltInParameter.PROJECT_NUMBER, "numero")):
        try: out["info"][k] = _ascii(pi.get_Parameter(bip).AsString() or "")
        except Exception: out["info"][k] = ""
    lv = {}
    for l in DB.FilteredElementCollector(D).OfClass(DB.Level).ToElements():
        lv[l.Id.IntegerValue] = (_ascii(l.Name), round(l.Elevation * M, 2)); out["niveles"].append({"nombre": _ascii(l.Name), "z": round(l.Elevation * M, 2)})
    out["niveles"].sort(key=lambda q: q["z"])
    for f in DB.FilteredElementCollector(D).OfClass(DB.Floor).ToElements():
        b = f.get_BoundingBox(None)
        if not _inside(b, xmin, xmax, ymin, ymax): continue
        th = round((b.Max.Z - b.Min.Z) * M, 2)
        out["suelos"].append({"tipo": _tn(f.FloorType, DB), "nivel": lv.get(f.LevelId.IntegerValue, ("?", 0))[0], "area_m2": round(_area(f, DB), 2), "volumen_m3": round(_vol(f, DB), 3), "espesor_m": th,
                              "z_sup": round(b.Max.Z * M, 2), "caja": [round(b.Min.X * M, 2), round(b.Min.Y * M, 2), round(b.Max.X * M, 2), round(b.Max.Y * M, 2)]})
    for w in DB.FilteredElementCollector(D).OfClass(DB.Wall).ToElements():
        b = w.get_BoundingBox(None)
        if not _inside(b, xmin, xmax, ymin, ymax): continue
        tn = _tn(w.WallType, DB)
        if any(tn.startswith(x) for x in exclude_wall_types): continue
        try: L = w.Location.Curve.Length * M
        except Exception: L = 0.0
        h = (b.Max.Z - b.Min.Z) * M
        out["muros"].append({"tipo": tn, "nivel": lv.get(w.LevelId.IntegerValue, ("?", 0))[0], "longitud_m": round(L, 2), "altura_m": round(h, 2), "espesor_m": round(w.Width * M, 2),
                             "area_neta_m2": round(_area(w, DB), 2), "volumen_m3": round(_vol(w, DB), 3), "exterior": str(w.WallType.Function) == "Exterior"})
    for cat, key in ((DB.BuiltInCategory.OST_Doors, "puertas"), (DB.BuiltInCategory.OST_Windows, "ventanas")):
        for i in DB.FilteredElementCollector(D).OfCategory(cat).WhereElementIsNotElementType().ToElements():
            b = i.get_BoundingBox(None)
            if not _inside(b, xmin, xmax, ymin, ymax): continue
            s = i.Symbol
            def dim(bips):
                for bip in bips:
                    p = s.get_Parameter(bip) or i.get_Parameter(bip)
                    if p and p.HasValue and p.AsDouble() > 0: return round(p.AsDouble() * M, 2)
                return None
            wdt = dim((DB.BuiltInParameter.DOOR_WIDTH, DB.BuiltInParameter.WINDOW_WIDTH, DB.BuiltInParameter.FAMILY_WIDTH_PARAM, DB.BuiltInParameter.FURNITURE_WIDTH))
            hgt = dim((DB.BuiltInParameter.DOOR_HEIGHT, DB.BuiltInParameter.WINDOW_HEIGHT, DB.BuiltInParameter.FAMILY_HEIGHT_PARAM))
            out[key].append({"familia": _ascii(s.FamilyName), "tipo": _tn(s, DB), "ancho_m": wdt or round((b.Max.X - b.Min.X) * M, 2), "alto_m": hgt or round((b.Max.Z - b.Min.Z) * M, 2), "nivel": lv.get(i.LevelId.IntegerValue, ("?", 0))[0]})
    try:
        from Autodesk.Revit.DB import Architecture as ARCH
        out["escaleras"] = len([s for s in DB.FilteredElementCollector(D).OfClass(ARCH.Stairs).ToElements() if _inside(s.get_BoundingBox(None), xmin, xmax, ymin, ymax)])
    except Exception: pass
    for cat, key in ((DB.BuiltInCategory.OST_StructuralFoundation, "zapatas"), (DB.BuiltInCategory.OST_StructuralColumns, "columnas"), (DB.BuiltInCategory.OST_StructuralFraming, "vigas")):
        for e in DB.FilteredElementCollector(D).OfCategory(cat).WhereElementIsNotElementType().ToElements():
            b = e.get_BoundingBox(None)
            if not _inside(b, xmin, xmax, ymin, ymax): continue
            rec = {"tipo": _tn(e.Symbol, DB) if hasattr(e, "Symbol") else "?", "familia": _ascii(e.Symbol.FamilyName) if hasattr(e, "Symbol") else "?",
                   "caja_m": [round((b.Max.X - b.Min.X) * M, 2), round((b.Max.Y - b.Min.Y) * M, 2), round((b.Max.Z - b.Min.Z) * M, 2)], "z0": round(b.Min.Z * M, 2), "z1": round(b.Max.Z * M, 2)}
            rec["volumen_m3"] = round(_vol(e, DB), 3)
            if key == "vigas":
                try: rec["longitud_m"] = round(e.Location.Curve.Length * M, 2)
                except Exception: rec["longitud_m"] = round(max(rec["caja_m"][0], rec["caja_m"][1]), 2)
            out["estructura"][key].append(rec)
    # estancias: habitaciones si hay; si no, textos de las plantas (nombre + posicion + nivel)
    rooms = [r for r in DB.FilteredElementCollector(D).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType().ToElements() if r.Area > 0 and _inside(r.get_BoundingBox(None), xmin, xmax, ymin, ymax)]
    if rooms:
        for r in rooms:
            out["estancias"].append({"nombre": _ascii(r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString()), "area_m2": round(r.Area * M * M, 2), "nivel": lv.get(r.LevelId.IntegerValue, ("?", 0))[0], "fuente": "habitacion"})
    else:
        for v in DB.FilteredElementCollector(D).OfClass(DB.ViewPlan).ToElements():
            if v.IsTemplate or v.ViewType not in (DB.ViewType.FloorPlan,): continue
            lvn = lv.get(v.GenLevel.Id.IntegerValue, ("?", 0))[0] if v.GenLevel else "?"
            for tn in DB.FilteredElementCollector(D, v.Id).OfClass(DB.TextNote).ToElements():
                c = tn.Coord; x, y = c.X * M, c.Y * M
                if not (xmin <= x <= xmax and ymin <= y <= ymax): continue
                txt = " ".join(_ascii(tn.Text).replace("\r", " ").replace("\n", " ").split())     # saltos de linea del texto -> espacio
                if 1 < len(txt) < 30 and (not any(ch.isdigit() for ch in txt) or "BANO" in txt.upper() or "BA?O" in txt.upper()):   # "1/2 BANO" se conserva
                    out["estancias"].append({"nombre": txt.upper(), "nivel": lvn, "x": round(x, 2), "y": round(y, 2), "fuente": "texto:" + _ascii(v.Name)})
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "built")   # junto al motor, en cualquier equipo
    if not os.path.exists(folder): os.makedirs(folder)
    path = os.path.join(folder, "cantidades_%s.json" % slug)
    with open(path, "w") as f: f.write(json.dumps(out))
    return "cantidades: %d suelos, %d muros, %d puertas, %d ventanas, %d escaleras, %d zapatas, %d columnas, %d vigas, %d estancias -> %s" % (
        len(out["suelos"]), len(out["muros"]), len(out["puertas"]), len(out["ventanas"]), out["escaleras"], len(out["estructura"]["zapatas"]), len(out["estructura"]["columnas"]), len(out["estructura"]["vigas"]), len(out["estancias"]), path)
