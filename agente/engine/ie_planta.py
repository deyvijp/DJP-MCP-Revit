# -*- coding: utf-8 -*-
"""Planta de luminarias del estudio, generada sobre el modelo (IronPython, en Revit).

    import ie_planta
    r = ie_planta.luminarias(doc, DB, app, nivel_nombre="Nivel 1", panel="PA")

Que hace: carga las familias IE (ie_familias), calcula las salidas con ie_reglas,
coloca luminarias, abanicos, apliques e interruptores como elementos reales
(categoria, altura y circuito en parametros), dibuja el cableado como arcos de
detalle y la letra S de cada interruptor, y deja una vista de planta
"IE Luminarias <nivel>" con el corte a 2.50 m (si no, lo que cuelga del techo no
se ve: Revit no dibuja lo que queda por encima del plano de corte).
"""
import math
import os
import sys

FT = 1.0 / 0.3048
M = 0.3048
CORTE_M = 2.50      # plano de corte de la vista IE: por encima de luces (2.44) y bajo el techo
PREFIJO_VISTA = "IE Luminarias "
PREFIJO_TOMAS = "IE Tomacorrientes "
PREFIJO_AIRES = "IE A-A "
CORTE_AIRES_M = 2.50
CORTE_TOMAS_M = 1.20    # las tomas van a 0.30: se ven con el corte normal de la planta


def _carpeta_familias(app):
    return os.path.join(os.environ.get("APPDATA", ""), "Pascore", "familias", app.VersionNumber, "IE")


def _habitaciones(doc, DB, nivel):
    out = []
    for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType():
        if r.Area <= 0 or r.Level is None or r.Level.Id != nivel.Id:
            continue
        bb = r.get_BoundingBox(None)
        out.append({"id": r.Id, "nombre": r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString(), "numero": r.Number,
                    "nivel": nivel.Name, "area_m2": r.Area * M * M,
                    "alto_m": r.get_Parameter(DB.BuiltInParameter.ROOM_HEIGHT).AsDouble() * M,
                    "caja": [bb.Min.X * M, bb.Min.Y * M, bb.Max.X * M, bb.Max.Y * M], "elemento": r})
    return out


def _puertas(doc, DB, nivel):
    out = []
    for p in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Doors).WhereElementIsNotElementType():
        if p.Host is None or p.Host.LevelId != nivel.Id:
            continue
        loc = p.Location.Point
        w = p.Symbol.get_Parameter(DB.BuiltInParameter.DOOR_WIDTH)
        fase = doc.GetElement(p.CreatedPhaseId)
        try:
            de, a = p.FromRoom[fase], p.ToRoom[fase]
        except Exception:
            de = a = None
        nombre = lambda r: r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString() if r else None
        out.append({"id": p.Id, "x": loc.X * M, "y": loc.Y * M, "ancho": (w.AsDouble() * M) if w else 0.8,
                    "frente": [p.FacingOrientation.X, p.FacingOrientation.Y], "mano": [p.HandOrientation.X, p.HandOrientation.Y],
                    "de": nombre(de), "a": nombre(a)})
    return out


def _lavabo(doc, DB, hab):
    """Centro del lavamanos del bano y el muro al que se pega (para el aplique)."""
    x0, y0, x1, y1 = hab["caja"]
    for e in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_PlumbingFixtures).WhereElementIsNotElementType():
        n = (e.Symbol.FamilyName or "").lower()
        if not any(k in n for k in ("lav", "sink", "fregadero", "basin")):
            continue
        bb = e.get_BoundingBox(None)
        cx, cy = (bb.Min.X + bb.Max.X) / 2 * M, (bb.Min.Y + bb.Max.Y) / 2 * M
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            # muro mas cercano de la caja de la habitacion
            d = [(cx - x0, (x0, cy), 0.0), (x1 - cx, (x1, cy), math.pi), (cy - y0, (cx, y0), math.pi / 2), (y1 - cy, (cx, y1), -math.pi / 2)]
            dist, (px, py), giro = min(d, key=lambda t: t[0])
            return {"x": px, "y": py, "giro": giro}
    return None


def _poligono(r, DB):
    """Contorno de la habitacion en metros (el lazo mas largo)."""
    try:
        lazos = r.GetBoundarySegments(DB.SpatialElementBoundaryOptions())
    except Exception:
        return None
    mejor = None
    for lazo in lazos or []:
        pts = [(sg.GetCurve().GetEndPoint(0).X * M, sg.GetCurve().GetEndPoint(0).Y * M) for sg in lazo]
        if pts and (mejor is None or len(pts) > len(mejor)):
            mejor = pts
    return mejor


OCULTAR = ("OST_Dimensions", "OST_Grids", "OST_Sections", "OST_Elev", "OST_Callouts",
           "OST_DoorTags", "OST_WindowTags", "OST_Viewers", "OST_ReferencePoints",
           "OST_RoomSeparationLines")


def _ocultar(v, DB):
    for nombre_cat in OCULTAR:
        bic = getattr(DB.BuiltInCategory, nombre_cat, None)
        if bic is None:
            continue
        try:
            v.SetCategoryHidden(DB.ElementId(bic), True)
        except Exception:
            pass


def _vista(doc, DB, nivel, prefijo=PREFIJO_VISTA, corte=None):
    nombre = prefijo + nivel.Name
    for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if v.Name == nombre:
            _ocultar(v, DB)          # tambien al reutilizarla: antes solo al crearla
            return v, False
    import exportar
    base = exportar.plano_principal(doc, DB, nivel)
    if base is None:
        base = [v for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan)
                if not v.IsTemplate and v.ViewType == DB.ViewType.FloorPlan and v.GenLevel and v.GenLevel.Id == nivel.Id][0]
    v = doc.GetElement(base.Duplicate(DB.ViewDuplicateOption.WithDetailing))
    v.Name = nombre
    v.Scale = 50
    if corte:
        vr = v.GetViewRange()
        vr.SetOffset(DB.PlanViewPlane.TopClipPlane, (corte + 0.10) * FT)
        vr.SetOffset(DB.PlanViewPlane.CutPlane, corte * FT)
        v.SetViewRange(vr)
    v.CropBoxVisible = False
    _ocultar(v, DB)
    return v, True


TIPO_TEXTO = "IE Texto"
ESTILO_CABLEADO = "IE Cableado"


def _tipo_texto(doc, DB):
    """Tipo de texto propio (copia del mas pequeno del proyecto): permite borrar
    luego solo los rotulos que puso Pascore."""
    tipos = list(DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType))
    for t in tipos:
        p = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        if p and p.AsString() == TIPO_TEXTO:
            return t
    def tam(t):
        p = t.get_Parameter(DB.BuiltInParameter.TEXT_SIZE)
        return p.AsDouble() if p else 1.0
    return min(tipos, key=tam).Duplicate(TIPO_TEXTO)


def _estilo_cableado(doc, DB):
    """Subcategoria de Lineas «IE Cableado»: todo el cableado va con ella."""
    lineas = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
    # buscar por nombre recorriendo: get_Item(nombre) falla con la subcategoria recien creada
    for sub in lineas.SubCategories:
        if sub.Name == ESTILO_CABLEADO:
            return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)
    sub = doc.Settings.Categories.NewSubcategory(lineas, ESTILO_CABLEADO)
    sub.SetLineWeight(1, DB.GraphicsStyleType.Projection)
    return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)


def _arco(DB, vista, doc, x0, y0, x1, y1, comba=0.18):
    """Arco de detalle entre dos puntos (el cableado 'en curvas' del estudio)."""
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    if d < 0.05:
        return None
    nx, ny = -dy / d, dx / d
    mx, my = (x0 + x1) / 2 + nx * comba * min(1.0, d / 1.5), (y0 + y1) / 2 + ny * comba * min(1.0, d / 1.5)
    arco = DB.Arc.Create(DB.XYZ(x0 * FT, y0 * FT, 0), DB.XYZ(x1 * FT, y1 * FT, 0), DB.XYZ(mx * FT, my * FT, 0))
    c = doc.Create.NewDetailCurve(vista, arco)
    c.LineStyle = _estilo_cableado(doc, DB)
    return c


def _sitio_rotulo(tramo, ocupado, simbolos_xy, alto_linea, ancho_car, lineas=4, caracteres=18):
    """Donde poner el rotulo de 4 lineas de un circuito sin pisar otros rotulos ni
    simbolos: se prueban puntos a lo largo del retorno al panel y a ambos lados;
    gana el primero libre (o el que menos pisa). Anota su caja en `ocupado`."""
    (ax, ay), (bx, by) = tramo
    w, h = caracteres * ancho_car, lineas * alto_linea
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    candidatos = []
    for t in (0.5, 0.3, 0.7, 0.15, 0.85, 0.0):
        px, py = ax + dx * t, ay + dy * t
        for lado in (1, -1):
            for sep in (0.15, 0.45, 0.8):
                ox, oy = px + nx * lado * sep, py + ny * lado * sep
                # la caja crece hacia el lado del desplazamiento
                x0 = ox if nx * lado >= 0 else ox - w
                y1 = oy + h if ny * lado >= 0 else oy
                candidatos.append((x0, y1 - h, x0 + w, y1))
    def pisa(c):
        x0, y0, x1, y1 = c
        n = sum(1 for (a0, b0, a1, b1) in ocupado if not (x1 < a0 or a1 < x0 or y1 < b0 or b1 < y0))
        n += sum(1 for (sx, sy) in simbolos_xy if x0 - 0.2 <= sx <= x1 + 0.2 and y0 - 0.2 <= sy <= y1 + 0.2)
        return n
    mejor = min(candidatos, key=pisa)
    if pisa(mejor) > 0:
        # todos chocan (varios retornos cortos junto al panel): se apila hacia abajo
        # hasta encontrar hueco, como se apilan los rotulos en el juego de referencia
        x0, y0, x1, y1 = mejor
        for k in range(1, 14):
            for signo in (-1, 1):
                c = (x0, y0 + signo * k * h * 1.15, x1, y1 + signo * k * h * 1.15)
                if pisa(c) == 0:
                    ocupado.append(c)
                    return c[0], c[3]
    ocupado.append(mejor)
    return mejor[0], mejor[3]      # esquina superior izquierda = punto de insercion del texto


FAMILIA = {"evaporadora": "IE Evaporadora", "condensadora": "IE Condensadora", "luz_techo": "IE Luz de techo", "abanico": "IE Abanico con luz", "luz_pared": "IE Luz de pared",
           "interruptor": "IE Interruptor", "panel": "IE Panel", "toma": "IE Tomacorriente 120V",
           "toma_meseta": "IE Tomacorriente 120V", "toma_gfci": "IE Tomacorriente 120V",
           "toma_nevera": "IE Tomacorriente 120V", "toma_wp": "IE Tomacorriente 120V",
           "toma_lavadora": "IE Tomacorriente 120V", "toma_240": "IE Tomacorriente 240V"}
AUXILIARES = ("interruptor",)      # se conectan a la salida mas cercana de su habitacion


def _etiqueta(s):
    """El texto que el estudio pone junto al simbolo (S, S2, SM, GFCI, NEV, LS, WP)."""
    if s["tipo"] == "interruptor":
        return "S" if s.get("vias", 1) == 1 else "S%d" % s["vias"]
    return s.get("prefijo") or ""


def _panel_existente(doc, DB, panel):
    """Donde esta ya el panel de ese proyecto (x, y en metros), si existe."""
    for e in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_ElectricalEquipment).WhereElementIsNotElementType():
        try:
            if e.Symbol.FamilyName == "IE Panel":
                p = e.Location.Point
                return (p.X * M, p.Y * M)
        except Exception:
            pass
    return None


def _generar(doc, DB, app, nivel, panel, salidas, prefijo_vista, corte, habs, exportar_png=None, titulo_transaccion="Pascore: planta electrica", panel_xy=None):
    """Coloca las salidas, dibuja el cableado y deja la vista lista. Devuelve el resumen."""
    import ie_familias, ie_reglas
    rutas = ie_familias.crear(app, DB, _carpeta_familias(app))
    res = {"nivel": nivel.Name, "habitaciones": len(habs), "salidas": len(salidas), "colocadas": 0, "cables": 0}

    def _con_area():
        return sorted(int(r.Id.Value) for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms)
                      .WhereElementIsNotElementType() if r.Area > 0)
    antes = _con_area()

    t = DB.Transaction(doc, titulo_transaccion)
    t.Start()
    try:
        simbolos = ie_familias.cargar(doc, DB, rutas)
        vista, nueva = _vista(doc, DB, nivel, prefijo_vista, corte)
        estilo = _estilo_cableado(doc, DB)
        tipo_texto = _tipo_texto(doc, DB)
        # Borrar SOLO lo de esta vista: los elementos IE que ya estan dibujados en ella
        # (cada plano tiene los suyos) y las lineas y textos propios. Nunca «todas las
        # curvas de la vista»: las separaciones de habitacion tambien son CurveElement
        # y borrarlas deshizo 9 habitaciones de la Casa 4 (2026-09-13).
        for cat in (DB.BuiltInCategory.OST_LightingFixtures, DB.BuiltInCategory.OST_ElectricalFixtures,
                    DB.BuiltInCategory.OST_ElectricalEquipment):
            for e in list(DB.FilteredElementCollector(doc, vista.Id).OfCategory(cat).WhereElementIsNotElementType()):
                if e.Symbol.FamilyName.startswith("IE "):
                    doc.Delete(e.Id)
        for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.CurveElement)):
            if isinstance(e, DB.DetailCurve) and e.LineStyle is not None and e.LineStyle.Id == estilo.Id:
                doc.Delete(e.Id)
        for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.TextNote)):
            if e.GetTypeId() == tipo_texto.Id:
                doc.Delete(e.Id)

        colocadas = []
        for s in salidas:
            x, y, giro = s["x"], s["y"], s.get("giro", 0.0)
            if s["tipo"] == "luz_pared":
                hab = [h for h in habs if h["nombre"] == s["habitacion"]][0]
                lav = _lavabo(doc, DB, hab)
                if lav is None:
                    continue
                x, y, giro = lav["x"], lav["y"], lav["giro"]
                x += 0.20 * math.cos(giro + math.pi / 2); y += 0.20 * math.sin(giro + math.pi / 2)
            inst = doc.Create.NewFamilyInstance(DB.XYZ(x * FT, y * FT, 0), simbolos[FAMILIA[s["tipo"]]], nivel,
                                                DB.Structure.StructuralType.NonStructural)
            if giro:
                eje = DB.Line.CreateBound(DB.XYZ(x * FT, y * FT, 0), DB.XYZ(x * FT, y * FT, 1))
                DB.ElementTransformUtils.RotateElement(doc, inst.Id, eje, giro)
            alto = s.get("altura") or 0.0
            p = inst.get_Parameter(DB.BuiltInParameter.INSTANCE_ELEVATION_PARAM)
            if p and not p.IsReadOnly:
                p.Set(min(alto, (corte or CORTE_M) - 0.05) * FT)
            for nombre, valor in (("Circuito", "%s-%02d" % (panel, s.get("circuito", 0))), ("Panel", panel),
                                  ("Prefijo", _etiqueta(s))):
                q = inst.LookupParameter(nombre)
                if q and not q.IsReadOnly:
                    q.Set(valor)
            s["_x"], s["_y"] = x, y
            colocadas.append(s)
            if s["tipo"] == "panel":
                DB.TextNote.Create(doc, vista.Id, DB.XYZ((x + 0.30) * FT, (y + 0.45) * FT, 0), "PANEL " + panel[-1], tipo_texto.Id)
            elif _etiqueta(s):
                tx = x + 0.22 * math.cos(giro + math.pi / 2)
                ty = y + 0.22 * math.sin(giro + math.pi / 2)
                DB.TextNote.Create(doc, vista.Id, DB.XYZ(tx * FT, ty * FT, 0), _etiqueta(s), tipo_texto.Id)
        res["colocadas"] = len(colocadas)

        # Cableado: los auxiliares (interruptores) a la salida mas cercana de su
        # habitacion; el resto del circuito con el arbol de expansion minima (el
        # tendido mas corto); y el retorno al panel con flecha y el rotulo de 4
        # lineas «PA-01 / PANEL A / Tuberia Electrica / O 1/2" PVC».
        cables = 0
        propios = [(s["_x"], s["_y"]) for s in colocadas if s["tipo"] == "panel"]
        panel_xy = propios[0] if propios else panel_xy
        if panel_xy is None:
            panel_xy = (habs[0]["caja"][0], habs[0]["caja"][1])
        tam = tipo_texto.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * vista.Scale
        alto_linea, ancho_car = tam * 1.7, tam * 0.9
        simbolos_xy = [(s["_x"], s["_y"]) for s in colocadas]
        ocupado = [(panel_xy[0] + 0.30, panel_xy[1] + 0.45 - alto_linea, panel_xy[0] + 0.30 + 8 * ancho_car, panel_xy[1] + 0.45)]
        por_circ = {}
        for s in colocadas:
            if s["tipo"] != "panel":
                por_circ.setdefault(s["circuito"], []).append(s)
        comba = [0.18]

        def cable(a, b, k=0.18):
            comba[0] = -comba[0]
            return _arco(DB, vista, doc, a[0], a[1], b[0], b[1], comba=k if comba[0] > 0 else -k)

        for c, lista in sorted(por_circ.items()):
            principales = [s for s in lista if s["tipo"] not in AUXILIARES]
            for aux in [s for s in lista if s["tipo"] in AUXILIARES]:
                propias = [l for l in principales if l["habitacion"] == aux["habitacion"]] or principales
                if not propias:
                    continue
                l = min(propias, key=lambda q: math.hypot(q["_x"] - aux["_x"], q["_y"] - aux["_y"]))
                if cable((aux["_x"], aux["_y"]), (l["_x"], l["_y"])):
                    cables += 1
            pts = [(l["_x"], l["_y"]) for l in principales]
            for i, j in ie_reglas.arbol(pts):
                if cable(pts[i], pts[j]):
                    cables += 1
            if not pts:
                continue
            k = min(range(len(pts)), key=lambda q: math.hypot(pts[q][0] - panel_xy[0], pts[q][1] - panel_xy[1]))
            dx, dy = panel_xy[0] - pts[k][0], panel_xy[1] - pts[k][1]
            d = math.hypot(dx, dy)
            if d > 0.9:
                fx, fy = pts[k][0] + dx * (d - 0.6) / d, pts[k][1] + dy * (d - 0.6) / d
                if cable(pts[k], (fx, fy), 0.25):
                    cables += 1
                ux, uy = dx / d, dy / d
                for lado in (-1, 1):
                    ax = fx - 0.15 * ux + lado * 0.07 * -uy
                    ay = fy - 0.15 * uy + lado * 0.07 * ux
                    doc.Create.NewDetailCurve(vista, DB.Line.CreateBound(DB.XYZ(ax * FT, ay * FT, 0), DB.XYZ(fx * FT, fy * FT, 0))).LineStyle = estilo
                tramo = ((pts[k][0], pts[k][1]), (fx, fy))
            else:
                tramo = ((pts[k][0], pts[k][1]), (pts[k][0], pts[k][1]))
            tx, ty = _sitio_rotulo(tramo, ocupado, simbolos_xy, alto_linea, ancho_car)
            DB.TextNote.Create(doc, vista.Id, DB.XYZ(tx * FT, ty * FT, 0),
                               "%s-%02d\nPANEL %s\nTuber\xeda El\xe9ctrica\n\xd8 1/2\" PVC" % (panel, c, panel[-1]), tipo_texto.Id)
        res["cables"] = cables
        res["vista"] = vista.Name
        res["circuitos"] = sorted(por_circ)
        doc.Regenerate()
        if _con_area() != antes:
            raise Exception("el plano electrico altero habitaciones del modelo; se deshace todo")
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    if exportar_png:
        import exportar
        res["png"] = str(exportar.vista_en_blanco(doc, DB, vista, exportar_png, pixeles=4000, linea_oculta=True))
    return res


def _nivel(doc, DB, nivel_nombre):
    return [l for l in DB.FilteredElementCollector(doc).OfClass(DB.Level) if l.Name == nivel_nombre][0]


def luminarias(doc, DB, app, nivel_nombre="Nivel 1", panel="PA", exportar_png=None, desde=1):
    """Planta de luminarias del nivel: luces, abanicos, apliques, interruptores y panel."""
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    import ie_reglas
    reload(ie_reglas)
    nivel = _nivel(doc, DB, nivel_nombre)
    habs = _habitaciones(doc, DB, nivel)
    puertas = _puertas(doc, DB, nivel)
    ya = _panel_existente(doc, DB, panel)
    lugar = {"x": ya[0], "y": ya[1], "giro": 0.0, "habitacion": ""} if ya else None
    salidas = ie_reglas.lista(habs, puertas, nivel.Name, desde, lugar)
    if ya is not None:
        salidas = [s for s in salidas if s["tipo"] != "panel"]      # el panel se dibuja una vez
    return _generar(doc, DB, app, nivel, panel, salidas, PREFIJO_VISTA, CORTE_M, habs, exportar_png,
                    "Pascore: planta de luminarias", panel_xy=ya)


def _ultimo_circuito(doc, DB, panel):
    """El numero de circuito mas alto ya usado por ese panel (para seguir la numeracion)."""
    alto = 0
    for cat in (DB.BuiltInCategory.OST_LightingFixtures, DB.BuiltInCategory.OST_ElectricalFixtures,
                DB.BuiltInCategory.OST_ElectricalEquipment):
        for e in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            q = e.LookupParameter("Circuito")
            v = q.AsString() if q else None
            if v and v.startswith(panel + "-"):
                try:
                    alto = max(alto, int(v.split("-")[1]))
                except ValueError:
                    pass
    return alto


CLAVES_240 = (("estufa", ("estufa", "cocina electric", "range", "cooktop", "fuego", "horno", "oven", "stove")),
              ("calentador", ("calentador", "water heater", "boiler", "termo")),
              ("secadora", ("secadora", "dryer")))
# aparatos de 120 V que el R-003 manda en circuito propio (4.2.1 nevera, 4.2.2 lavadora)
CLAVES_120 = (("nevera", ("refriger", "nevera", "fridge", "frigor")),
              ("lavadora", ("washer", "lavadora", "washing")))


def _equipos_240(doc, DB, nivel, habs):
    """Aparatos del modelo que piden 240 V (estufa, calentador, secadora)."""
    fuera = []
    cats = (DB.BuiltInCategory.OST_SpecialityEquipment, DB.BuiltInCategory.OST_Casework,
            DB.BuiltInCategory.OST_MechanicalEquipment, DB.BuiltInCategory.OST_Furniture,
            DB.BuiltInCategory.OST_GenericModel, DB.BuiltInCategory.OST_PlumbingFixtures)
    for cat in cats:
        for e in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            try:
                if e.LevelId != nivel.Id:
                    continue
                nombre = ((e.Symbol.FamilyName or "") + " " + (e.Name or "")).lower()
            except Exception:
                continue
            clase = None
            for c, claves in CLAVES_240 + CLAVES_120:
                if any(k in nombre for k in claves):
                    clase = c
                    break
            if clase is None:
                continue
            bb = e.get_BoundingBox(None)
            if bb is None:
                continue
            x, y = (bb.Min.X + bb.Max.X) / 2 * M, (bb.Min.Y + bb.Max.Y) / 2 * M
            hab = ""
            for h in habs:
                hx0, hy0, hx1, hy1 = h["caja"]
                if hx0 <= x <= hx1 and hy0 <= y <= hy1:
                    hab = h["nombre"]
                    break
            fuera.append({"clase": clase, "x": x, "y": y, "habitacion": hab})
    # uno por clase y habitacion: no se repite la estufa por cada modulo de la cocina
    unico = {}
    for a in fuera:
        unico.setdefault((a["clase"], a["habitacion"]), a)
    lista = list(unico.values())
    # Toda cocina lleva estufa aunque el modelo no la tenga como familia: el juego
    # del estudio siempre dibuja su salida. Se marca como asumida.
    if not any(a["clase"] == "estufa" for a in lista):
        cocinas = [h for h in habs if _tipo(h["nombre"]) == "cocina"]
        if cocinas:
            h = max(cocinas, key=lambda x: x["area_m2"])
            x0, y0, x1, y1 = h["caja"]
            lista.append({"clase": "estufa", "x": (x0 + x1) / 2.0, "y": y0 + 0.25,
                          "habitacion": h["nombre"], "asumido": True})
    return lista


def _tipo(nombre):
    import ie_reglas
    return ie_reglas.tipo_de(nombre)


def tomacorrientes(doc, DB, app, nivel_nombre="Nivel 1", panel="PA", exportar_png=None, desde=None, par_desde=2):
    """Planta de tomacorrientes del nivel: tomas por pared sin caer en las puertas,
    SM y GFCI en cocina y banos, LS en el lavado, WP a la intemperie, y el panel."""
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    import ie_reglas
    reload(ie_reglas)
    nivel = _nivel(doc, DB, nivel_nombre)
    habs = _habitaciones(doc, DB, nivel)
    puertas = _puertas(doc, DB, nivel)
    polys = dict((h["nombre"], _poligono(h["elemento"], DB)) for h in habs)
    lugar = ie_reglas.lugar_del_panel(habs, puertas)
    if desde is None:
        desde = _ultimo_circuito(doc, DB, panel) + 2
        if desde % 2 == 0:
            desde += 1
    ya = _panel_existente(doc, DB, panel)
    if ya is not None:
        lugar = {"x": ya[0], "y": ya[1], "giro": 0.0, "habitacion": ""}
        salidas = []
    else:
        salidas = [dict(lugar, tipo="panel", altura=ie_reglas.ALTURA["panel"], circuito=0)]
    salidas += ie_reglas.lista_tomas(habs, polys, puertas, lugar, desde, nivel.Name,
                                     equipos=_equipos_240(doc, DB, nivel, habs), par_desde=par_desde)
    return _generar(doc, DB, app, nivel, panel, salidas, PREFIJO_TOMAS, CORTE_TOMAS_M, habs, exportar_png,
                    "Pascore: planta de tomacorrientes", panel_xy=ya)


def _fuera_de_la_casa(x, y, habs, margen=0.05):
    """True si el punto no cae dentro de ninguna habitacion del nivel: es exterior."""
    for h in habs:
        x0, y0, x1, y1 = h["caja"]
        if x0 - margen <= x <= x1 + margen and y0 - margen <= y <= y1 + margen:
            return False
    return True


def aires(doc, DB, app, nivel_nombre="Nivel 1", panel="PA", exportar_png=None, desde_par=2):
    """Planta de A/A: evaporadora en el muro, condensadora fuera y su salida de
    240 V a 2.50 m, con el ducto entre las dos (leyenda y detalle del juego de
    referencia). Los circuitos van en numeros PARES, como los de 240 V."""
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    import ie_reglas
    reload(ie_reglas)
    nivel = _nivel(doc, DB, nivel_nombre)
    habs = _habitaciones(doc, DB, nivel)
    equipos = ie_reglas.aires(habs, nivel.Name)
    salidas = []
    par = desde_par
    for eq in equipos:
        h = [x for x in habs if x["nombre"] == eq["habitacion"]][0]
        poly = _poligono(h["elemento"], DB) or []
        mejor = None
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1.2:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = -uy, ux
            mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
            for signo in (1, -1):
                if _fuera_de_la_casa(mx + nx * signo * 0.9, my + ny * signo * 0.9, habs):
                    if mejor is None or L > mejor[0]:
                        mejor = (L, mx, my, nx * signo, ny * signo)
        if mejor is None:      # habitacion interior: se deja el equipo en su pared mas larga
            x0, y0, x1, y1 = h["caja"]
            mejor = (x1 - x0, (x0 + x1) / 2.0, y0, 0.0, -1.0)
        L, mx, my, nx, ny = mejor
        giro = math.atan2(ny, nx) + math.pi / 2
        ev = {"tipo": "evaporadora", "x": mx - nx * 0.22, "y": my - ny * 0.22, "giro": giro,
              "habitacion": eq["habitacion"], "altura": 2.20, "circuito": par,
              "prefijo": "%d BTU" % eq["btu"]}
        co = {"tipo": "condensadora", "x": mx + nx * 0.85, "y": my + ny * 0.85, "giro": giro,
              "habitacion": eq["habitacion"], "altura": 0.30, "circuito": par, "prefijo": ""}
        # la toma va junto a la condensadora, corrida a lo largo del muro (u = perpendicular a n)
        ux_m, uy_m = -ny, nx
        to = {"tipo": "toma_240", "x": mx + nx * 0.85 + ux_m * 0.45,
              "y": my + ny * 0.85 + uy_m * 0.45, "giro": giro,
              "habitacion": eq["habitacion"], "altura": 2.50, "circuito": par,
              "prefijo": "A/A", "clase": "aa"}
        salidas += [ev, co, to]
        par += 2
    ya = _panel_existente(doc, DB, panel)
    if ya is None:
        lugar = ie_reglas.lugar_del_panel(habs, _puertas(doc, DB, nivel))
        salidas.insert(0, dict(lugar, tipo="panel", altura=ie_reglas.ALTURA["panel"], circuito=0))
    return _generar(doc, DB, app, nivel, panel, salidas, PREFIJO_AIRES, CORTE_AIRES_M, habs, exportar_png,
                    "Pascore: planta de A/A", panel_xy=ya)


def proyecto(doc, DB, app, niveles=None, panel="PA"):
    """Todo el juego electrico del proyecto de una vez, con la numeracion de
    circuitos encadenada entre niveles (el 2do nivel sigue al 1ro, no reinicia).

    Orden del juego de referencia: primero las plantas de luminarias de todos los
    niveles y despues las de tomacorrientes.
    """
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    import ie_reglas
    reload(ie_reglas)
    if niveles is None:
        niveles = []
        for l in sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda x: x.Elevation):
            n = len([r for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms)
                     .WhereElementIsNotElementType() if r.Area > 0 and r.Level and r.Level.Id == l.Id])
            if n:
                niveles.append(l.Name)
    res = {"niveles": niveles, "planos": {}}
    impar, par = 1, 2
    for nivel in niveles:
        r = luminarias(doc, DB, app, nivel, panel, desde=impar)
        res["planos"]["luminarias " + nivel] = r
        impar = (max(r.get("circuitos") or [impar]) + 2)
    for nivel in niveles:
        r = tomacorrientes(doc, DB, app, nivel, panel, desde=impar, par_desde=par)
        res["planos"]["tomacorrientes " + nivel] = r
        circ = r.get("circuitos") or [impar]
        impar = max([c for c in circ if c % 2 == 1] or [impar]) + 2
        par = max([c for c in circ if c % 2 == 0] or [par - 2]) + 2
    for nivel in niveles:
        r = aires(doc, DB, app, nivel, panel, desde_par=par)
        res["planos"]["aires " + nivel] = r
        circ = [c for c in (r.get("circuitos") or []) if c % 2 == 0]
        par = (max(circ) + 2) if circ else par
    res["ultimo_impar"], res["ultimo_par"] = impar - 2, par - 2
    return res
