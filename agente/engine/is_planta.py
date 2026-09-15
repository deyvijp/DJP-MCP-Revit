# -*- coding: utf-8 -*-
"""Plantas sanitarias del estudio sobre el modelo (IronPython, dentro de Revit).

    import is_planta
    r = is_planta.agua_potable(doc, DB, app, "Nivel 1")     # «IS Agua potable Nivel 1»
    r = is_planta.agua_residual(doc, DB, app, "Nivel 1")    # «IS Agua residual Nivel 1»
    r = is_planta.proyecto(doc, DB, app)                    # las dos de cada nivel con aparatos

Lee los aparatos sanitarios del modelo (inodoros, lavamanos, duchas, fregaderos,
lavadora), les pone lo que dice el cuadro del estudio (is_reglas) y dibuja:

  AP: columna de agua fria (CAF) en el lavado o la cocina, red de agua fria en
      arbol hasta cada aparato (Ø3/4" el tramo que alimenta 3 o mas aparatos, Ø1/2"
      la derivacion, nota 3 del juego y R-008), calentador junto a la columna y
      red de agua caliente a los aparatos que la llevan.
  AR: cada aparato a su punto de descarga con su diametro (inodoro Ø4", resto
      Ø2") y S 2 %; en planta baja un registro (RI) por nucleo humedo, fuera de la
      casa, encadenados por el colector Ø4" S 2 % hasta «Hacia colector
      municipal»; en plantas altas una bajante (BD Ø4") por nucleo; columna de
      ventilacion (CV Ø3") en cada bano con inodoro; desague de piso (DP) en banos
      y lavado; trampa de grasa (TG) junto al fregadero de la planta baja.

Todo lo dibujado lleva estilos de linea y tipo de texto propios («IS ...») para
poder regenerar borrando solo lo de Pascore (ver revit-borrar-solo-lo-propio).
"""
import math
import os
import sys

FT = 1.0 / 0.3048
M = 0.3048
PREFIJO_AP = "IS Agua potable "
PREFIJO_AR = "IS Agua residual "
TIPO_TEXTO = "IS Texto"
# estilo -> (grosor, color RGB). El juego del estudio distingue por tipo de linea;
# aqui ademas por color para que en pantalla se lea (CRITERIO DEL ESTUDIO).
ESTILOS = {
    "IS Agua fria": (3, (0, 90, 200)),
    "IS Agua caliente": (3, (200, 30, 30)),
    "IS Agua residual": (5, (110, 70, 30)),
    "IS Ventilacion": (2, (0, 140, 60)),
}


def _carpeta_familias(app):
    return os.path.join(os.environ.get("APPDATA", ""), "Pascore", "familias", app.VersionNumber, "IS")


def _motor():
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def _estilo(doc, DB, nombre):
    lineas = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
    for sub in lineas.SubCategories:
        if sub.Name == nombre:
            return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)
    sub = doc.Settings.Categories.NewSubcategory(lineas, nombre)
    grosor, (r, g, b) = ESTILOS[nombre]
    sub.SetLineWeight(grosor, DB.GraphicsStyleType.Projection)
    sub.LineColor = DB.Color(r, g, b)
    return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)


def _tipo_texto(doc, DB):
    tipos = list(DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType))
    for t in tipos:
        p = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        if p and p.AsString() == TIPO_TEXTO:
            return t
    def tam(t):
        p = t.get_Parameter(DB.BuiltInParameter.TEXT_SIZE)
        return p.AsDouble() if p else 1.0
    return min(tipos, key=tam).Duplicate(TIPO_TEXTO)


def _nivel(doc, DB, nombre):
    return [l for l in DB.FilteredElementCollector(doc).OfClass(DB.Level) if l.Name == nombre][0]


def _aparatos(doc, DB, nivel, habs):
    """Aparatos sanitarios del nivel, volcados en metros y con su habitacion."""
    import is_reglas
    instancias = []
    for cat in (DB.BuiltInCategory.OST_PlumbingFixtures, DB.BuiltInCategory.OST_SpecialityEquipment):
        for e in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            try:
                if e.LevelId != nivel.Id:
                    continue
                familia = e.Symbol.FamilyName
            except Exception:
                continue
            bb = e.get_BoundingBox(None)
            if bb is None:
                continue
            x, y = (bb.Min.X + bb.Max.X) / 2 * M, (bb.Min.Y + bb.Max.Y) / 2 * M
            hab = ""
            for h in habs:
                x0, y0, x1, y1 = h["caja"]
                if x0 <= x <= x1 and y0 <= y <= y1:
                    hab = h["nombre"]
                    break
            instancias.append({"familia": familia, "x": x, "y": y, "habitacion": hab, "nivel": nivel.Name,
                               "id": e.Id})
    return is_reglas.aparatos(instancias)


def _limpiar(doc, DB, vista, estilos, tipo_texto):
    """Borra de la vista SOLO lo que dibujo Pascore (estilos IS, texto IS, simbolos IS)."""
    ids_estilo = set(e.Id for e in estilos.values())
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.CurveElement)):
        if isinstance(e, DB.DetailCurve) and e.LineStyle is not None and e.LineStyle.Id in ids_estilo:
            doc.Delete(e.Id)
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.TextNote)):
        if e.GetTypeId() == tipo_texto.Id:
            doc.Delete(e.Id)
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfCategory(DB.BuiltInCategory.OST_DetailComponents)
                  .WhereElementIsNotElementType()):
        try:
            if e.Symbol.FamilyName.startswith("IS "):
                doc.Delete(e.Id)
        except Exception:
            pass


class _Lienzo(object):
    """Dibuja en una vista: tramos de tuberia, simbolos y rotulos."""

    def __init__(self, doc, DB, vista, simbolos, tipo_texto):
        self.doc, self.DB, self.vista = doc, DB, vista
        self.simbolos, self.tipo_texto = simbolos, tipo_texto
        self.ocupado = []
        tam = tipo_texto.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * vista.Scale
        self.alto, self.ancho = tam * 1.7, tam * 0.9
        self.n_tramos = 0

    def tramo(self, a, b, estilo):
        DB = self.DB
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.05:
            return None
        c = self.doc.Create.NewDetailCurve(self.vista, DB.Line.CreateBound(DB.XYZ(a[0] * FT, a[1] * FT, 0),
                                                                         DB.XYZ(b[0] * FT, b[1] * FT, 0)))
        c.LineStyle = estilo
        self.n_tramos += 1
        return c

    def ortogonal(self, a, b, estilo):
        """Tuberia en L (primero en X, luego en Y), como se dibuja en los juegos del estudio."""
        codo = (b[0], a[1])
        self.tramo(a, codo, estilo)
        self.tramo(codo, b, estilo)
        return codo

    def simbolo(self, nombre, x, y):
        DB = self.DB
        return self.doc.Create.NewFamilyInstance(DB.XYZ(x * FT, y * FT, 0), self.simbolos[nombre], self.vista)

    def texto(self, x, y, texto, evitar=True):
        """Rotulo; si pisa otro, se corre hacia abajo hasta encontrar hueco."""
        w, h = len(texto.split("\n")[0]) * self.ancho, (texto.count("\n") + 1) * self.alto
        caja = (x, y - h, x + w, y)
        if evitar:
            for k in range(12):
                if not any(not (caja[2] < o[0] or o[2] < caja[0] or caja[3] < o[1] or o[3] < caja[1])
                           for o in self.ocupado):
                    break
                caja = (caja[0], caja[1] - h * 1.1, caja[2], caja[3] - h * 1.1)
        self.ocupado.append(caja)
        return self.DB.TextNote.Create(self.doc, self.vista.Id, self.DB.XYZ(caja[0] * FT, caja[3] * FT, 0),
                                       texto, self.tipo_texto.Id)


def _arbol_con_raiz(puntos, raiz):
    """Arbol de expansion minima desde `raiz` (indice) y cuantos aparatos cuelgan de
    cada arista (para el diametro del tramo). Devuelve [(i, j, n_debajo)]."""
    n = len(puntos)
    dentro = {raiz}
    padre = {}
    while len(dentro) < n:
        mejor = None
        for i in dentro:
            for j in range(n):
                if j in dentro:
                    continue
                d = math.hypot(puntos[i][0] - puntos[j][0], puntos[i][1] - puntos[j][1])
                if mejor is None or d < mejor[0]:
                    mejor = (d, i, j)
        padre[mejor[2]] = mejor[1]
        dentro.add(mejor[2])
    debajo = dict((i, 1) for i in range(n))
    debajo[raiz] = 0
    # acumular de las hojas hacia la raiz
    orden = sorted(padre, key=lambda j: -_profundidad(j, padre))
    for j in orden:
        debajo[padre[j]] = debajo.get(padre[j], 0) + debajo[j]
    return [(padre[j], j, debajo[j]) for j in padre]


def _profundidad(j, padre):
    d = 0
    while j in padre:
        j = padre[j]
        d += 1
    return d


def _lugar_servicio(habs):
    """La columna de agua y el calentador van en el lavado; si no hay, en la cocina."""
    import ie_reglas
    for tipo in ("lavado", "cocina"):
        cand = [h for h in habs if ie_reglas.tipo_de(h["nombre"]) == tipo]
        if cand:
            h = max(cand, key=lambda x: x["area_m2"])
            x0, y0, x1, y1 = h["caja"]
            return (x0 + 0.25, y0 + 0.25), h["nombre"]
    h = habs[0]
    return (h["caja"][0] + 0.25, h["caja"][1] + 0.25), h["nombre"]


def _preparar(doc, DB, app, nivel, prefijo):
    """Vista (reutilizada si existe), estilos, texto y simbolos. Dentro de transaccion."""
    _motor()
    import ie_planta, is_familias
    vista, nueva = ie_planta._vista(doc, DB, nivel, prefijo, None)
    estilos = dict((n, _estilo(doc, DB, n)) for n in ESTILOS)
    tipo_texto = _tipo_texto(doc, DB)
    _limpiar(doc, DB, vista, estilos, tipo_texto)
    simbolos = is_familias.cargar(doc, DB, is_familias.crear(app, DB, _carpeta_familias(app)))
    return vista, estilos, _Lienzo(doc, DB, vista, simbolos, tipo_texto)


def _con_area(doc, DB):
    return sorted(int(r.Id.Value) for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms)
                  .WhereElementIsNotElementType() if r.Area > 0)


def agua_potable(doc, DB, app, nivel_nombre="Nivel 1", exportar_png=None):
    _motor()
    import ie_planta, is_reglas
    reload(is_reglas)
    nivel = _nivel(doc, DB, nivel_nombre)
    habs = ie_planta._habitaciones(doc, DB, nivel)
    aparatos = _aparatos(doc, DB, nivel, habs)
    res = {"nivel": nivel.Name, "aparatos": len(aparatos)}
    if not aparatos:
        res["aviso"] = "el nivel no tiene aparatos sanitarios"
        return res
    antes = _con_area(doc, DB)
    t = DB.Transaction(doc, "Pascore: planta de agua potable")
    t.Start()
    try:
        vista, estilos, L = _preparar(doc, DB, app, nivel, PREFIJO_AP)
        (cx, cy), donde = _lugar_servicio(habs)
        L.simbolo("IS Columna AF", cx, cy)
        L.texto(cx + 0.15, cy + 0.35, "CAF\xd81\"")
        # agua fria: arbol desde la columna; el tramo que alimenta 3 o mas aparatos va en 3/4"
        fria = [a for a in aparatos if a.get("af")]
        pts = [(cx, cy)] + [(a["x"], a["y"]) for a in fria]
        for i, j, n in _arbol_con_raiz(pts, 0):
            L.ortogonal(pts[i], pts[j], estilos["IS Agua fria"])
            d = is_reglas.RED["af"]["ramal"] if n >= 3 else is_reglas.RED["af"]["derivacion"]
            mx, my = (pts[i][0] + pts[j][0]) / 2.0, pts[i][1]
            L.texto(mx, my + 0.28, "AF\xd8" + d)
        # calentador junto a la columna y agua caliente a los que la llevan
        kx, ky = cx + 0.70, cy
        L.simbolo("IS Calentador", kx, ky)
        L.texto(kx + 0.30, ky + 0.35, "C.A.")
        caliente = [a for a in aparatos if a.get("ac")]
        if caliente:
            pts = [(kx, ky)] + [(a["x"] + 0.12, a["y"] + 0.12) for a in caliente]
            for i, j, n in _arbol_con_raiz(pts, 0):
                L.ortogonal(pts[i], pts[j], estilos["IS Agua caliente"])
                d = is_reglas.RED["ac"]["ramal"] if n >= 3 else is_reglas.RED["ac"]["derivacion"]
                mx, my = (pts[i][0] + pts[j][0]) / 2.0, pts[i][1]
                L.texto(mx, my - 0.10, "AC\xd8" + d)
        # sigla de cada aparato
        for a in aparatos:
            L.texto(a["x"] + 0.20, a["y"] - 0.20, a["sigla"])
        res.update({"vista": vista.Name, "tramos": L.n_tramos, "columna_en": donde,
                    "agua_fria": len(fria), "agua_caliente": len(caliente)})
        doc.Regenerate()
        if _con_area(doc, DB) != antes:
            raise Exception("la planta sanitaria altero habitaciones del modelo; se deshace todo")
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    if exportar_png:
        import exportar
        res["png"] = str(exportar.vista_en_blanco(doc, DB, vista, exportar_png, pixeles=4000, linea_oculta=True))
    return res


def agua_residual(doc, DB, app, nivel_nombre="Nivel 1", exportar_png=None, planta_baja=None):
    _motor()
    import ie_planta, is_reglas
    reload(is_reglas)
    nivel = _nivel(doc, DB, nivel_nombre)
    habs = ie_planta._habitaciones(doc, DB, nivel)
    aparatos = _aparatos(doc, DB, nivel, habs)
    res = {"nivel": nivel.Name, "aparatos": len(aparatos)}
    if not aparatos:
        res["aviso"] = "el nivel no tiene aparatos sanitarios"
        return res
    if planta_baja is None:
        niveles = sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation)
        con_hab = [l for l in niveles if any(r.Area > 0 and r.Level and r.Level.Id == l.Id for r in
                   DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType())]
        planta_baja = bool(con_hab) and con_hab[0].Id == nivel.Id
    antes = _con_area(doc, DB)
    t = DB.Transaction(doc, "Pascore: planta de agua residual")
    t.Start()
    try:
        vista, estilos, L = _preparar(doc, DB, app, nivel, PREFIJO_AR)
        ar = estilos["IS Agua residual"]
        # un punto de descarga por nucleo humedo (habitacion con aparatos)
        nucleos = {}
        for a in aparatos:
            nucleos.setdefault(a.get("habitacion") or "?", []).append(a)
        descargas = []
        for hab, lista in sorted(nucleos.items()):
            h = [x for x in habs if x["nombre"] == hab]
            cxs = sum(a["x"] for a in lista) / len(lista)
            cys = sum(a["y"] for a in lista) / len(lista)
            if planta_baja and h:
                # registro fuera de la casa, del lado de la pared exterior mas cercana
                x0, y0, x1, y1 = h[0]["caja"]
                candidatos = [(cxs, y0 - 0.80), (cxs, y1 + 0.80), (x0 - 0.80, cys), (x1 + 0.80, cys)]
                fuera = [p for p in candidatos if ie_planta._fuera_de_la_casa(p[0], p[1], habs)]
                px, py = min(fuera or candidatos, key=lambda p: math.hypot(p[0] - cxs, p[1] - cys))
                L.simbolo("IS Registro", px, py)
                L.texto(px + 0.40, py + 0.45, "RI")
            else:
                # bajante dentro del nucleo, pegada a su esquina mas cercana al centro de aparatos
                if h:
                    x0, y0, x1, y1 = h[0]["caja"]
                    px = x0 + 0.20 if abs(cxs - x0) < abs(cxs - x1) else x1 - 0.20
                    py = y0 + 0.20 if abs(cys - y0) < abs(cys - y1) else y1 - 0.20
                else:
                    px, py = cxs, cys
                L.simbolo("IS Bajante AR", px, py)
                L.texto(px + 0.20, py + 0.30, "BD\xd84\"")
            descargas.append((px, py))
            # cada aparato a su descarga, con su diametro y la pendiente
            for a in lista:
                L.ortogonal((a["x"], a["y"]), (px, py), ar)
                L.texto((a["x"] + px) / 2.0, a["y"] + 0.28, "AR\xd8%s S%d%%" % (a["ar"], int(is_reglas.RED["ar"]["pendiente"])))
                L.texto(a["x"] + 0.20, a["y"] - 0.20, a["sigla"])
            # ventilacion en el bano con inodoro
            inodoros = [a for a in lista if a["clase"] == "inodoro"]
            if inodoros:
                vx, vy = inodoros[0]["x"] + 0.25, inodoros[0]["y"] + 0.25
                L.simbolo("IS Ventilacion", vx, vy)
                L.texto(vx + 0.15, vy + 0.30, "CV\xd8" + is_reglas.RED["v"]["columna"])
        # desagues de piso en banos y lavado
        for d in is_reglas.desagues_de_piso(habs):
            L.simbolo("IS Desague de piso", d["x"], d["y"])
            L.texto(d["x"] + 0.15, d["y"] - 0.15, "DP")
        # planta baja: trampa de grasa junto al fregadero y colector entre registros
        if planta_baja:
            tg = is_reglas.trampa_de_grasa(aparatos)
            if tg and descargas:
                fx, fy = tg["x"], tg["y"]
                cand = [(fx, fy - 1.40), (fx, fy + 1.40), (fx - 1.40, fy), (fx + 1.40, fy)]
                fuera = [p for p in cand if ie_planta._fuera_de_la_casa(p[0], p[1], habs)]
                gx, gy = (fuera or cand)[0]
                L.simbolo("IS Trampa de grasa", gx, gy)
                L.texto(gx + 0.60, gy + 0.55, "TG")
                destino = min(descargas, key=lambda p: math.hypot(p[0] - gx, p[1] - gy))
                L.ortogonal((gx, gy), destino, ar)
                res["trampa_de_grasa"] = True
            if len(descargas) > 1:
                for i, j, n in _arbol_con_raiz(descargas, 0):
                    L.ortogonal(descargas[i], descargas[j], ar)
                    mx, my = (descargas[i][0] + descargas[j][0]) / 2.0, descargas[i][1]
                    L.texto(mx, my + 0.28, "AR\xd84\" S2%")
            # salida: desde el registro mas bajo en Y (el frente, donde suele estar la calle)
            sx, sy = min(descargas, key=lambda p: p[1])
            L.tramo((sx, sy), (sx, sy - 2.0), ar)
            L.texto(sx + 0.20, sy - 1.60, "Hacia colector\nmunicipal", evitar=False)
        res.update({"vista": vista.Name, "tramos": L.n_tramos, "descargas": len(descargas),
                    "planta_baja": planta_baja})
        doc.Regenerate()
        if _con_area(doc, DB) != antes:
            raise Exception("la planta sanitaria altero habitaciones del modelo; se deshace todo")
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    if exportar_png:
        import exportar
        res["png"] = str(exportar.vista_en_blanco(doc, DB, vista, exportar_png, pixeles=4000, linea_oculta=True))
    return res


def proyecto(doc, DB, app):
    """Las dos plantas (AP y AR) de cada nivel que tenga aparatos sanitarios."""
    _motor()
    import ie_planta
    res = {}
    niveles = sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation)
    primero = None
    for l in niveles:
        habs = ie_planta._habitaciones(doc, DB, l)
        if not habs:
            continue
        if not _aparatos(doc, DB, l, habs):
            continue
        if primero is None:
            primero = l.Name
        res["AP " + l.Name] = agua_potable(doc, DB, app, l.Name)
        res["AR " + l.Name] = agua_residual(doc, DB, app, l.Name, planta_baja=(l.Name == primero))
    return res
