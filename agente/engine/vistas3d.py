# -*- coding: utf-8 -*-
"""Vista 3D de una habitacion (IronPython, dentro de Revit): el gemelo del boton
"3D Habitacion" de Pascore, para que el asistente lo haga desde el chat.

    import vistas3d
    vista = vistas3d.habitacion_3d(doc, DB, habitacion)      # dentro de una transaccion
    # despues, fuera de la transaccion: uidoc.ActiveView = vista, o exportar.vista_en_blanco(...)
"""
import math

PIE = 0.3048
MARGEN_M = 0.35
# Los dos muros del lado de la camara se cortan por dentro (vista de casa de munecas):
# si no, tapan la habitacion y solo se ve su cara exterior con la puerta.
CORTE_CERCANO_M = 0.03


def _tipo_3d(doc, DB):
    for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType):
        if t.ViewFamily == DB.ViewFamily.ThreeDimensional:
            return t.Id
    return None


def _nombre_libre(doc, DB, base):
    usados = set(v.Name for v in DB.FilteredElementCollector(doc).OfClass(DB.View))
    if base not in usados:
        return base
    i = 2
    while "%s (%d)" % (base, i) in usados:
        i += 1
    return "%s (%d)" % (base, i)


# Nombres del estilo de linea media en los idiomas de Revit (no hay categoria fija en la API).
SILUETA_NOMBRES = ("medium lines", "neas medias", "lignes moyennes", "mittlere linien", "linee medie", "linhas m")


def _estilo_silueta(doc, DB):
    """Estilo <Lineas medias> para las siluetas; si no aparece, el de sistema mas cercano a grosor 3."""
    lineas = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
    mejor = None
    for sub in lineas.SubCategories:
        try:
            estilo = sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)
            if estilo is None:
                continue
            nombre = sub.Name.lower()
            if any(n in nombre for n in SILUETA_NOMBRES):
                return estilo.Id
            grosor = sub.GetLineWeight(DB.GraphicsStyleType.Projection) or 0
            if nombre.startswith("<") and 3 <= grosor <= 5:
                if mejor is None or abs(grosor - 3) < mejor[0]:
                    mejor = (abs(grosor - 3), estilo.Id)
        except Exception:
            pass
    return mejor[1] if mejor else None


# Las sombras (proyectadas y ambientales) no se encienden por API: ni propiedad,
# ni parametro escribible, ni PostCommand (ID_IMAGE_SHADOW_ON es interno y Revit
# lo rechaza). Viajan en una plantilla de vista hecha a mano una vez, que solo
# controla las opciones de visualizacion de graficos; se copia al proyecto y se
# aplica. Sin plantilla, la vista sale igual pero sin sombras.
PLANTILLA = u"Pascore Presentaci\u00f3n 3D"


def plantilla_en(doc, DB):
    for v in DB.FilteredElementCollector(doc).OfClass(DB.View3D):
        if v.IsTemplate and v.Name == PLANTILLA:
            return v
    return None


def _archivos_estandar(app):
    import os
    try:
        anio = int(app.VersionNumber)
    except Exception:
        return []
    carpetas = [os.path.join(os.environ.get("APPDATA", ""), "Autodesk", "Revit", "Addins", str(anio), "recursos"),
                os.path.join(os.path.expanduser("~"), "Documents", "RevitMCP", "estandares")]
    rutas = []
    for y in range(anio, 2023, -1):
        for c in carpetas:
            r = os.path.join(c, "Pascore_Presentacion_3D_%d.rvt" % y)
            if os.path.isfile(r):
                rutas.append(r)
    return rutas


def asegurar_plantilla(doc, DB, app):
    """Trae la plantilla de presentacion 3D al proyecto si no la tiene.
    Llamar FUERA de una transaccion (abre el archivo de estandares). Devuelve la plantilla o None."""
    existente = plantilla_en(doc, DB)
    if existente is not None:
        return existente
    if doc.IsModifiable:
        raise ValueError('Traer la plantilla requiere terminar la transaccion actual.')
    from System.Collections.Generic import List
    for ruta in _archivos_estandar(app):
        origen = None
        try:
            origen = app.OpenDocumentFile(ruta)
            tpl = plantilla_en(origen, DB)
            if tpl is None:
                continue
            ids = List[DB.ElementId]()
            ids.Add(tpl.Id)
            t = DB.Transaction(doc, u"Pascore: plantilla de presentaci\u00f3n 3D")
            try:
                t.Start()
                DB.ElementTransformUtils.CopyElements(origen, ids, doc, DB.Transform.Identity, DB.CopyPasteOptions())
                if t.Commit() != DB.TransactionStatus.Committed:
                    raise RuntimeError('Revit no confirmo la copia de la plantilla.')
            finally:
                if t.GetStatus() == DB.TransactionStatus.Started:
                    t.RollBack()
                t.Dispose()
            return plantilla_en(doc, DB)
        except Exception as error:
            print('Pascore: no se pudo traer la plantilla de ' + ruta + ': ' + str(error))
        finally:
            if origen is not None:
                try:
                    origen.Close(False)
                except Exception as error:
                    print('Pascore: no se pudo cerrar el archivo de estandares: ' + str(error))
    return None


# Paleta de presentacion de los cortes 3D (peticion del usuario, 2026-09-13): paredes
# crema, suelo de madera, corte de muro oscuro, carpinteria gris; un dibujo limpio
# del que Codex o Gemini sacan el render. Son sobrescrituras de la vista, no
# materiales del modelo.
PALETA_CORTE = {
    "OST_Walls": {"superficie": (232, 220, 196), "corte": (74, 52, 44), "linea": (60, 50, 45)},
    "OST_Floors": {"superficie": (205, 168, 112), "patron": ("madera", "wood", "parquet"), "patron_color": (150, 110, 65), "corte": (120, 90, 60)},
    "OST_Ceilings": {"superficie": (245, 244, 240), "corte": (160, 160, 160)},
    "OST_Roofs": {"superficie": (200, 196, 190), "corte": (110, 100, 95)},
    "OST_Doors": {"superficie": (190, 190, 192), "linea": (70, 70, 72)},
    "OST_Windows": {"superficie": (120, 122, 126), "linea": (40, 40, 42)},
    "OST_StructuralColumns": {"superficie": (220, 214, 200), "corte": (74, 52, 44)},
    "OST_Columns": {"superficie": (220, 214, 200), "corte": (74, 52, 44)},
}


def _patron_solido(doc, DB):
    for fp in DB.FilteredElementCollector(doc).OfClass(DB.FillPatternElement):
        try:
            if fp.GetFillPattern().IsSolidFill:
                return fp.Id
        except Exception:
            pass
    return None


def _patron_dibujo(doc, DB, claves):
    for fp in DB.FilteredElementCollector(doc).OfClass(DB.FillPatternElement):
        try:
            patron = fp.GetFillPattern()
            # Las sobrescrituras de superficie solo admiten patrones de dibujo.
            if patron.Target == DB.FillPatternTarget.Drafting and any(k in fp.Name.lower() for k in claves):
                return fp.Id
        except Exception:
            pass
    return None


def paleta_de_corte(doc, DB, vista):
    """Aplica la paleta de presentacion a la vista (solo a esa vista)."""
    solido = _patron_solido(doc, DB)
    if solido is None:
        return
    for nombre, p in PALETA_CORTE.items():
        bic = getattr(DB.BuiltInCategory, nombre, None)
        if bic is None:
            continue
        try:
            o = DB.OverrideGraphicSettings()
            r, g, b = p["superficie"]
            o.SetSurfaceForegroundPatternId(solido)
            o.SetSurfaceForegroundPatternColor(DB.Color(r, g, b))
            patron = _patron_dibujo(doc, DB, p["patron"]) if p.get("patron") else None
            if patron is not None:
                # veta: patron de modelo delante, color liso detras
                o.SetSurfaceBackgroundPatternId(solido)
                o.SetSurfaceBackgroundPatternColor(DB.Color(r, g, b))
                pr, pg, pb = p["patron_color"]
                o.SetSurfaceForegroundPatternId(patron)
                o.SetSurfaceForegroundPatternColor(DB.Color(pr, pg, pb))
            if p.get("corte"):
                cr, cg, cb = p["corte"]
                o.SetCutForegroundPatternId(solido)
                o.SetCutForegroundPatternColor(DB.Color(cr, cg, cb))
            if p.get("linea"):
                lr, lg, lb = p["linea"]
                o.SetProjectionLineColor(DB.Color(lr, lg, lb))
            vista.SetCategoryOverrides(DB.ElementId(bic), o)
        except Exception as error:
            print('Pascore: paleta en %s: %s' % (nombre, error))


def _presentar(doc, DB, vista, estilo=None, plantilla=True, ocultar=()):
    """Lo comun a toda vista 3D de presentacion: estilo, detalle, sol, siluetas,
    categorias de trabajo ocultas y la plantilla con las sombras."""
    # Sombreado con aristas: es donde se ven las sobrescrituras de color de la
    # paleta; en Realista mandan los materiales del modelo (a menudo grises).
    vista.DisplayStyle = estilo or DB.DisplayStyle.ShadingWithEdges
    vista.DetailLevel = DB.ViewDetailLevel.Fine
    if estilo is None:
        paleta_de_corte(doc, DB, vista)
    # Sol fijo relativo a la vista, alto y por la izquierda: sombras que dan
    # volumen sin tapar el interior. Sin esto Revit usa el sol del proyecto,
    # que puede caer de frente y aplanarlo todo.
    try:
        sol = vista.SunAndShadowSettings
        sol.SharesSettings = False
        sol.SunAndShadowType = DB.SunAndShadowType.StillImage
        sol.RelativeToView = True
        sol.Azimuth = math.radians(135.0)
        sol.Altitude = math.radians(45.0)
        vista.SunlightIntensity = 55
        vista.ShadowIntensity = 45
    except Exception as error:
        print('Pascore: iluminacion incompleta: ' + str(error))
    # Siluetas en linea media y bordes suavizados: el contorno de cada pieza se lee
    # como en un dibujo de presentacion, no como un modelo de trabajo.
    try:
        modelo = vista.GetViewDisplayModel()
        modelo.SmoothEdges = True
        silueta = _estilo_silueta(doc, DB)
        if silueta is not None:
            modelo.EnableSilhouettes = True
            modelo.SilhouetteEdgesGStyleId = silueta
        vista.SetViewDisplayModel(modelo)
    except Exception as error:
        print('Pascore: sin siluetas: ' + str(error))
    for nombre in ("OST_SectionBox", "OST_Levels", "OST_Grids", "OST_RoomSeparationLines", "OST_Rooms") + tuple(ocultar):
        try:
            cat = DB.ElementId(getattr(DB.BuiltInCategory, nombre))
            if vista.CanCategoryBeHidden(cat):
                vista.SetCategoryHidden(cat, True)
        except Exception:
            pass
    tpl = plantilla_en(doc, DB) if plantilla else None
    if tpl is not None:
        vista.ViewTemplateId = tpl.Id
    elif plantilla:
        print(u'Pascore: el proyecto no tiene la plantilla de presentaci\u00f3n 3D; la vista sale sin sombras. '
              u'Antes de la transacci\u00f3n: vistas3d.asegurar_plantilla(doc, DB, __revit__.Application).')


# Categorias que "se apoyan" en una pared: la camara debe mirar hacia esa pared.
CATS_APOYO = ("OST_Furniture", "OST_Casework", "OST_PlumbingFixtures", "OST_Windows", "OST_FurnitureSystems")


def mejor_esquina_habitacion(doc, DB, habitacion, caja=None):
    """Desde que esquina mirar una habitacion: se conservan las dos paredes del fondo
    con lo que se apoya en ellas (cabecero, sofa, encimera) y las ventanas, y se
    cortan las dos cercanas, que deberian ser las de las puertas. Devuelve (fx, fy)."""
    caja = caja or habitacion.get_BoundingBox(None)
    mn, mx = caja.Min, caja.Max
    z = mn.Z + 1.0
    tol = 0.7 / PIE  # a menos de 70 cm de una pared cuenta como apoyado en ella
    lados = {"W": mn.X, "E": mx.X, "S": mn.Y, "N": mx.Y}
    apoyo = dict((k, 0.0) for k in lados)
    puertas = dict((k, 0) for k in lados)
    vent = dict((k, 0) for k in lados)

    def lado_de(b):
        # En valor absoluto: un mueble que asoma en el muro (mesitas, una cama con
        # cabecero embebido) daba distancia negativa y ganaba la pared equivocada.
        d = {"W": abs(b.Min.X - mn.X), "E": abs(mx.X - b.Max.X), "S": abs(b.Min.Y - mn.Y), "N": abs(mx.Y - b.Max.Y)}
        k = min(d, key=d.get)
        return k if d[k] < tol else None

    for nombre in CATS_APOYO:
        bic = getattr(DB.BuiltInCategory, nombre, None)
        if bic is None:
            continue
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            b = e.get_BoundingBox(None)
            if b is None:
                continue
            c = DB.XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, z)
            if nombre == "OST_Windows":
                if mn.X - tol <= c.X <= mx.X + tol and mn.Y - tol <= c.Y <= mx.Y + tol:
                    k = lado_de(b)
                    if k:
                        vent[k] += 1
                continue
            if not habitacion.IsPointInRoom(c):
                continue
            k = lado_de(b)
            if k:
                apoyo[k] += (b.Max.X - b.Min.X) * (b.Max.Y - b.Min.Y)
    for e in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Doors).WhereElementIsNotElementType():
        b = e.get_BoundingBox(None)
        if b is None:
            continue
        c = DB.XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, z)
        if mn.X - tol <= c.X <= mx.X + tol and mn.Y - tol <= c.Y <= mx.Y + tol:
            k = lado_de(b)
            if k:
                puertas[k] += 1

    area = max((mx.X - mn.X) * (mx.Y - mn.Y), 1.0)
    mejor, puntos = "SO", None
    for nombre, (fx, fy) in ESQUINAS.items():
        fondo = ("E" if fx > 0 else "W", "N" if fy > 0 else "S")   # paredes que se conservan
        cerca = ("W" if fx > 0 else "E", "S" if fy > 0 else "N")   # paredes que se cortan
        # Lo apoyado en la pared manda (una cama de 4 m2 en 12 m2 vale 10 puntos);
        # las ventanas y las puertas solo desempatan.
        p = sum(apoyo[k] for k in fondo) / area * 30 + sum(vent[k] for k in fondo) * 1.0 \
            + sum(puertas[k] for k in cerca) * 2.0 - sum(puertas[k] for k in fondo) * 1.0 \
            - sum(apoyo[k] for k in cerca) / area * 30
        if puntos is None or p > puntos:
            mejor, puntos = nombre, p
    return ESQUINAS[mejor]


EXTENSAS = ("OST_Floors", "OST_Ceilings", "OST_Roofs", "OST_StructuralFraming", "OST_Stairs", "OST_Railings", "OST_Rooms")


def solo_la_habitacion(doc, DB, vista, habitacion):
    """Oculta en la vista lo que no es de la habitacion (tocones de muros vecinos que
    entran por el margen de la caja): se quedan los muros del contorno con sus puertas
    y ventanas, lo que esta dentro y las categorias extensas (suelos, techos)."""
    from System.Collections.Generic import List
    try:
        doc.Regenerate()
        contorno = set()
        for anillo in habitacion.GetBoundarySegments(DB.SpatialElementBoundaryOptions()):
            for seg in anillo:
                if seg.ElementId != DB.ElementId.InvalidElementId:
                    contorno.add(seg.ElementId.Value)
        ext = set(int(getattr(DB.BuiltInCategory, n)) for n in EXTENSAS if hasattr(DB.BuiltInCategory, n))
        caja_h = habitacion.get_BoundingBox(None)
        z = (caja_h.Min.Z if caja_h else 0) + 1.0
        ocultar = List[DB.ElementId]()
        for e in DB.FilteredElementCollector(doc, vista.Id).WhereElementIsNotElementType():
            if e.Category is None or e.Id.Value in contorno or e.Category.Id.Value in ext:
                continue
            anfitrion = getattr(e, "Host", None)
            if anfitrion is not None and anfitrion.Id.Value in contorno:
                continue
            b = e.get_BoundingBox(vista)
            if b is None:
                continue
            c = DB.XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, z)
            if habitacion.IsPointInRoom(c):
                continue
            if e.CanBeHidden(vista):
                ocultar.Add(e.Id)
        if ocultar.Count > 0:
            vista.HideElements(ocultar)
    except Exception as error:
        print('Pascore: no pude ocultar lo ajeno a la habitacion: ' + str(error))


def habitacion_3d(doc, DB, habitacion, estilo=None, margen_m=MARGEN_M, vestir_modelo=False,
                  cortar_cercanos=True, plantilla=True, esquina=None):
    """Crea la vista 3D isometrica recortada a la habitacion. Devuelve la View3D."""
    caja = habitacion.get_BoundingBox(None)
    if habitacion.Area <= 0 or caja is None:
        raise ValueError('La habitacion no esta colocada o no tiene recinto cerrado.')
    if margen_m < 0 or math.isnan(margen_m) or math.isinf(margen_m):
        raise ValueError('El margen debe ser finito y no negativo.')
    tipo = _tipo_3d(doc, DB)
    if tipo is None:
        raise ValueError('El proyecto no tiene un tipo de vista 3D.')
    suelo = caja.Min.Z
    alto = habitacion.UnboundedHeight if habitacion.UnboundedHeight > 0.5 / PIE else 3.0 / PIE
    m = margen_m / PIE
    recorte = DB.BoundingBoxXYZ()
    recorte.Transform = DB.Transform.Identity
    # La esquina se elige por habitacion: se conservan las paredes con el cabecero,
    # el sofa o la encimera y las ventanas, y se cortan las de las puertas.
    fx, fy = esquina or mejor_esquina_habitacion(doc, DB, habitacion, caja)
    cerca = -CORTE_CERCANO_M / PIE if cortar_cercanos else m
    x0 = caja.Min.X - (cerca if fx > 0 else m)
    x1 = caja.Max.X + (cerca if fx < 0 else m)
    y0 = caja.Min.Y - (cerca if fy > 0 else m)
    y1 = caja.Max.Y + (cerca if fy < 0 else m)
    recorte.Min = DB.XYZ(x0, y0, suelo - 0.10 / PIE)
    # La tapa se corta 25 cm por debajo del techo: en isometrica, con el techo
    # entero solo se veria la losa. Es lo que hacen las herramientas de produccion.
    recorte.Max = DB.XYZ(x1, y1, suelo + alto - 0.25 / PIE)

    vista = DB.View3D.CreateIsometric(doc, tipo)
    nombre = habitacion.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString() or "Habitacion"
    numero = habitacion.get_Parameter(DB.BuiltInParameter.ROOM_NUMBER).AsString() or ""
    vista.Name = _nombre_libre(doc, DB, (u"3D · %s %s" % (nombre, numero)).strip())
    vista.SetSectionBox(recorte)
    vista.IsSectionBoxActive = True
    centro = (recorte.Min + recorte.Max) / 2.0
    frente = DB.XYZ(fx, fy, -1).Normalize()
    arriba = DB.XYZ(fx, fy, 2).Normalize()
    vista.SetOrientation(DB.ViewOrientation3D(centro - frente * (25.0 / PIE), arriba, frente))
    # Hereda la fase de la habitacion: si no, con una fase posterior la vista sale vacia.
    try:
        fase = habitacion.get_Parameter(DB.BuiltInParameter.ROOM_PHASE).AsElementId()
        if fase != DB.ElementId.InvalidElementId:
            vista.get_Parameter(DB.BuiltInParameter.VIEW_PHASE).Set(fase)
    except Exception as error:
        print('Pascore: no se pudo heredar la fase: ' + str(error))
    if vestir_modelo:
        try:
            import vestir
            print(vestir.presentacion(doc, DB))
        except Exception as error:
            raise RuntimeError('No se pudieron aplicar los materiales: ' + str(error))
    solo_la_habitacion(doc, DB, vista, habitacion)
    _presentar(doc, DB, vista, estilo, plantilla)
    return vista


# ---------------------------------------------------------------------------
# Vistas del edificio completo: planta 3D por nivel y secciones 3D.
# Para proyectos sin habitaciones de Revit (p. ej. PROYECTO PLANTATION).

CATS_EDIFICIO = ("OST_Walls", "OST_Floors", "OST_Roofs", "OST_Columns", "OST_StructuralColumns",
                 "OST_StructuralFraming", "OST_Stairs", "OST_Doors", "OST_Windows", "OST_Ceilings")


def _elementos_edificio(doc, DB, nivel=None):
    out = []
    for n in CATS_EDIFICIO:
        bic = getattr(DB.BuiltInCategory, n, None)
        if bic is None:
            continue
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            if nivel is not None and e.LevelId != nivel.Id:
                continue
            out.append(e)
    return out


# Lo que solo esta dentro de la casa: sirve para encuadrarla sin los muros del
# lindero, la acera o la calle, que alejan la camara y la dejan pequena.
CATS_INTERIOR = ("OST_Doors", "OST_Windows", "OST_PlumbingFixtures", "OST_Furniture", "OST_Casework",
                 "OST_Stairs", "OST_Railings", "OST_SpecialityEquipment", "OST_LightingFixtures")
MARGEN_CASA_M = 1.5


def _caja_casa(doc, DB, nivel=None):
    """Caja XY de la casa por sus elementos interiores, con margen; None si no hay."""
    elementos = []
    for n in CATS_INTERIOR:
        bic = getattr(DB.BuiltInCategory, n, None)
        if bic is None:
            continue
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            if nivel is not None and e.LevelId != nivel.Id:
                continue
            elementos.append(e)
    caja = _caja(elementos)
    if caja is None:
        return None
    m = MARGEN_CASA_M / PIE
    return [caja[0][0] - m, caja[0][1] - m], [caja[1][0] + m, caja[1][1] + m]


def _es(e, DB, nombre):
    return e.Category is not None and e.Category.Id.IntegerValue == int(getattr(DB.BuiltInCategory, nombre))


def _caja(elementos):
    INF = float("inf")
    mn = [INF, INF, INF]
    mx = [-INF, -INF, -INF]
    for e in elementos:
        b = e.get_BoundingBox(None)
        if b is None:
            continue
        for k, (lo, hi) in enumerate(((b.Min.X, b.Max.X), (b.Min.Y, b.Max.Y), (b.Min.Z, b.Max.Z))):
            mn[k] = min(mn[k], lo)
            mx[k] = max(mx[k], hi)
    if mn[0] == INF:
        return None
    return mn, mx


def _fase_mas_reciente(doc, DB, elementos):
    orden = dict((f.Id.IntegerValue, (i, f.Id)) for i, f in enumerate(doc.Phases))
    mejor = None
    for e in elementos:
        try:
            o = orden.get(e.CreatedPhaseId.IntegerValue)
        except Exception:
            o = None
        if o is not None and (mejor is None or o[0] > mejor[0]):
            mejor = o
    return mejor[1] if mejor else None


def _nueva_isometrica(doc, DB, nombre, recorte, frente, fase):
    tipo = _tipo_3d(doc, DB)
    if tipo is None:
        raise ValueError('El proyecto no tiene un tipo de vista 3D.')
    vista = DB.View3D.CreateIsometric(doc, tipo)
    vista.Name = _nombre_libre(doc, DB, nombre)
    vista.SetSectionBox(recorte)
    vista.IsSectionBoxActive = True
    frente = frente.Normalize()
    derecha = frente.CrossProduct(DB.XYZ.BasisZ).Normalize()
    arriba = derecha.CrossProduct(frente).Normalize()
    centro = (recorte.Min + recorte.Max) / 2.0
    lejos = (recorte.Max - recorte.Min).GetLength() * 2.0
    vista.SetOrientation(DB.ViewOrientation3D(centro - frente * lejos, arriba, frente))
    if fase is not None:
        try:
            vista.get_Parameter(DB.BuiltInParameter.VIEW_PHASE).Set(fase)
        except Exception as error:
            print('Pascore: no se pudo poner la fase: ' + str(error))
    return vista


# Esquina desde la que mira la camara: la misma para el exterior y la planta 3D
# de una lamina, como en las referencias de Pinterest (casa arriba, corte abajo).
ESQUINAS = {"SO": (1, 1), "SE": (-1, 1), "NE": (-1, -1), "NO": (1, -1)}


def _frente(esquina, caida):
    """esquina: "SO"/"SE"/"NE"/"NO" o una direccion (fx, fy) hacia donde mira la camara."""
    if isinstance(esquina, tuple):
        fx, fy = esquina
    else:
        fx, fy = ESQUINAS.get(esquina, ESQUINAS["SO"])
    return (fx, fy, -caida)


def camara_fachada(doc, DB, giro=0.55):
    """Direccion (fx, fy) de una camara a tres cuartos sobre la fachada principal,
    como en las laminas de Pinterest: la fachada con la entrada casi de frente y el
    costado con mas ventanas en escorzo.

    Solo cuentan los huecos de la envolvente (desde el hueco, 2 m hacia fuera se sale
    de la casa); las puertas interiores miran a cualquier lado y confundian la cuenta.
    La normal de cada hueco se orienta hacia fuera con el centro de la casa, porque
    FacingOrientation no apunta igual en todas las familias."""
    casa = _caja_casa(doc, DB)
    huecos = []
    for bic, es_puerta in ((DB.BuiltInCategory.OST_Doors, True), (DB.BuiltInCategory.OST_Windows, False)):
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            try:
                p = e.Location.Point
                f = e.FacingOrientation
                ancho = e.Symbol.get_Parameter(DB.BuiltInParameter.FAMILY_WIDTH_PARAM)
                w = ancho.AsDouble() if ancho is not None and ancho.AsDouble() > 0 else 3.0
                huecos.append((p.X, p.Y, f.X, f.Y, w, es_puerta))
            except Exception:
                pass
    if not huecos or casa is None:
        return ESQUINAS["SO"]
    (x0, y0), (x1, y1) = casa
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    fuera = 2.0 / PIE
    caras = {(1, 0): [0.0, 0.0], (-1, 0): [0.0, 0.0], (0, 1): [0.0, 0.0], (0, -1): [0.0, 0.0]}
    for x, y, fx, fy, w, es_puerta in huecos:
        if fx * (x - cx) + fy * (y - cy) < 0:
            fx, fy = -fx, -fy
        qx, qy = x + fx * fuera, y + fy * fuera
        if x0 <= qx <= x1 and y0 <= qy <= y1:
            continue  # sigue dentro de la casa: hueco interior
        eje = (1, 0) if abs(fx) >= abs(fy) else (0, 1)
        cara = (eje[0] * (1 if fx > 0 else -1), 0) if eje == (1, 0) else (0, 1 if fy > 0 else -1)
        caras[cara][0 if es_puerta else 1] += w
    # Fachada principal: la de mas puerta exterior (la entrada); a igualdad, mas ventana.
    frente = max(caras, key=lambda c: (caras[c][0], caras[c][1]))
    lados = [c for c in caras if c[0] * frente[0] + c[1] * frente[1] == 0]
    lado = max(lados, key=lambda c: caras[c][1] + caras[c][0])
    # La camara mira hacia dentro de la fachada y un poco hacia el costado elegido.
    return (-frente[0] - giro * lado[0], -frente[1] - giro * lado[1])


def encuadrar(doc, DB, vista, recorte, margen=0.03):
    """Recorte de la vista = la caja de seccion proyectada (con un margen). La imagen
    exportada corresponde entonces a ese rectangulo y cualquier punto del modelo se
    puede situar en ella (rotulos, cotas) con rotulos()."""
    doc.Regenerate()
    cb = vista.CropBox
    inv = cb.Transform.Inverse
    xs, ys = [], []
    for x in (recorte.Min.X, recorte.Max.X):
        for y in (recorte.Min.Y, recorte.Max.Y):
            for z in (recorte.Min.Z, recorte.Max.Z):
                q = inv.OfPoint(DB.XYZ(x, y, z))
                xs.append(q.X)
                ys.append(q.Y)
    pad = margen * max(max(xs) - min(xs), max(ys) - min(ys))
    nuevo = DB.BoundingBoxXYZ()
    nuevo.Transform = cb.Transform
    nuevo.Min = DB.XYZ(min(xs) - pad, min(ys) - pad, cb.Min.Z)
    nuevo.Max = DB.XYZ(max(xs) + pad, max(ys) + pad, cb.Max.Z)
    vista.CropBox = nuevo
    vista.CropBoxActive = True
    vista.CropBoxVisible = False
    return vista


def rotulos(vista, puntos):
    """[(texto, XYZ)] -> [{"nombre", "u", "v"}] con u, v de 0 a 1 sobre la imagen
    exportada de una vista encuadrada (u hacia la derecha, v hacia abajo)."""
    cb = vista.CropBox
    inv = cb.Transform.Inverse
    ancho = cb.Max.X - cb.Min.X
    alto = cb.Max.Y - cb.Min.Y
    salida = []
    for texto, p in puntos:
        q = inv.OfPoint(p)
        salida.append({"nombre": texto, "u": (q.X - cb.Min.X) / ancho, "v": (cb.Max.Y - q.Y) / alto})
    return salida


def planta_3d(doc, DB, nivel, corte_m=1.20, margen_m=0.60, estilo=None, plantilla=True, encuadre="casa",
              esquina="SO", caida=1.15):
    """Planta 3D de un nivel: el edificio cortado a corte_m sobre el nivel y visto
    desde arriba en isometrica, como una maqueta sin techo. Dentro de una transaccion."""
    elementos = _elementos_edificio(doc, DB, nivel)
    muros = [e for e in elementos if _es(e, DB, "OST_Walls")]
    caja = _caja(muros or elementos)
    if caja is None:
        raise ValueError('El nivel no tiene muros ni elementos del edificio.')
    mn, mx = caja
    z0 = min(nivel.ProjectElevation, mn[2])
    casa = _caja_casa(doc, DB, nivel) if encuadre == "casa" else None
    if casa is not None:
        mn = [max(mn[0], casa[0][0]), max(mn[1], casa[0][1]), mn[2]]
        mx = [min(mx[0], casa[1][0]), min(mx[1], casa[1][1]), mx[2]]
        margen_m = 0.0
    m = margen_m / PIE
    recorte = DB.BoundingBoxXYZ()
    recorte.Transform = DB.Transform.Identity
    recorte.Min = DB.XYZ(mn[0] - m, mn[1] - m, z0 - 0.40 / PIE)
    recorte.Max = DB.XYZ(mx[0] + m, mx[1] + m, nivel.ProjectElevation + corte_m / PIE)
    vista = _nueva_isometrica(doc, DB, u"3D · Planta " + nivel.Name, recorte, DB.XYZ(*_frente(esquina, caida)),
                              _fase_mas_reciente(doc, DB, muros or elementos))
    _presentar(doc, DB, vista, estilo, plantilla)
    encuadrar(doc, DB, vista, recorte)
    return vista


def seccion_3d(doc, DB, normal="y", fraccion=0.5, margen_m=1.0, estilo=None, plantilla=True, encuadre="casa"):
    """Seccion 3D del edificio completo: un plano vertical perpendicular a `normal`
    ("x" o "y") en `fraccion` de su extension; se quita la mitad del lado de la
    camara y se ve la cara cortada con profundidad. Dentro de una transaccion."""
    if normal not in ("x", "y"):
        raise ValueError('normal debe ser "x" o "y".')
    if not 0.05 <= fraccion <= 0.95:
        raise ValueError('La fraccion debe estar entre 0.05 y 0.95.')
    elementos = _elementos_edificio(doc, DB)
    muros = [e for e in elementos if _es(e, DB, "OST_Walls")]
    caja_xy = _caja(muros or elementos)
    caja_z = _caja(elementos)
    if caja_xy is None:
        raise ValueError('El modelo no tiene muros.')
    mn, mx = caja_xy
    casa = _caja_casa(doc, DB) if encuadre == "casa" else None
    if casa is not None:
        mn = [max(mn[0], casa[0][0]), max(mn[1], casa[0][1]), mn[2]]
        mx = [min(mx[0], casa[1][0]), min(mx[1], casa[1][1]), mx[2]]
        margen_m = 0.0
    m = margen_m / PIE
    recorte = DB.BoundingBoxXYZ()
    recorte.Transform = DB.Transform.Identity
    zmin = caja_z[0][2] - 0.50 / PIE
    zmax = caja_z[1][2] + 0.50 / PIE
    recorte.Min = DB.XYZ(mn[0] - m, mn[1] - m, zmin)
    recorte.Max = DB.XYZ(mx[0] + m, mx[1] + m, zmax)
    largo_x = mx[0] - mn[0]
    largo_y = mx[1] - mn[1]
    if normal == "x":
        corte = mn[0] + fraccion * largo_x
        recorte.Min = DB.XYZ(corte, recorte.Min.Y, zmin)
        frente = DB.XYZ(1, 0.45, -0.40)
        longitudinal = largo_y > largo_x
    else:
        corte = mn[1] + fraccion * largo_y
        recorte.Min = DB.XYZ(recorte.Min.X, corte, zmin)
        frente = DB.XYZ(0.45, 1, -0.40)
        longitudinal = largo_x >= largo_y
    nombre = u"3D · Secci\u00f3n " + (u"longitudinal" if longitudinal else u"transversal")
    vista = _nueva_isometrica(doc, DB, nombre, recorte, frente, _fase_mas_reciente(doc, DB, muros))
    _presentar(doc, DB, vista, estilo, plantilla)
    return vista


def secciones_3d(doc, DB, fraccion=0.5, **opciones):
    """Las dos secciones 3D (longitudinal y transversal). Devuelve [View3D, View3D]."""
    return [seccion_3d(doc, DB, "y", fraccion, **opciones), seccion_3d(doc, DB, "x", fraccion, **opciones)]


def mejor_esquina(doc, DB):
    """La esquina desde la que se ve la fachada principal: la que tiene mas puertas y
    ventanas mirando a la camara (la cara con la entrada y los ventanales), no la
    medianera ciega. Devuelve "SO", "SE", "NE" o "NO".

    FacingOrientation no dice lo mismo en todas las familias (unas apuntan hacia
    fuera y otras hacia dentro), asi que su signo se corrige con el centro de la
    casa: la normal de cada hueco apunta siempre hacia fuera."""
    huecos = []
    for bic in (DB.BuiltInCategory.OST_Windows, DB.BuiltInCategory.OST_Doors):
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            try:
                p = e.Location.Point
                f = e.FacingOrientation
                ancho = e.Symbol.get_Parameter(DB.BuiltInParameter.FAMILY_WIDTH_PARAM)
                w = ancho.AsDouble() if ancho is not None and ancho.AsDouble() > 0 else 3.0
                huecos.append((p.X, p.Y, f.X, f.Y, w))
            except Exception:
                pass
    if not huecos:
        return "SO"
    cx = sum(h[0] for h in huecos) / len(huecos)
    cy = sum(h[1] for h in huecos) / len(huecos)
    normales = []
    for x, y, fx, fy, w in huecos:
        if fx * (x - cx) + fy * (y - cy) < 0:
            fx, fy = -fx, -fy
        normales.append((fx, fy, w))
    mejor, puntos = "SO", -1.0
    for nombre, (dx, dy) in ESQUINAS.items():
        # La camara mira hacia (dx, dy): ve las caras cuya normal apunta hacia (-dx, -dy).
        n = (-dx / 1.4142, -dy / 1.4142)
        total = sum(w * max(0.0, fx * n[0] + fy * n[1]) for fx, fy, w in normales)
        if total > puntos:
            mejor, puntos = nombre, total
    return mejor


def exterior_3d(doc, DB, esquina=None, margen_m=1.5, estilo=None, plantilla=True):
    """La casa entera por fuera, en isometrica y sin cortes, desde la misma esquina
    que la planta 3D: la parte de arriba de una lamina tipo Pinterest. Sin esquina,
    la de la fachada principal (mejor_esquina); pasar la misma a planta_3d.
    El encuadre es la casa (elementos interiores + margen), no el solar."""
    elementos = _elementos_edificio(doc, DB)
    caja = _caja(elementos)
    if caja is None:
        raise ValueError('El modelo no tiene elementos del edificio.')
    mn, mx = caja
    casa = _caja_casa(doc, DB)
    if casa is not None:
        mn = [max(mn[0], casa[0][0]), max(mn[1], casa[0][1]), mn[2]]
        mx = [min(mx[0], casa[1][0]), min(mx[1], casa[1][1]), mx[2]]
    m = margen_m / PIE
    recorte = DB.BoundingBoxXYZ()
    recorte.Transform = DB.Transform.Identity
    recorte.Min = DB.XYZ(mn[0] - m, mn[1] - m, mn[2] - 0.30 / PIE)
    recorte.Max = DB.XYZ(mx[0] + m, mx[1] + m, mx[2] + 0.50 / PIE)
    muros = [e for e in elementos if _es(e, DB, "OST_Walls")]
    esquina = esquina or camara_fachada(doc, DB)
    vista = _nueva_isometrica(doc, DB, u"3D · Exterior", recorte, DB.XYZ(*_frente(esquina, 0.70)),
                              _fase_mas_reciente(doc, DB, muros or elementos))
    _presentar(doc, DB, vista, estilo, plantilla)
    return vista
