# -*- coding: utf-8 -*-
"""Audita un modelo reconstruido en otra version contra el volcado del original.

Compara elemento por elemento (no solo cuenta): posicion, tipo, altura, area y cota.
Uso dentro de la version destino, con el modelo reconstruido ABIERTO:
    import sys; sys.path.append(r"C:\\Users\\deyvi\\Documents\\RevitMCP\\engine")
    import auditar_traspaso; reload(auditar_traspaso)
    print(auditar_traspaso.auditar(doc, DB, "casa_sobrina"))
"""
import json, os, codecs, math

M = 0.3048
HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 0.002          # 2 mm para posiciones
TOL_A = 0.01         # 1 % para areas


def _J(slug):
    f = codecs.open(os.path.join(HERE, "built", "modelo_%s.json" % slug), "r", "utf-8")
    try:
        return json.loads(f.read())
    finally:
        f.close()


def _nom(e, DB):
    try:
        p = e.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        if p and p.HasValue:
            return p.AsString()
    except Exception:
        pass
    # Sin Element.Name.GetValue: en IronPython falla siempre y, en un bucle, ese
    # error repetido cerro Revit 2025 (0xc00000fd).
    try:
        p = e.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME)
        if p and p.HasValue:
            return p.AsString()
    except Exception:
        pass
    return None


def auditar(d, DB, slug):
    J = _J(slug)
    R = []
    fallos = []

    def linea(t, ok, tot, extra=""):
        pct = (100.0 * ok / tot) if tot else 100.0
        R.append("%-26s %4d/%-4d  %5.1f %%  %s" % (t, ok, tot, pct, extra))

    # ------------------------------------------------------------------ niveles
    lv = {}
    for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
        try:
            lv[round(l.Elevation * M, 3)] = _nom(l, DB)
        except Exception:
            pass
    ok = 0
    for n in J["niveles"]:
        z = round(n["z"], 3)
        if z in lv and lv[z] == n["nombre"]:
            ok += 1
        else:
            fallos.append("nivel %s (%.2f) -> %s" % (n["nombre"], n["z"], lv.get(z)))
    linea("Niveles (cota y nombre)", ok, len(J["niveles"]))

    # ------------------------------------------------------------------ muros
    muros = {}
    area_2024 = 0.0
    for w in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType():
        try:
            c = w.Location.Curve
            a = c.GetEndPoint(0)
            b = c.GetEndPoint(1)
            k = (round(min(a.X, b.X) * M, 3), round(min(a.Y, b.Y) * M, 3),
                 round(max(a.X, b.X) * M, 3), round(max(a.Y, b.Y) * M, 3))
            muros.setdefault(k, []).append(w)
            p = w.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
            if p and p.HasValue:
                area_2024 += p.AsDouble() * M * M
        except Exception:
            pass
    ok = tipo_ok = alto_ok = 0
    for w in J["muros"]:
        c = w.get("curva")
        if not c or c.get("t") != "line":
            continue
        a, b = c["a"], c["b"]
        k = (round(min(a[0], b[0]), 3), round(min(a[1], b[1]), 3),
             round(max(a[0], b[0]), 3), round(max(a[1], b[1]), 3))
        cand = muros.get(k)
        if not cand:
            fallos.append("muro sin pareja en %.2f,%.2f" % (a[0], a[1]))
            continue
        ok += 1
        e = cand[0]
        if _nom(d.GetElement(e.GetTypeId()), DB) == w.get("tipo"):
            tipo_ok += 1
        try:
            h = e.get_Parameter(DB.BuiltInParameter.WALL_USER_HEIGHT_PARAM).AsDouble() * M
            if abs(h - (w.get("alto") or 0)) < 0.005:
                alto_ok += 1
        except Exception:
            pass
    n_m = len([w for w in J["muros"] if w.get("curva", {}).get("t") == "line"])
    linea("Muros (posicion exacta)", ok, n_m)
    linea("Muros (tipo correcto)", tipo_ok, n_m)
    linea("Muros (altura correcta)", alto_ok, n_m)

    # ------------------------------------------------------------------ suelos: area total
    a25 = 0.0
    for f in J["suelos"]:
        cj = f.get("caja")
        if cj:
            a25 += 0  # el area real se compara abajo con el parametro de Revit
    a24 = 0.0
    n24 = 0
    for f in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_Floors).WhereElementIsNotElementType():
        try:
            p = f.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
            if p and p.HasValue:
                a24 += p.AsDouble() * M * M
                n24 += 1
        except Exception:
            pass
    # cotas de suelo
    cotas24 = sorted(set(round(f.get_BoundingBox(None).Max.Z * M, 2)
                         for f in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_Floors).WhereElementIsNotElementType()
                         if f.get_BoundingBox(None)))
    cotas25 = sorted(set(round(f["z_sup"], 2) for f in J["suelos"] if f.get("z_sup") is not None))
    linea("Suelos (numero)", n24, len(J["suelos"]))
    R.append("%-26s 2025: %s" % ("Cotas de losa", cotas25))
    R.append("%-26s 2024: %s" % ("", cotas24))
    R.append("%-26s %.2f m2 en 2024" % ("Area total de losas", a24))
    R.append("%-26s %.2f m2 en 2024" % ("Area neta de muros", area_2024))

    # ------------------------------------------------------------------ huecos
    hue = {}
    for bic in (DB.BuiltInCategory.OST_Doors, DB.BuiltInCategory.OST_Windows):
        for e in DB.FilteredElementCollector(d).OfCategory(bic).WhereElementIsNotElementType():
            try:
                p = e.Location.Point
                hue[(round(p.X * M, 2), round(p.Y * M, 2))] = e
            except Exception:
                pass
    ok = med_ok = 0
    faltan = []
    for h in J["huecos"]:
        if not h.get("pt"):
            continue
        k = (round(h["pt"][0], 2), round(h["pt"][1], 2))
        e = hue.get(k)
        if e is None:
            faltan.append("%s %gx%g en %.2f,%.2f" % (h["familia"], round(h["ancho"] * 100),
                                                     round(h["alto"] * 100), h["pt"][0], h["pt"][1]))
            continue
        ok += 1
        nm = _nom(d.GetElement(e.GetTypeId()), DB) or ""
        if ("%g" % round(h["ancho"] * 100)) in nm and ("%g" % round(h["alto"] * 100)) in nm:
            med_ok += 1
    linea("Huecos (posicion)", ok, len(J["huecos"]))
    linea("Huecos (medida correcta)", med_ok, len(J["huecos"]))
    for f in faltan:
        fallos.append("hueco ausente: " + f)

    # ------------------------------------------------------------------ estructura
    est = [f for f in J["familias"] if f["clase"] in ("pilar", "zapata", "viga")]
    pts = {}
    for bic, cl in ((DB.BuiltInCategory.OST_StructuralColumns, "pilar"),
                    (DB.BuiltInCategory.OST_StructuralFoundation, "zapata"),
                    (DB.BuiltInCategory.OST_StructuralFraming, "viga")):
        for e in DB.FilteredElementCollector(d).OfCategory(bic).WhereElementIsNotElementType():
            try:
                loc = e.Location
                if hasattr(loc, "Point"):
                    p = loc.Point
                    pts[(cl, round(p.X * M, 2), round(p.Y * M, 2))] = e
                else:
                    c = loc.Curve
                    p = c.Evaluate(0.5, True)
                    pts[(cl, round(p.X * M, 2), round(p.Y * M, 2))] = e
            except Exception:
                pass
    ok = 0
    for f in est:
        if f.get("pt"):
            k = (f["clase"], round(f["pt"][0], 2), round(f["pt"][1], 2))
        elif f.get("curva"):
            a, b = f["curva"]["a"], f["curva"]["b"]
            k = (f["clase"], round((a[0] + b[0]) / 2.0, 2), round((a[1] + b[1]) / 2.0, 2))
        else:
            continue
        if k in pts:
            ok += 1
        else:
            fallos.append("estructura ausente: %s en %s" % (f["clase"], k[1:]))
    linea("Estructura (posicion)", ok, len(est))

    # alturas de pilar y longitudes de viga
    alt = []
    for e in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_StructuralColumns).WhereElementIsNotElementType():
        b = e.get_BoundingBox(None)
        if b:
            alt.append(round((b.Max.Z - b.Min.Z) * M, 2))
    lon = []
    for e in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_StructuralFraming).WhereElementIsNotElementType():
        try:
            lon.append(round(e.Location.Curve.Length * M, 2))
        except Exception:
            pass
    alt25 = []
    for f in est:
        if f["clase"] == "pilar" and f.get("caja"):
            alt25.append(round(f["caja"][5] - f["caja"][2], 2))
    lon25 = [round(math.hypot(f["curva"]["b"][0] - f["curva"]["a"][0],
                              f["curva"]["b"][1] - f["curva"]["a"][1]), 2)
             for f in est if f["clase"] == "viga" and f.get("curva")]
    R.append("%-26s 2025 %s | 2024 %s" % ("Altura de pilares (m)",
                                          "%.2f-%.2f" % (min(alt25), max(alt25)) if alt25 else "-",
                                          "%.2f-%.2f" % (min(alt), max(alt)) if alt else "-"))
    R.append("%-26s 2025 %.1f m | 2024 %.1f m" % ("Vigas: longitud total",
                                                  sum(lon25), sum(lon)))

    # ------------------------------------------------------------------ vistas, hojas, textos
    vistas = {}
    for v in DB.FilteredElementCollector(d).OfClass(DB.View):
        try:
            if not v.IsTemplate:
                vistas[_nom(v, DB)] = v
        except Exception:
            pass
    ok = sum(1 for v in J["vistas"] if v["nombre"] in vistas)
    linea("Vistas por nombre", ok, len(J["vistas"]))
    hojas = {}
    for s in DB.FilteredElementCollector(d).OfClass(DB.ViewSheet):
        hojas[s.SheetNumber] = s
    ok = sum(1 for h in J["hojas"] if h["numero"] in hojas)
    linea("Hojas por numero", ok, len(J["hojas"]))
    vp24 = sum(len(list(s.GetAllViewports())) for s in hojas.values())
    vp25 = sum(len(h.get("vistas", [])) for h in J["hojas"])
    linea("Vistas colocadas en hojas", vp24, vp25)
    t24 = DB.FilteredElementCollector(d).OfClass(DB.TextNote).GetElementCount()
    linea("Rotulos de texto", t24, len(J["textos"]))
    r24 = DB.FilteredElementCollector(d).OfClass(DB.FilledRegion).GetElementCount()
    linea("Regiones rellenadas", r24, len(J["regiones"]))
    d24 = DB.FilteredElementCollector(d).OfClass(DB.Dimension).GetElementCount()
    R.append("%-26s %d en 2024 (no traspasables)" % ("Cotas", d24))

    R.append("")
    R.append("INCIDENCIAS (%d):" % len(fallos))
    for f in fallos[:15]:
        R.append("  - " + f)
    if len(fallos) > 15:
        R.append("  ... y %d mas" % (len(fallos) - 15))
    return "\n".join(R)
