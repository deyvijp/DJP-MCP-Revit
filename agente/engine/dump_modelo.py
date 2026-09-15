# -*- coding: utf-8 -*-
"""Vuelca un modelo completo de Revit a JSON para reconstruirlo en OTRA VERSION de Revit.

Motivo: un .rvt nunca baja de version (2025 -> 2024 es imposible). Este par de scripts
(dump_modelo.py + rebuild_modelo.py) hace el traspaso reconstruyendo elementos NATIVOS.

Uso dentro de Revit (execute_revit_code), documento resuelto por titulo:
    import sys; sys.path.append(r"C:\\Users\\deyvi\\Documents\\RevitMCP\\engine")
    D = {d.Title: d for d in uidoc.Application.Application.Documents}["<titulo>"]
    import dump_modelo; reload(dump_modelo)
    print(dump_modelo.dump(D, DB, "<slug>"))

Salida: built/modelo_<slug>.json  (todo ASCII: la n con virgulilla rompe el JSON en IronPython)

Que captura: niveles, rejillas, materiales, tipos de sistema con sus capas, muros, suelos,
cubiertas, puertas, ventanas, familias colocadas (estructura, mobiliario, sanitarios),
escaleras (datos de tramo), barandillas, vistas, hojas, textos y regiones.
Lo que NO captura: cotas (dependen de referencias de geometria; se rehacen), y la geometria
interna de familias cargables (se recargan de la biblioteca de la version destino).
"""
import json, os, math

M = 0.3048  # pies -> metros


def _s(v):
    """Devuelve el texto tal cual; la conversion a unicode la hace _clean() antes de volcar."""
    return v


def _clean(o):
    """Sin cambios en las cadenas: en IronPython `str` ya ES unicode (isinstance(x, str) e
    isinstance(x, unicode) son ambos True), asi que decodificarlas rompe. Solo se conserva
    la funcion por compatibilidad."""
    return o


def _p(xyz):
    # 9 decimales: redondear a 5 (0.01 mm) rompe CurveLoop.Create, cuya tolerancia de
    # vertice es ~1e-6 pies. La geometria debe volcarse casi exacta.
    return [round(xyz.X * M, 9), round(xyz.Y * M, 9), round(xyz.Z * M, 9)]


def _curve(c, DB):
    """Serializa una curva: linea, arco o generica (por teselado)."""
    try:
        if isinstance(c, DB.Line):
            return {"t": "line", "a": _p(c.GetEndPoint(0)), "b": _p(c.GetEndPoint(1))}
        if isinstance(c, DB.Arc):
            return {"t": "arc", "a": _p(c.GetEndPoint(0)), "b": _p(c.GetEndPoint(1)),
                    "m": _p(c.Evaluate(0.5, True))}
    except Exception:
        pass
    try:
        pts = [_p(p) for p in c.Tessellate()]
        return {"t": "poly", "pts": pts}
    except Exception:
        return None


def _param(e, bip, DB, kind="d"):
    try:
        p = e.get_Parameter(bip)
        if p is None or not p.HasValue:
            return None
        if kind == "d":
            return round(p.AsDouble() * M, 5)
        if kind == "i":
            return p.AsInteger()
        if kind == "s":
            return _s(p.AsString() or p.AsValueString())
        if kind == "id":
            v = p.AsElementId()
            return v.Value if v and v.Value > 0 else None
    except Exception:
        return None


def _name(e, DB):
    """Nombre de un TIPO. Element.Name falla en IronPython: se lee por parametro."""
    for bip in ("SYMBOL_NAME_PARAM", "ALL_MODEL_TYPE_NAME"):
        try:
            p = e.get_Parameter(getattr(DB.BuiltInParameter, bip))
            if p is not None and p.HasValue:
                v = p.AsString()
                if v:
                    return _s(v)
        except Exception:
            pass
    # Sin recurrir a Element.Name.GetValue: en IronPython falla siempre y, en un
    # bucle, ese error repetido cerro Revit 2025 (0xc00000fd).
    return None


def _tname(D, e, DB):
    try:
        t = D.GetElement(e.GetTypeId())
        return _s(t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString())
    except Exception:
        return None


def dump(D, DB, slug):
    out = {"slug": slug, "titulo": _s(D.Title), "version_origen": _s(D.Application.VersionNumber)}

    # ---------------------------------------------------------------- niveles y rejillas
    lv = {}
    out["niveles"] = []
    for l in sorted(DB.FilteredElementCollector(D).OfClass(DB.Level), key=lambda x: x.Elevation):
        lv[l.Id.Value] = _s(l.Name)
        out["niveles"].append({"id": l.Id.Value, "nombre": _s(l.Name), "z": round(l.Elevation * M, 4)})
    out["rejillas"] = []
    for g in DB.FilteredElementCollector(D).OfClass(DB.Grid):
        try:
            out["rejillas"].append({"nombre": _s(g.Name), "curva": _curve(g.Curve, DB)})
        except Exception:
            pass

    # ---------------------------------------------------------------- materiales
    out["materiales"] = []
    mat = {}
    for m in DB.FilteredElementCollector(D).OfClass(DB.Material):
        try:
            c = m.Color
            d = {"id": m.Id.Value, "nombre": _s(m.Name), "rgb": [c.Red, c.Green, c.Blue] if c and c.IsValid else None,
                 "transp": m.Transparency, "brillo": m.Shininess}
            try:
                fp = D.GetElement(m.SurfaceForegroundPatternId)
                d["patron"] = _s(fp.Name) if fp else None
            except Exception:
                d["patron"] = None
            mat[m.Id.Value] = d["nombre"]
            out["materiales"].append(d)
        except Exception:
            pass

    # ---------------------------------------------------------------- tipos de sistema con capas
    def capas(t):
        try:
            cs = t.GetCompoundStructure()
            if cs is None:
                return None
            r = []
            for i, l in enumerate(cs.GetLayers()):
                r.append({"e": round(l.Width * M, 5), "mat": mat.get(l.MaterialId.Value),
                          "fun": str(l.Function), "nucleo": cs.IsCoreLayer(i)})
            return r
        except Exception:
            return None

    out["tipos"] = {}
    for clave, cls in (("muro", DB.WallType), ("suelo", DB.FloorType), ("cubierta", DB.RoofType),
                       ("falso_techo", DB.CeilingType)):
        L = []
        for t in DB.FilteredElementCollector(D).OfClass(cls):
            try:
                d = {"nombre": _name(t, DB), "id": t.Id.Value, "capas": capas(t)}
                if clave == "muro":
                    d["clase"] = str(t.Kind)
                    d["ancho"] = round(t.Width * M, 5)
                L.append(d)
            except Exception:
                pass
        out["tipos"][clave] = L

    # ---------------------------------------------------------------- muros
    out["muros"] = []
    for w in DB.FilteredElementCollector(D).OfCategory(DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType():
        try:
            loc = w.Location
            if not isinstance(loc, DB.LocationCurve):
                continue
            wt = D.GetElement(w.GetTypeId())
            d = {"id": w.Id.Value,
                 "tipo": _tname(D, w, DB),
                 "clase": str(wt.Kind) if wt else None,
                 "curva": _curve(loc.Curve, DB),
                 "nivel": lv.get(w.LevelId.Value) if w.LevelId and w.LevelId.Value > 0 else None,
                 "base_off": _param(w, DB.BuiltInParameter.WALL_BASE_OFFSET, DB),
                 "alto": _param(w, DB.BuiltInParameter.WALL_USER_HEIGHT_PARAM, DB),
                 "top_off": _param(w, DB.BuiltInParameter.WALL_TOP_OFFSET, DB),
                 "flip": w.Flipped,
                 "estructural": _param(w, DB.BuiltInParameter.WALL_STRUCTURAL_SIGNIFICANT, DB, "i"),
                 "delimita": _param(w, DB.BuiltInParameter.WALL_ATTR_ROOM_BOUNDING, DB, "i")}
            tid = _param(w, DB.BuiltInParameter.WALL_HEIGHT_TYPE, DB, "id")
            d["nivel_sup"] = lv.get(tid) if tid else None
            # muro cortina: rejilla y tipos de montante/panel
            if wt and str(wt.Kind) == "Curtain":
                try:
                    cg = w.CurtainGrid
                    d["cortina"] = {"u": [round(x * M, 4) for x in list(cg.GetUGridLineIds() and [] or [])],
                                    "n_paneles": cg.NumPanels}
                except Exception:
                    d["cortina"] = {}
            out["muros"].append(d)
        except Exception:
            pass

    # ---------------------------------------------------------------- suelos, cubiertas y falsos techos por boceto
    def perfil(e):
        """Contornos del boceto del elemento (lista de bucles de curvas)."""
        try:
            sk = D.GetElement(e.SketchId)
            if sk is None:
                return None
            loops = []
            for arr in sk.Profile:
                loop = []
                for c in arr:
                    cc = _curve(c, DB)
                    if cc:
                        loop.append(cc)
                if loop:
                    loops.append(loop)
            return loops
        except Exception:
            return None

    for clave, bic in (("suelos", DB.BuiltInCategory.OST_Floors), ("cubiertas", DB.BuiltInCategory.OST_Roofs),
                       ("falsos_techos", DB.BuiltInCategory.OST_Ceilings)):
        L = []
        for e in DB.FilteredElementCollector(D).OfCategory(bic).WhereElementIsNotElementType():
            try:
                b = e.get_BoundingBox(None)
                d = {"id": e.Id.Value, "tipo": _tname(D, e, DB),
                     "nivel": lv.get(e.LevelId.Value) if e.LevelId and e.LevelId.Value > 0 else None,
                     "perfil": perfil(e),
                     "z_sup": round(b.Max.Z * M, 4) if b else None,
                     "caja": [round(b.Min.X * M, 3), round(b.Min.Y * M, 3), round(b.Max.X * M, 3), round(b.Max.Y * M, 3)] if b else None}
                d["offset"] = _param(e, DB.BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM, DB)
                if d["offset"] is None:
                    d["offset"] = _param(e, DB.BuiltInParameter.ROOF_LEVEL_OFFSET_PARAM, DB)
                if d["offset"] is None:
                    d["offset"] = _param(e, DB.BuiltInParameter.CEILING_HEIGHTABOVELEVEL_PARAM, DB)
                L.append(d)
            except Exception:
                pass
        out[clave] = L

    # ---------------------------------------------------------------- carpinteria alojada
    out["huecos"] = []
    for bic, tag in ((DB.BuiltInCategory.OST_Doors, "puerta"), (DB.BuiltInCategory.OST_Windows, "ventana")):
        for e in DB.FilteredElementCollector(D).OfCategory(bic).WhereElementIsNotElementType():
            try:
                loc = e.Location
                pt = loc.Point if isinstance(loc, DB.LocationPoint) else None
                st = D.GetElement(e.GetTypeId())
                bw = DB.BuiltInParameter.DOOR_WIDTH if tag == "puerta" else DB.BuiltInParameter.WINDOW_WIDTH
                bh = DB.BuiltInParameter.DOOR_HEIGHT if tag == "puerta" else DB.BuiltInParameter.WINDOW_HEIGHT
                anc = _param(st, bw, DB) or _param(e, bw, DB)
                alt = _param(st, bh, DB) or _param(e, bh, DB)
                out["huecos"].append({
                    "clase": tag, "id": e.Id.Value,
                    "familia": _s(e.Symbol.Family.Name), "tipo": _tname(D, e, DB),
                    "pt": _p(pt) if pt else None,
                    "host": e.Host.Id.Value if e.Host else None,
                    "nivel": lv.get(e.LevelId.Value) if e.LevelId and e.LevelId.Value > 0 else None,
                    "alfeizar": _param(e, DB.BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM, DB),
                    "flip_cara": e.FacingFlipped, "flip_mano": e.HandFlipped,
                    "ancho": anc, "alto": alt})
            except Exception:
                pass

    # ---------------------------------------------------------------- familias colocadas (no alojadas)
    CATS = [(DB.BuiltInCategory.OST_StructuralColumns, "pilar"), (DB.BuiltInCategory.OST_StructuralFoundation, "zapata"),
            (DB.BuiltInCategory.OST_StructuralFraming, "viga"), (DB.BuiltInCategory.OST_Columns, "pilar_arq"),
            (DB.BuiltInCategory.OST_Furniture, "mobiliario"), (DB.BuiltInCategory.OST_Casework, "carpinteria"),
            (DB.BuiltInCategory.OST_PlumbingFixtures, "sanitario"), (DB.BuiltInCategory.OST_SpecialityEquipment, "equipo"),
            (DB.BuiltInCategory.OST_ElectricalEquipment, "equipo_el"), (DB.BuiltInCategory.OST_GenericModel, "generico"),
            (DB.BuiltInCategory.OST_Site, "emplazamiento"), (DB.BuiltInCategory.OST_Planting, "vegetacion"),
            (DB.BuiltInCategory.OST_Entourage, "entorno")]
    out["familias"] = []
    for bic, tag in CATS:
        for e in DB.FilteredElementCollector(D).OfCategory(bic).WhereElementIsNotElementType():
            try:
                if not isinstance(e, DB.FamilyInstance):
                    continue
                loc = e.Location
                d = {"clase": tag, "id": e.Id.Value, "familia": _s(e.Symbol.Family.Name), "tipo": _tname(D, e, DB),
                     "nivel": lv.get(e.LevelId.Value) if e.LevelId and e.LevelId.Value > 0 else None}
                if isinstance(loc, DB.LocationPoint):
                    d["pt"] = _p(loc.Point)
                    try:
                        d["rot"] = round(math.degrees(loc.Rotation), 4)
                    except Exception:
                        d["rot"] = 0.0
                elif isinstance(loc, DB.LocationCurve):
                    d["curva"] = _curve(loc.Curve, DB)
                d["off_base"] = _param(e, DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM, DB)
                d["z_base"] = _param(e, DB.BuiltInParameter.FAMILY_BASE_LEVEL_OFFSET_PARAM, DB)
                d["z_top"] = _param(e, DB.BuiltInParameter.FAMILY_TOP_LEVEL_OFFSET_PARAM, DB)
                bl = _param(e, DB.BuiltInParameter.FAMILY_BASE_LEVEL_PARAM, DB, "id")
                tl = _param(e, DB.BuiltInParameter.FAMILY_TOP_LEVEL_PARAM, DB, "id")
                d["nivel_base"] = lv.get(bl) if bl else None
                d["nivel_top"] = lv.get(tl) if tl else None
                b = e.get_BoundingBox(None)
                if b:
                    d["caja"] = [round(b.Min.X * M, 3), round(b.Min.Y * M, 3), round(b.Min.Z * M, 3),
                                 round(b.Max.X * M, 3), round(b.Max.Y * M, 3), round(b.Max.Z * M, 3)]
                try:
                    fo = e.FacingOrientation
                    d["facing"] = [round(fo.X, 4), round(fo.Y, 4)]
                except Exception:
                    pass
                out["familias"].append(d)
            except Exception:
                pass

    # ---------------------------------------------------------------- escaleras y barandillas
    out["escaleras"] = []
    for s in DB.FilteredElementCollector(D).OfCategory(DB.BuiltInCategory.OST_Stairs).WhereElementIsNotElementType():
        try:
            d = {"id": s.Id.Value, "tipo": _tname(D, s, DB),
                 "nivel_base": lv.get(s.get_Parameter(DB.BuiltInParameter.STAIRS_BASE_LEVEL_PARAM).AsElementId().Value),
                 "nivel_top": lv.get(s.get_Parameter(DB.BuiltInParameter.STAIRS_TOP_LEVEL_PARAM).AsElementId().Value),
                 "contrahuellas": s.ActualRisersNumber,
                 "alto_ch": round(s.ActualRiserHeight * M, 4),
                 "huella": round(s.ActualTreadDepth * M, 4),
                 "ancho": round(s.ActualRunWidth * M, 4) if hasattr(s, "ActualRunWidth") else None,
                 "tramos": []}
            for rid in s.GetStairsRuns():
                r = D.GetElement(rid)
                try:
                    p = r.GetStairsPath()
                    cs = [_curve(c, DB) for c in p]
                    d["tramos"].append({"curvas": [c for c in cs if c],
                                        "ancho": round(r.ActualRunWidth * M, 4),
                                        "z": round(r.BaseElevation * M, 4),
                                        "contrahuellas": r.ActualRisersNumber})
                except Exception:
                    pass
            out["escaleras"].append(d)
        except Exception:
            pass

    out["barandillas"] = []
    for r in DB.FilteredElementCollector(D).OfCategory(DB.BuiltInCategory.OST_StairsRailing).WhereElementIsNotElementType():
        try:
            d = {"id": r.Id.Value, "tipo": _tname(D, r, DB),
                 "nivel": lv.get(r.LevelId.Value) if r.LevelId and r.LevelId.Value > 0 else None,
                 "host": r.HostId.Value if hasattr(r, "HostId") and r.HostId and r.HostId.Value > 0 else None,
                 "curvas": []}
            try:
                for c in r.GetPath():
                    cc = _curve(c, DB)
                    if cc:
                        d["curvas"].append(cc)
            except Exception:
                pass
            out["barandillas"].append(d)
        except Exception:
            pass

    # ---------------------------------------------------------------- vistas, hojas y anotacion
    out["vistas"] = []
    vid = {}
    for v in DB.FilteredElementCollector(D).OfClass(DB.View):
        try:
            if v.IsTemplate:
                continue
            tp = str(v.ViewType)
            if tp not in ("FloorPlan", "CeilingPlan", "EngineeringPlan", "Section", "Elevation", "ThreeD", "Detail", "DraftingView"):
                continue
            d = {"id": v.Id.Value, "nombre": _s(v.Name), "tipo": tp, "escala": v.Scale,
                 "detalle": str(v.DetailLevel), "estilo": str(v.DisplayStyle),
                 "disciplina": str(v.Discipline) if hasattr(v, "Discipline") else None}
            try:
                d["nivel"] = lv.get(v.GenLevel.Id.Value) if v.GenLevel else None
            except Exception:
                d["nivel"] = None
            try:
                cb = v.CropBox
                d["crop"] = {"activo": v.CropBoxActive,
                             "min": _p(cb.Min), "max": _p(cb.Max),
                             "origen": _p(cb.Transform.Origin),
                             "bx": [round(cb.Transform.BasisX.X, 6), round(cb.Transform.BasisX.Y, 6), round(cb.Transform.BasisX.Z, 6)],
                             "by": [round(cb.Transform.BasisY.X, 6), round(cb.Transform.BasisY.Y, 6), round(cb.Transform.BasisY.Z, 6)],
                             "bz": [round(cb.Transform.BasisZ.X, 6), round(cb.Transform.BasisZ.Y, 6), round(cb.Transform.BasisZ.Z, 6)]}
            except Exception:
                d["crop"] = None
            vid[v.Id.Value] = d["nombre"]
            out["vistas"].append(d)
        except Exception:
            pass

    out["hojas"] = []
    for s in DB.FilteredElementCollector(D).OfClass(DB.ViewSheet):
        try:
            d = {"numero": _s(s.SheetNumber), "nombre": _s(s.Name), "vistas": []}
            tb = DB.FilteredElementCollector(D, s.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).FirstElement()
            if tb:
                d["cajetin_familia"] = _s(tb.Symbol.Family.Name)
                d["cajetin_tipo"] = _tname(D, tb, DB)
            for vpid in s.GetAllViewports():
                vp = D.GetElement(vpid)
                d["vistas"].append({"vista": vid.get(vp.ViewId.Value), "centro": _p(vp.GetBoxCenter())})
            out["hojas"].append(d)
        except Exception:
            pass

    out["textos"] = []
    for t in DB.FilteredElementCollector(D).OfClass(DB.TextNote):
        try:
            tt = D.GetElement(t.GetTypeId())
            out["textos"].append({"vista": vid.get(t.OwnerViewId.Value), "pt": _p(t.Coord),
                                  "txt": _s(t.Text), "tipo": _tname(D, t, DB),
                                  "ancho": round(t.Width * M, 4),
                                  "tam": _param(tt, DB.BuiltInParameter.TEXT_SIZE, DB)})
        except Exception:
            pass

    out["regiones"] = []
    for r in DB.FilteredElementCollector(D).OfClass(DB.FilledRegion):
        try:
            loops = []
            for cl in r.GetBoundaries():
                loop = [_curve(c, DB) for c in cl]
                loops.append([c for c in loop if c])
            out["regiones"].append({"vista": vid.get(r.OwnerViewId.Value), "tipo": _tname(D, r, DB), "bucles": loops})
        except Exception:
            pass

    out["resumen"] = {k: len(out[k]) for k in ("niveles", "rejillas", "materiales", "muros", "suelos", "cubiertas",
                                                "falsos_techos", "huecos", "familias", "escaleras", "barandillas",
                                                "vistas", "hojas", "textos", "regiones") if k in out}
    here = os.path.dirname(os.path.abspath(__file__))
    d = os.path.join(here, "built")
    if not os.path.isdir(d):
        os.makedirs(d)
    p = os.path.join(d, "modelo_%s.json" % slug)
    def _dflt(o):
        # ElementId.Value es Int64 en Revit 2024+: IronPython no serializa long
        try:
            return int(o)
        except Exception:
            return str(o)
    # ensure_ascii=True revienta en IronPython con acentos (json intenta s.decode('utf-8')
    # sobre una cadena que ya es unicode y falla con "unknown codec ... code page").
    # Se escribe el archivo en UTF-8 con ensure_ascii=False.
    import codecs
    f = codecs.open(p, "w", "utf-8")
    try:
        f.write(json.dumps(out, ensure_ascii=False, default=_dflt))
    finally:
        f.close()
    return "%s -> %s" % (out["resumen"], p)
