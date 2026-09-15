# -*- coding: utf-8 -*-
"""Plantas sanitarias segun el R-008 del MOPC (IronPython, dentro de Revit).

    import is_planta
    r = is_planta.proyecto(doc, DB, app)                 # AP, AR y pluvial de CADA nivel + desague de techo
    r = is_planta.agua_potable(doc, DB, app, "Nivel 2")  # una sola planta

Lo que pide el R-008 (2010) y como se cumple:
  Art. 6 b, d, f  planta de agua potable, de aguas residuales y de pluviales de cada
                  nivel, y planta de desague de techo: «IS Agua potable <nivel>»,
                  «IS Agua residual <nivel>», «IS Pluvial <nivel>», «IS Desagüe de techo».
  Art. 9          escala no menor de 1:100: se dibuja a 1:50.
  Art. 12-14      tuberias exteriores e interiores con diametro, pendiente y sentido
                  del flujo, cajas de inspeccion, trampa de grasa y disposicion final;
                  espacios identificados y cada aparato en su sitio.
  Art. 127        simbolos y abreviaturas del MOPC (Anexo 1 h): A.F. discontinua, A.C.
                  trazo y punto, arrastre continua, B.D. circulo negro, C.V., C.I.,
                  T.G., VP, C.E., B.P. y S con flecha.
  Art. 105/110    pluvial separado del sanitario y con su propia salida.
  Art. 133-135    C.I. en cada empalme de planta baja, en cada cambio de direccion, a
                  no mas de 15 m y antes de la acometida; T.G. de 1.00 x 0.80 a no mas
                  de 5 m del fregadero.
  Tablas 15-16    bajantes y colector pluvial por area de techo a 100 mm/h.

Cada planta es una vista NUEVA del nivel (ViewPlan.Create), no un duplicado de la
arquitectonica: sin plantilla, sin electricidad, sin mobiliario ni cotas; quedan
muros, huecos, escaleras, aparatos y el nombre de cada espacio.

La casa se resuelve entera antes de dibujar (_modelo): en cada nivel hay un nucleo
humedo por espacio con aparatos, con su punto de salida en el muro que da al
exterior mas cercano. Ahi van, en plantas altas, la bajante (B.D.) y a su lado la
columna de ventilacion (C.V.) y las columnas de agua (C.A.F./C.A.C.) que suben
desde el 1er nivel, asi que las plantas de todos los niveles cuadran entre si. En
el 1er nivel el colector va FUERA de la casa, a ANILLO_M de los espacios, con C.I.
en los empalmes, las esquinas y cada 15 m, hasta la salida por el frente.

Lo que es criterio y no norma va marcado CRITERIO DEL ESTUDIO.
"""
import math
import os
import sys

FT = 1.0 / 0.3048
M = 0.3048
ESCALA = 50
PREFIJO_AP = "IS Agua potable "
PREFIJO_AR = "IS Agua residual "
PREFIJO_PL = "IS Pluvial "
VISTA_TECHO = "IS Desag\xfce de techo"
TITULO = {"ap": "DETALLE PLANTA SANITARIA AP %s", "ar": "DETALLE PLANTA SANITARIA AR %s",
          "pl": "DETALLE PLANTA DESAGUE PLUVIAL %s", "techo": "DETALLE PLANTA DESAGUE DE TECHO",
          "iso_ap": "ISOM\xc9TRICA DE AGUA POTABLE", "iso_ar": "ISOM\xc9TRICA DE AGUAS RESIDUALES",
          "iso_pl": "ISOM\xc9TRICA DE DESAG\xdcE PLUVIAL"}
# Isometricas (R-008 Art. 6 c, e, g; 12 d, 13 d, 14 d): vistas de dibujo sin escala
ISO = {"iso_ap": "IS Isom\xe9trico AP", "iso_ar": "IS Isom\xe9trico AR", "iso_pl": "IS Isom\xe9trico pluvial"}
ESCALA_ISO = 75       # tamano de letra en la lamina; el dibujo va «NO ESC.»
ZF = 2.0              # CRITERIO DEL ESTUDIO: las alturas se dibujan al doble para que los niveles no se monten
ORDINAL = {"Nivel 1": "1ER NIVEL", "Nivel 2": "2DO NIVEL", "Nivel 3": "3ER NIVEL", "Nivel 4": "4TO NIVEL"}
# CRITERIO DEL ESTUDIO: colector sanitario a 1.75 m de la cara de los espacios (cabe
# la T.G. de 1.00 x 0.80 entre el muro y el colector) y pluvial 20 cm mas afuera.
ANILLO_M = 1.75
ANILLO_PL_M = 1.95
SALIDA = "S"            # lado de la calle; el sur del modelo si no se indica otro
CADA_M = 15.0           # Art. 133 b
NORMAL = {"S": (0.0, -1.0), "N": (0.0, 1.0), "O": (-1.0, 0.0), "E": (1.0, 0.0)}

# estilo -> (grosor, patron). Negro, como la leyenda del MOPC (Anexo 1 h).
ESTILOS = {
    "IS Agua fria": (3, "IS Discontinua"),
    "IS Agua caliente": (3, "IS Trazo y punto"),
    "IS Agua residual": (5, None),
    "IS Pluvial": (5, None),
    "IS Techo": (2, None),
    "IS Ventilacion": (2, None),
    "IS Guia": (1, None),
}
PATRONES = {"IS Discontinua": (("d", 3.0), ("s", 1.5)),
            "IS Trazo y punto": (("d", 3.0), ("s", 1.0), ("p", 0.0), ("s", 1.0))}
TEXTOS = {"IS Texto": (2.0, 0), "IS Sigla": (2.5, 1), "IS Titulo 5mm": (5.0, 1)}
OCULTAR = ("OST_LightingFixtures", "OST_LightingDevices", "OST_ElectricalFixtures", "OST_ElectricalEquipment",
           "OST_CommunicationDevices", "OST_DataDevices", "OST_FireAlarmDevices", "OST_SecurityDevices",
           "OST_NurseCallDevices", "OST_TelephoneDevices", "OST_Conduit", "OST_ConduitFitting", "OST_CableTray",
           "OST_CableTrayFitting", "OST_MechanicalEquipment", "OST_DuctCurves", "OST_DuctTerminal",
           "OST_Furniture", "OST_FurnitureSystems", "OST_Planting", "OST_Entourage", "OST_Parking", "OST_Site",
           "OST_Topography", "OST_Toposolid", "OST_Ceilings", "OST_Dimensions", "OST_Grids", "OST_Sections",
           "OST_Elev", "OST_Callouts", "OST_DoorTags", "OST_WindowTags", "OST_Viewers", "OST_ReferencePoints",
           "OST_CLines", "OST_RoomSeparationLines", "OST_Levels", "OST_SpotElevations", "OST_SiteProperty",
           "OST_SitePropertyLineSegment", "OST_BuildingPad",
           "OST_SectionBox")      # las cajas de seccion de las vistas 3D se veian como un rectangulo en el techo


def _motor():
    d = os.path.dirname(os.path.abspath(__file__))
    if d not in sys.path:
        sys.path.append(d)


def _ordinal(nombre):
    return ORDINAL.get(nombre, nombre.upper())


def _dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


# --------------------------------------------------------------------------- estilos

def _patron(doc, DB, nombre):
    e = DB.LinePatternElement.GetLinePatternElementByName(doc, nombre)
    if e is not None:
        return e
    from System.Collections.Generic import List
    tipos = {"d": DB.LinePatternSegmentType.Dash, "s": DB.LinePatternSegmentType.Space,
             "p": DB.LinePatternSegmentType.Dot}
    segs = List[DB.LinePatternSegment]()
    for t, mm in PATRONES[nombre]:
        segs.Add(DB.LinePatternSegment(tipos[t], mm / 304.8))
    lp = DB.LinePattern(nombre)
    lp.SetSegments(segs)
    return DB.LinePatternElement.Create(doc, lp)


def _estilo(doc, DB, nombre):
    """Estilo de linea IS (se crea o se pone al dia: negro, grosor y patron de la leyenda)."""
    lineas = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
    sub = None
    for s in lineas.SubCategories:
        if s.Name == nombre:
            sub = s
            break
    if sub is None:
        sub = doc.Settings.Categories.NewSubcategory(lineas, nombre)
    grosor, patron = ESTILOS[nombre]
    sub.SetLineWeight(grosor, DB.GraphicsStyleType.Projection)
    sub.LineColor = DB.Color(0, 0, 0)
    pid = _patron(doc, DB, patron).Id if patron else DB.LinePatternElement.GetSolidPatternId()
    sub.SetLinePatternId(pid, DB.GraphicsStyleType.Projection)
    return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)


def _tipo_texto(doc, DB, nombre="IS Texto"):
    tipos = list(DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType))
    t = None
    for x in tipos:
        p = x.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        if p and p.AsString() == nombre:
            t = x
            break
    if t is None:
        def tam(x):
            p = x.get_Parameter(DB.BuiltInParameter.TEXT_SIZE)
            return p.AsDouble() if p else 1.0
        t = min(tipos, key=tam).Duplicate(nombre)
    mm, negrita = TEXTOS[nombre]
    for bip, val in ((DB.BuiltInParameter.TEXT_SIZE, mm / 304.8), (DB.BuiltInParameter.TEXT_STYLE_BOLD, negrita),
                     (DB.BuiltInParameter.TEXT_BACKGROUND, 1)):
        p = t.get_Parameter(bip)
        if p and not p.IsReadOnly:
            p.Set(float(val) if p.StorageType == DB.StorageType.Double else int(val))
    return t


# --------------------------------------------------------------------------- lectura del modelo

def _nivel(doc, DB, nombre):
    return [l for l in DB.FilteredElementCollector(doc).OfClass(DB.Level) if l.Name == nombre][0]


def _aparatos(doc, DB, nivel, habs):
    """Aparatos sanitarios del nivel, en metros, cada uno con su espacio (el que lo
    contiene de verdad: IsPointInRoom, del mas pequeno al mas grande)."""
    import is_reglas
    por_area = sorted(habs, key=lambda h: h["area_m2"])
    z = nivel.Elevation + 1.0 * FT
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
            hab = None
            for h in por_area:
                try:
                    if h["elemento"].IsPointInRoom(DB.XYZ(x * FT, y * FT, z)):
                        hab = h
                        break
                except Exception:
                    pass
            if hab is None:
                for h in por_area:
                    x0, y0, x1, y1 = h["caja"]
                    if x0 - 0.15 <= x <= x1 + 0.15 and y0 - 0.15 <= y <= y1 + 0.15:
                        hab = h
                        break
            instancias.append({"familia": familia, "x": x, "y": y, "habitacion": hab["nombre"] if hab else "",
                               "hab": hab, "nivel": nivel.Name})
    return is_reglas.aparatos(instancias)


def _salida(caja, cx, cy, anillo):
    """Por que muro sale el nucleo: el lado del colector mas cercano a sus aparatos.
    Devuelve (lado, punto en el muro, punto en el colector, direccion a lo largo del muro)."""
    x0, y0, x1, y1 = caja
    X0, Y0, X1, Y1 = anillo

    def cl(v, a, b):
        return (a + b) / 2.0 if a > b else min(max(v, a), b)
    yy = cl(cy, y0 + 0.25, y1 - 0.25)
    xx = cl(cx, x0 + 0.25, x1 - 0.25)
    ops = [(cx - X0, "O", (x0 + 0.12, yy), (X0, yy), (0.0, 1.0)),
           (X1 - cx, "E", (x1 - 0.12, yy), (X1, yy), (0.0, 1.0)),
           (cy - Y0, "S", (xx, y0 + 0.12), (xx, Y0), (1.0, 0.0)),
           (Y1 - cy, "N", (xx, y1 - 0.12), (xx, Y1), (1.0, 0.0))]
    o = min(ops, key=lambda o: o[0])
    return o[1], o[2], o[3], o[4]


def _sobre_muro(P, along, d, caja):
    x0, y0, x1, y1 = caja
    x = min(max(P[0] + along[0] * d, x0 + 0.12), x1 - 0.12)
    y = min(max(P[1] + along[1] * d, y0 + 0.12), y1 - 0.12)
    return (x, y)


def _pared(a):
    """Salida de agua del aparato: en el muro de su espacio mas cercano."""
    h = a.get("hab")
    if not h:
        return (a["x"], a["y"]), (1.0, 0.0)
    x0, y0, x1, y1 = h["caja"]
    x, y = a["x"], a["y"]
    ops = [(x - x0, (x0 + 0.10, y), (0.0, 1.0)), (x1 - x, (x1 - 0.10, y), (0.0, 1.0)),
           (y - y0, (x, y0 + 0.10), (1.0, 0.0)), (y1 - y, (x, y1 - 0.10), (1.0, 0.0))]
    o = min(ops, key=lambda o: o[0])
    return o[1], o[2]


def _nucleos(piso, anillo):
    import is_reglas
    grupos = {}
    for a in piso["aparatos"]:
        h = a.get("hab")
        clave = (h["numero"] or str(h["id"])) if h else "?"
        grupos.setdefault(clave, []).append(a)
    nucleos = []
    for clave in sorted(grupos, key=str):
        lista = grupos[clave]
        h = lista[0].get("hab")
        cx = sum(a["x"] for a in lista) / len(lista)
        cy = sum(a["y"] for a in lista) / len(lista)
        caja = h["caja"] if h else (cx - 0.5, cy - 0.5, cx + 0.5, cy + 0.5)
        lado, P, Q, along = _salida(caja, cx, cy, anillo)
        clases = set(a["clase"] for a in lista)
        c = {"hab": h, "nombre": h["nombre"] if h else "?", "caja": caja, "aparatos": lista, "cx": cx, "cy": cy,
             "lado": lado, "P": P, "Q": Q, "along": along, "nivel": piso["nivel"].Name,
             "inodoro": "inodoro" in clases, "grasa": "fregadero" in clases,
             "n_af": len([a for a in lista if a.get("af")]), "n_ac": len([a for a in lista if a.get("ac")])}
        c["cv"] = _sobre_muro(P, along, 0.30, caja)
        c["caf"] = _sobre_muro(P, along, -0.30, caja)
        c["cac"] = _sobre_muro(P, along, -0.50, caja)
        # bajante: Ø4" con inodoro (R-008); Ø3" el resto, como las del Anexo 1 d/e
        c["bd"] = is_reglas.RED["ar"]["inodoro"] if c["inodoro"] else '3"'
        nucleos.append(c)
    return nucleos


def _techo(doc, DB, pisos, huella, obst=None):
    """La losa o cubierta que tapa la casa: la mas baja por encima del ultimo nivel
    con espacios que cubra al menos la mitad de la huella."""
    import is_reglas
    arriba = pisos[-1]["nivel"].Elevation * M
    X0, Y0, X1, Y1 = huella
    mejor = None
    for cat in (DB.BuiltInCategory.OST_Roofs, DB.BuiltInCategory.OST_Floors):
        for e in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            bb = e.get_BoundingBox(None)
            if bb is None or bb.Max.Z * M < arriba + 2.0:
                continue
            c = (bb.Min.X * M, bb.Min.Y * M, bb.Max.X * M, bb.Max.Y * M)
            ix = max(0.0, min(c[2], X1) - max(c[0], X0))
            iy = max(0.0, min(c[3], Y1) - max(c[1], Y0))
            cubre = ix * iy / max(1e-6, (X1 - X0) * (Y1 - Y0))
            if cubre < 0.5:
                continue
            clave = (bb.Max.Z, -cubre)
            if mejor is None or clave < mejor[0]:
                mejor = (clave, e, c, bb.Max.Z * M)
    if mejor is None:
        return None
    _, e, caja, z = mejor
    nivel = doc.GetElement(e.LevelId) if e.LevelId != DB.ElementId.InvalidElementId else None
    contorno, huecos = _contorno_superior(DB, e, con_huecos=True)
    # R-008 Tablas 15 y 16: area de techo PROYECTADA en horizontal (no la inclinada)
    area = _area(contorno) if contorno else (caja[2] - caja[0]) * (caja[3] - caja[1])
    plano = _es_plano(DB, e)
    t = doc.GetElement(e.GetTypeId())
    p = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM) if t else None
    tipo = "%s : %s" % (e.Category.Name, p.AsString() if p else "?")
    # sobre la losa: muros (pretiles, bordillos) que parten el agua y plataformas
    # (base de tinacos) bajo las que no puede quedar una rejilla de bajante
    alturas, muros_techo, plataformas = [], [], []
    for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall):
        b = w.get_BoundingBox(None)
        if b is not None and abs(b.Min.Z * M - z) < 0.10 and b.Max.Z * M > z + 0.10 and \
                caja[0] - 0.3 <= (b.Min.X + b.Max.X) / 2 * M <= caja[2] + 0.3 and \
                caja[1] - 0.3 <= (b.Min.Y + b.Max.Y) / 2 * M <= caja[3] + 0.3:
            alturas.append(b.Max.Z * M - z)
            muros_techo.append((b.Min.X * M, b.Min.Y * M, b.Max.X * M, b.Max.Y * M))
    for cat in (DB.BuiltInCategory.OST_Floors, DB.BuiltInCategory.OST_GenericModel,
                DB.BuiltInCategory.OST_MechanicalEquipment, DB.BuiltInCategory.OST_PlumbingFixtures):
        for f in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            b = f.get_BoundingBox(None)
            if b is not None and f.Id != e.Id and b.Min.Z * M > z + 0.20 and \
                    caja[0] <= (b.Min.X + b.Max.X) / 2 * M <= caja[2] and caja[1] <= (b.Min.Y + b.Max.Y) / 2 * M <= caja[3]:
                plataformas.append(((b.Min.X * M - 0.15, b.Min.Y * M - 0.15, b.Max.X * M + 0.15, b.Max.Y * M + 0.15),
                                    "plataforma sobre el techo"))
    bajantes, ajustes = _bajantes_en_esquinas(doc, DB, pisos, caja, area, contorno, obst, plataformas)
    zonas = _zonas_sin_desague(contorno, muros_techo, bajantes) if contorno and bajantes else []
    # espacios del ultimo nivel sin losa encima: el techo del modelo no los cubre
    if contorno:
        piso = pisos[-1]
        zc = piso["nivel"].Elevation + 1.0 * FT
        for h in piso["habs"]:
            x0, y0, x1, y1 = h["caja"]
            fuera, total, paso = 0, 0, 0.25
            xs = [x0 + paso * (i + 0.5) for i in range(int((x1 - x0) / paso))]
            ys = [y0 + paso * (j + 0.5) for j in range(int((y1 - y0) / paso))]
            for x in xs:
                for y in ys:
                    try:
                        if not h["elemento"].IsPointInRoom(DB.XYZ(x * FT, y * FT, zc)):
                            continue
                    except Exception:
                        continue
                    total += 1
                    if not _dentro((x, y), contorno):
                        fuera += 1
            if fuera * paso * paso >= 0.5:
                ajustes.append("%s (%s) queda %.1f m2 sin losa de techo encima: la losa del modelo tiene un entrante "
                               "ahi; si el techo es completo hay que corregir el contorno de la losa"
                               % (h["nombre"], _ordinal(piso["nivel"].Name), fuera * paso * paso))
    for zn in zonas:
        ajustes.append("zona del techo de %.1f m2 [%.2f %.2f - %.2f %.2f] cerrada por pretiles o bordillos y sin "
                       "bajante: prever gargola o bajante propio (R-008 Art. 14 c)" % ((zn["area_m2"],) + zn["caja"]))
    return {"caja": caja, "area_m2": area, "nivel": nivel, "z": z, "contorno": contorno, "huecos": huecos,
            "plano": plano, "tipo": tipo, "ajustes": ajustes, "zonas_sin_desague": zonas,
            "muros_techo": muros_techo,
            # altura tipica (mediana): una caseta o un tinaco sobre el techo no es el pretil
            "pretiles": {"muros": len(alturas),
                         "altura_m": round(sorted(alturas)[len(alturas) // 2], 2) if alturas else 0.0},
            "bajantes": bajantes or is_reglas.bajantes_de_techo(caja, area)}


def _area(poli):
    return abs(sum(poli[i][0] * poli[i - 1][1] - poli[i - 1][0] * poli[i][1] for i in range(len(poli)))) / 2.0


def _es_plano(DB, e):
    """Techo plano: todas sus caras superiores horizontales (y, si es cubierta, sin pendiente)."""
    try:
        for r in DB.HostObjectUtils.GetTopFaces(e):
            f = e.GetGeometryObjectFromReference(r)
            if f.ComputeNormal(DB.UV(0.5, 0.5)).Z < 0.999:
                return False
        p = e.get_Parameter(DB.BuiltInParameter.ROOF_SLOPE)
        if p and p.HasValue and abs(p.AsDouble()) > 1e-4:
            return False
        return True
    except Exception:
        return None


def _contorno_superior(DB, e, con_huecos=False):
    """Contorno real de la cara superior de la losa (no su caja: la losa puede tener
    volados y entrantes). Lista de puntos en metros, o None. Con `con_huecos`
    devuelve tambien los lazos interiores (huecos de la losa)."""
    lazos = []
    try:
        for r in DB.HostObjectUtils.GetTopFaces(e):
            f = e.GetGeometryObjectFromReference(r)
            for lazo in f.GetEdgesAsCurveLoops():
                pts = []
                for c in lazo:
                    for q in list(c.Tessellate())[:-1]:
                        pts.append((q.X * M, q.Y * M))
                if len(pts) >= 3:
                    lazos.append(pts)
    except Exception:
        pass
    lazos.sort(key=lambda l: -_area(l))
    exterior = lazos[0] if lazos else None
    return (exterior, lazos[1:]) if con_huecos else exterior


def _dentro(p, poli):
    x, y = p
    dentro = False
    j = len(poli) - 1
    for i in range(len(poli)):
        xi, yi = poli[i]
        xj, yj = poli[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            dentro = not dentro
        j = i
    return dentro


def _esquinas_convexas(doc, DB, piso):
    """Esquinas exteriores (convexas) de los muros del ultimo nivel con espacios:
    en la esquina de muros, solo uno de los cuatro cuadrantes cae dentro de la casa."""
    nivel = piso["nivel"]
    z = nivel.Elevation + 1.0 * FT
    cuartos = [h["elemento"] for h in piso["habs"]]

    def en_casa(x, y):
        for r in cuartos:
            try:
                if r.IsPointInRoom(DB.XYZ(x * FT, y * FT, z)):
                    return True
            except Exception:
                pass
        return False
    puntos = []
    for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall):
        bb = w.get_BoundingBox(None)
        lc = w.Location
        if bb is None or not (bb.Min.Z <= z <= bb.Max.Z) or not isinstance(lc, DB.LocationCurve) \
                or not isinstance(lc.Curve, DB.Line):
            continue
        for k in (0, 1):
            q = lc.Curve.GetEndPoint(k)
            q = (q.X * M, q.Y * M)
            if not any(_dist(q, o[0]) < 0.05 for o in puntos):
                puntos.append((q, w.Width * M))
    fuera = []
    for q, ancho in puntos:
        d = max(0.4, ancho)
        cuad = [(sx, sy) for sx in (1, -1) for sy in (1, -1) if en_casa(q[0] + sx * d, q[1] + sy * d)]
        if len(cuad) == 1:
            fuera.append((q, cuad[0]))          # esquina y hacia donde van sus dos muros
    return fuera


# CRITERIO DEL ESTUDIO: en la esquina va la columna (en RD la llevan aunque el modelo
# no la dibuje): el bajante se empotra en el muro a 35 cm como minimo de la esquina.
DE_LA_ESQUINA_M = 0.35


def _bajantes_en_esquinas(doc, DB, pisos, caja, area, contorno, obst=None, plataformas=()):
    """Cuatro bajantes pluviales (R-008 Anexo 1 g) junto a las esquinas EXTERIORES
    reales de la casa mas cercanas a las cuatro esquinas del techo: en el muro, fuera
    de la columna de la esquina, bajo la losa, y sin pasar por ventanas, puertas ni
    columnas en NINGUN nivel. El area se reparte y el Ø sale de la Tabla 15."""
    import is_reglas
    esquinas = [(q, c) for q, c in _esquinas_convexas(doc, DB, pisos[-1]) if contorno is None or _dentro(q, contorno)]
    if not esquinas:
        return None, []
    todos = list(range(len(pisos)))
    x0, y0, x1, y1 = caja
    elegidas, ajustes = [], []
    for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        libres = [e for e in esquinas if e[0] not in [x[0] for x in elegidas]]
        if not libres:
            continue
        q, (sx, sy) = min(libres, key=lambda e: _dist(e[0], c))
        punto = None
        d = DE_LA_ESQUINA_M
        while punto is None and d <= 2.5:
            for ux, uy in ((sx, 0.0), (0.0, sy)):       # a lo largo de cada uno de los dos muros
                cand = (q[0] + ux * d, q[1] + uy * d)
                if (contorno is None or _dentro(cand, contorno)) and _choque(cand, todos, obst) is None and \
                        _choque(cand, [0], [list(plataformas)]) is None:
                    punto = cand
                    break
            d += 0.15
        if punto is None:
            punto = (q[0] + sx * DE_LA_ESQUINA_M, q[1])
            ajustes.append("bajante pluvial junto a (%.2f, %.2f): no hay tramo de muro libre de huecos a menos "
                           "de 2.5 m de la esquina; revisar" % q)
        elif d - 0.15 > DE_LA_ESQUINA_M + 1e-6:
            ajustes.append("bajante pluvial junto a la esquina (%.2f, %.2f) corrido a %.2f m de ella para no pasar "
                           "por una ventana, puerta o plataforma" % (q[0], q[1], d - 0.15))
        elegidas.append((punto, q))
    parte = area / len(elegidas)
    diam = is_reglas.bajante_pluvial(parte)
    return [{"x": p[0], "y": p[1], "area_m2": parte, "diametro": diam, "esquina": q} for p, q in elegidas], ajustes


def _zonas_sin_desague(contorno, muros, bajantes, paso=0.10):
    """Partes del techo a las que el agua no llega a ningun bajante: el techo en
    celdas de `paso`, los muros sobre la losa como barrera, y se inunda desde cada
    bajante. Devuelve [{"area_m2", "caja", "centro"}] de lo que queda seco."""
    xs = [p[0] for p in contorno]
    ys = [p[1] for p in contorno]
    x0, y0 = min(xs), min(ys)
    nx, ny = int((max(xs) - x0) / paso) + 1, int((max(ys) - y0) / paso) + 1

    def muro(x, y):
        for a, b, c, d in muros:
            if a - 0.02 <= x <= c + 0.02 and b - 0.02 <= y <= d + 0.02:
                return True
        return False
    libre = {}
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + 0.5) * paso, y0 + (j + 0.5) * paso
            if _dentro((x, y), contorno) and not muro(x, y):
                libre[(i, j)] = (x, y)
    visto = set()
    for b in bajantes:
        # la rejilla esta al pie del muro: la celda libre mas cercana, a menos de 0.6 m
        cerca = [(abs(x - b["x"]) + abs(y - b["y"]), k) for k, (x, y) in libre.items()
                 if abs(x - b["x"]) < 0.6 and abs(y - b["y"]) < 0.6]
        if not cerca:
            continue
        pila = [min(cerca)[1]]
        while pila:
            k = pila.pop()
            if k in visto or k not in libre:
                continue
            visto.add(k)
            i, j = k
            pila.extend(((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)))
    zonas, resto = [], set(libre) - visto
    while resto:
        k0 = resto.pop()
        comp, pila = [k0], [k0]
        while pila:
            i, j = pila.pop()
            for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if k in resto:
                    resto.discard(k)
                    comp.append(k)
                    pila.append(k)
        area = len(comp) * paso * paso
        if area >= 0.5:
            pts = [libre[k] for k in comp]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            zonas.append({"area_m2": round(area, 1), "centro": (cx, cy),
                          "caja": (min(p[0] for p in pts), min(p[1] for p in pts),
                                   max(p[0] for p in pts), max(p[1] for p in pts))})
    return zonas


# --------------------------------------------------------------------------- obstaculos

def _obstaculos(doc, DB, pisos, holgura=0.12):
    """Ventanas, puertas y columnas que cortan cada nivel (por altura, no por su
    nivel: una ventana alta puede ocupar dos). Cajas en planta con holgura."""
    rangos = []
    for k, p in enumerate(pisos):
        z0 = p["nivel"].Elevation * M
        z1 = pisos[k + 1]["nivel"].Elevation * M if k + 1 < len(pisos) else z0 + 3.0
        rangos.append((z0, z1))
    obst = [[] for _ in pisos]
    for cat, que in ((DB.BuiltInCategory.OST_Windows, "ventana"), (DB.BuiltInCategory.OST_Doors, "puerta"),
                     (DB.BuiltInCategory.OST_StructuralColumns, "columna"), (DB.BuiltInCategory.OST_Columns, "columna")):
        for e in DB.FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
            b = e.get_BoundingBox(None)
            if b is None:
                continue
            a, c = b.Min.Z * M, b.Max.Z * M
            caja = (b.Min.X * M - holgura, b.Min.Y * M - holgura, b.Max.X * M + holgura, b.Max.Y * M + holgura)
            for k, (z0, z1) in enumerate(rangos):
                if a < z1 - 0.05 and c > z0 + 0.05:
                    obst[k].append((caja, que))
    return obst


def _choque(p, niveles, obst):
    """(que, nivel) del primer hueco o columna en el que cae el punto, o None."""
    if not obst:
        return None
    for k in niveles:
        for (x0, y0, x1, y1), que in obst[k]:
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
                return que, k
    return None


def _deslizar(p, along, caja, niveles, obst, ocupados=(), paso=0.15, maximo=1.5):
    """Corre el punto a lo largo de su muro hasta que no cae en huecos ni columnas en
    ninguno de los `niveles` que atraviesa. Devuelve (punto, distancia o None)."""
    x0, y0, x1, y1 = caja
    for i in range(int(maximo / paso) + 1):
        for s in ((1,) if i == 0 else (1, -1)):
            d = i * paso * s
            q = (p[0] + along[0] * d, p[1] + along[1] * d)
            if not (x0 + 0.10 <= q[0] <= x1 - 0.10 and y0 + 0.10 <= q[1] <= y1 - 0.10):
                continue
            if _choque(q, niveles, obst) is None and all(_dist(q, o) >= 0.18 for o in ocupados):
                return q, d
    return p, None


def _perimetro(caja, p, niveles, obst, ocupados=(), paso=0.15, retiro=0.12):
    """Si en su muro no hay sitio, cualquier otro muro del mismo espacio: puntos del
    contorno (a `retiro` de la cara) del mas cercano al mas lejano."""
    x0, y0, x1, y1 = caja[0] + retiro, caja[1] + retiro, caja[2] - retiro, caja[3] - retiro
    cand = []
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(1, int(_dist(a, b) / paso))
        for i in range(n + 1):
            cand.append((a[0] + (b[0] - a[0]) * i / float(n), a[1] + (b[1] - a[1]) * i / float(n)))
    for q in sorted(cand, key=lambda q: _dist(q, p)):
        if _choque(q, niveles, obst) is None and all(_dist(q, o) >= 0.18 for o in ocupados):
            return q
    return None


def _librar(mod, obst):
    """Bajantes, ventilaciones y columnas de agua fuera de ventanas, puertas y columnas
    en TODOS los niveles que atraviesan (la BD baja hasta el 1er nivel, la CV sube al
    techo, la CAF/CAC sube desde el 1er nivel). Devuelve lo que se corrio y por que."""
    pisos = mod["pisos"]
    n = len(pisos)
    X0, Y0, X1, Y1 = mod["anillo"]
    ajustes = []

    def anotar(que, c, d, antes, k, otro_muro=False):
        donde = "%s del %s" % (antes[0], _ordinal(pisos[antes[1]]["nivel"].Name))
        if d is None:
            ajustes.append("%s de %s (%s) cae en %s y el espacio no tiene muro libre: revisar a mano"
                           % (que, c["nombre"], _ordinal(c["nivel"]), donde))
        elif otro_muro:
            ajustes.append("%s de %s (%s) pasada a otro muro del espacio (%.2f m): caia en %s"
                           % (que, c["nombre"], _ordinal(c["nivel"]), d, donde))
        else:
            ajustes.append("%s de %s (%s) corrida %.2f m: caia en %s"
                           % (que, c["nombre"], _ordinal(c["nivel"]), abs(d), donde))

    def librar(punto, c, ks, ocup):
        """(punto libre, distancia, otro_muro). Primero a lo largo de su muro; si no, otro muro."""
        q, d = _deslizar(punto, c["along"], c["caja"], ks, obst, ocup)
        if d is not None:
            return q, d, False
        q = _perimetro(c["caja"], punto, ks, obst, ocup)
        if q is not None:
            return q, _dist(q, punto), True
        return punto, None, False
    for k, p in enumerate(pisos):
        for c in p["nucleos"]:
            if k > 0:
                ks = list(range(0, k + 1))
                antes = _choque(c["P"], ks, obst)
                if antes:
                    c["P"], d, otro = librar(c["P"], c, ks, [])
                    anotar("BD", c, d, antes, k, otro)
                    if otro:                          # otro muro: su salida al colector cambia de lado
                        X0h, Y0h, X1h, Y1h = mod["huella"]
                        px, py = c["P"]
                        c["lado"] = min((px - X0h, "O"), (X1h - px, "E"), (py - Y0h, "S"), (Y1h - py, "N"))[1]
                        c["along"] = (0.0, 1.0) if c["lado"] in ("O", "E") else (1.0, 0.0)
                    c["Q"] = (X0 if c["lado"] == "O" else X1, c["P"][1]) if c["lado"] in ("O", "E") \
                        else (c["P"][0], Y0 if c["lado"] == "S" else Y1)
            ocup = [c["P"]]
            # solo lo que el nucleo tiene de verdad: CV si tiene inodoro; CAF/CAC si es de planta alta
            for clave, off, ks, que, lleva in (("cv", 0.30, list(range(k, n)), "CV", c["inodoro"]),
                                               ("caf", -0.30, list(range(0, k + 1)), "CAF", k > 0 and c["n_af"]),
                                               ("cac", -0.50, list(range(0, k + 1)), "CAC", k > 0 and c["n_ac"])):
                base = _sobre_muro(c["P"], c["along"], off, c["caja"])
                if lleva:
                    antes = _choque(base, ks, obst)
                    if antes or any(_dist(base, o) < 0.18 for o in ocup):
                        q, d, otro = librar(base, c, ks, ocup)
                        if antes:
                            anotar(que, c, d, antes, k, otro)
                        base = q
                    ocup.append(base)
                c[clave] = base
    return ajustes


def _modelo(doc, DB, salida=SALIDA):
    """La casa resuelta: niveles con espacios, aparatos, nucleos, huella y techo."""
    _motor()
    import ie_planta, is_reglas
    reload(is_reglas)
    pisos = []
    for l in sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation):
        habs = ie_planta._habitaciones(doc, DB, l)
        if habs:
            pisos.append({"nivel": l, "habs": habs, "aparatos": _aparatos(doc, DB, l, habs)})
    if not pisos:
        raise Exception("el modelo no tiene espacios con area: coloca las habitaciones antes")
    cajas = [h["caja"] for p in pisos for h in p["habs"]]
    huella = (min(c[0] for c in cajas), min(c[1] for c in cajas), max(c[2] for c in cajas), max(c[3] for c in cajas))
    anillo = (huella[0] - ANILLO_M, huella[1] - ANILLO_M, huella[2] + ANILLO_M, huella[3] + ANILLO_M)
    anillo_pl = (huella[0] - ANILLO_PL_M, huella[1] - ANILLO_PL_M, huella[2] + ANILLO_PL_M, huella[3] + ANILLO_PL_M)
    for k, p in enumerate(pisos):
        p["indice"] = k
        p["planta_baja"] = (k == 0)
        p["nucleos"] = _nucleos(p, anillo)
    obst = _obstaculos(doc, DB, pisos)
    mod = {"pisos": pisos, "huella": huella, "anillo": anillo, "anillo_pl": anillo_pl, "salida": salida,
           "techo": _techo(doc, DB, pisos, huella, obst)}
    mod["ajustes"] = _librar(mod, obst) + (mod["techo"]["ajustes"] if mod["techo"] else [])
    return mod


def _piso(mod, nombre):
    for p in mod["pisos"]:
        if p["nivel"].Name == nombre:
            return p
    return None


# --------------------------------------------------------------------------- vistas

def _configurar(doc, DB, v, caja, techo=False):
    try:
        v.ViewTemplateId = DB.ElementId.InvalidElementId
    except Exception:
        pass
    v.Scale = ESCALA
    try:
        v.DetailLevel = DB.ViewDetailLevel.Medium
    except Exception:
        pass
    for nombre_cat in OCULTAR:
        bic = getattr(DB.BuiltInCategory, nombre_cat, None)
        if bic is None:
            continue
        try:
            v.SetCategoryHidden(DB.ElementId(bic), True)
        except Exception:
            pass
    try:
        ogs = DB.OverrideGraphicSettings()          # suelos sin trama de acabado
        ogs.SetSurfaceForegroundPatternVisible(False)
        ogs.SetSurfaceBackgroundPatternVisible(False)
        v.SetCategoryOverrides(DB.ElementId(DB.BuiltInCategory.OST_Floors), ogs)
    except Exception:
        pass
    if techo:
        vr = v.GetViewRange()
        vr.SetOffset(DB.PlanViewPlane.BottomClipPlane, -0.5 * FT)
        vr.SetOffset(DB.PlanViewPlane.ViewDepthPlane, -0.5 * FT)
        v.SetViewRange(vr)
    try:
        from System.Collections.Generic import List
        doc.Regenerate()
        ajenas = List[DB.ElementId]()
        for e in DB.FilteredElementCollector(doc, v.Id).OfClass(DB.CurveElement):
            if isinstance(e, DB.ModelCurve) and e.CanBeHidden(v):
                ajenas.Add(e.Id)
        if ajenas.Count:
            v.HideElements(ajenas)             # lineas de modelo del proyecto: no son de la instalacion
    except Exception:
        pass
    x0, y0, x1, y1 = caja
    bb = v.CropBox
    inv = bb.Transform.Inverse
    p0 = inv.OfPoint(DB.XYZ(x0 * FT, y0 * FT, 0))
    p1 = inv.OfPoint(DB.XYZ(x1 * FT, y1 * FT, 0))
    bb.Min = DB.XYZ(min(p0.X, p1.X), min(p0.Y, p1.Y), bb.Min.Z)
    bb.Max = DB.XYZ(max(p0.X, p1.X), max(p0.Y, p1.Y), bb.Max.Z)
    v.CropBoxActive = True
    v.CropBox = bb
    v.CropBoxVisible = False


def _vista(doc, DB, nivel, nombre, titulo, caja, techo=False):
    """Planta NUEVA del nivel. Si hay una con ese nombre que no es de Pascore (p. ej.
    el duplicado de la arquitectonica de la version anterior) se borra; si no se
    puede (esta abierta) se renombra «(anterior)» y se crea la nueva."""
    v = None
    for x in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if not x.IsTemplate and x.Name == nombre:
            v = x
            break
    if v is not None:
        p = v.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION)
        propia = p is not None and p.AsString() == titulo and v.GenLevel is not None and v.GenLevel.Id == nivel.Id
        if not propia:
            try:
                doc.Delete(v.Id)
            except Exception:
                nombres = set(x.Name for x in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan))
                k = 1
                while "%s (anterior %d)" % (nombre, k) in nombres:
                    k += 1
                v.Name = "%s (anterior %d)" % (nombre, k)
            v = None
    nueva = v is None
    if nueva:
        vft = [t for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType)
               if t.ViewFamily == DB.ViewFamily.FloorPlan][0]
        v = DB.ViewPlan.Create(doc, vft.Id, nivel.Id)
        v.Name = nombre
        v.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION).Set(titulo)
    _configurar(doc, DB, v, caja, techo)
    return v, nueva


def _limpiar(doc, DB, vista, estilos, textos):
    """Borra de la vista SOLO lo que dibujo Pascore (estilos IS, textos IS, simbolos IS)."""
    ids_estilo = set(e.Id for e in estilos.values())
    ids_texto = set(t.Id for t in textos.values())
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.CurveElement)):
        if isinstance(e, DB.DetailCurve) and e.LineStyle is not None and e.LineStyle.Id in ids_estilo:
            doc.Delete(e.Id)
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfClass(DB.TextNote)):
        if e.GetTypeId() in ids_texto:
            doc.Delete(e.Id)
    for e in list(DB.FilteredElementCollector(doc, vista.Id).OfCategory(DB.BuiltInCategory.OST_DetailComponents)
                  .WhereElementIsNotElementType()):
        try:
            if e.Symbol.FamilyName.startswith("IS "):
                doc.Delete(e.Id)
        except Exception:
            pass


def _espacios(doc, DB, vista, nivel, L):
    """Nombre de cada espacio (Art. 12 b y 13 b): etiqueta de habitacion del proyecto."""
    ya = set()
    for t in DB.FilteredElementCollector(doc, vista.Id).OfCategory(DB.BuiltInCategory.OST_RoomTags) \
            .WhereElementIsNotElementType():
        try:
            ya.add(t.TaggedLocalRoomId.ToString())
        except Exception:
            pass
    n = 0
    for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType():
        if r.Area <= 0 or r.LevelId != nivel.Id or r.Location is None:
            continue
        pt = r.Location.Point
        if r.Id.ToString() not in ya:
            try:
                doc.Create.NewRoomTag(DB.LinkElementId(r.Id), DB.UV(pt.X, pt.Y), vista.Id)
                n += 1
            except Exception:
                pass
        x, y = pt.X * M, pt.Y * M
        L.reservar(x - 1.1, y - 0.30, x + 1.1, y + 0.30)
    return n


# --------------------------------------------------------------------------- dibujo

class _Lienzo(object):
    """Dibuja en una vista: tramos, simbolos, rotulos (sin pisarse) y flechas."""

    def __init__(self, doc, DB, vista, simbolos, textos, estilos):
        self.doc, self.DB, self.vista = doc, DB, vista
        self.simbolos, self.textos, self.estilos = simbolos, textos, estilos
        self.ocupado = []
        tam = textos["IS Texto"].get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * vista.Scale
        self.alto = tam * 1.45
        self.car = tam * 0.78
        self.n_tramos = 0

    def reservar(self, x0, y0, x1, y1):
        self.ocupado.append((x0, y0, x1, y1))

    def _choca(self, c):
        return any(not (c[2] < o[0] or o[2] < c[0] or c[3] < o[1] or o[3] < c[1]) for o in self.ocupado)

    def tramo(self, a, b, estilo):
        DB = self.DB
        if _dist(a, b) < 0.02:
            return None
        c = self.doc.Create.NewDetailCurve(self.vista, DB.Line.CreateBound(DB.XYZ(a[0] * FT, a[1] * FT, 0),
                                                                         DB.XYZ(b[0] * FT, b[1] * FT, 0)))
        c.LineStyle = self.estilos[estilo]
        if estilo != "IS Guia":
            self.n_tramos += 1
        return c

    def ortogonal(self, a, b, estilo, primero_x=True):
        """Tuberia en L, como se dibuja en los juegos. Devuelve sus dos tramos."""
        codo = (b[0], a[1]) if primero_x else (a[0], b[1])
        self.tramo(a, codo, estilo)
        self.tramo(codo, b, estilo)
        return [(a, codo), (codo, b)]

    def simbolo(self, nombre, x, y):
        DB = self.DB
        import is_familias
        s = is_familias.FAMILIAS[nombre]
        mx, my = {"IS Registro": (s / 2, s / 2), "IS Trampa de grasa": (s / 2, s * 0.4)}.get(nombre, (s, s))
        self.reservar(x - mx, y - my, x + mx, y + my)
        return self.doc.Create.NewFamilyInstance(DB.XYZ(x * FT, y * FT, 0), self.simbolos[nombre], self.vista)

    def _medida(self, texto, tipo):
        lineas = texto.split("\r")
        k = 1.25 if tipo == "IS Sigla" else 1.0
        return max(len(l) for l in lineas) * self.car * k, len(lineas) * self.alto * k

    def _caja(self, x, y, w, h, ha, va, rot):
        s = abs(math.sin(rot))
        if s > 0.9:
            return (x - h / 2, y - w / 2, x + h / 2, y + w / 2)
        if s > 0.1:
            r = max(w, h) * 0.45
            return (x - r, y - r, x + r, y + r)
        x0 = {"iz": x, "ce": x - w / 2, "de": x - w}[ha]
        y1 = {"ar": y, "ce": y + h / 2, "ab": y + h}[va]
        return (x0, y1 - h, x0 + w, y1)

    def texto(self, x, y, texto, tipo="IS Texto", ha="iz", va="ce", rot=0.0, candidatos=None, evitar=True):
        DB = self.DB
        w, h = self._medida(texto, tipo)
        opciones = candidatos or [(x, y, ha, va)]
        elegido = None
        for cx, cy, cha, cva in opciones:
            c = self._caja(cx, cy, w, h, cha, cva, rot)
            if not evitar or not self._choca(c):
                elegido = (cx, cy, cha, cva, c)
                break
        if elegido is None:
            cx, cy, cha, cva = opciones[0]
            elegido = (cx, cy, cha, cva, self._caja(cx, cy, w, h, cha, cva, rot))
        cx, cy, cha, cva, c = elegido
        self.ocupado.append(c)
        op = DB.TextNoteOptions(self.textos[tipo].Id)
        op.HorizontalAlignment = {"iz": DB.HorizontalTextAlignment.Left, "ce": DB.HorizontalTextAlignment.Center,
                                  "de": DB.HorizontalTextAlignment.Right}[cha]
        op.VerticalAlignment = {"ar": DB.VerticalTextAlignment.Top, "ce": DB.VerticalTextAlignment.Middle,
                                "ab": DB.VerticalTextAlignment.Bottom}[cva]
        if rot:
            op.Rotation = rot
        return DB.TextNote.Create(self.doc, self.vista.Id, DB.XYZ(cx * FT, cy * FT, 0), texto, op)

    def alrededor(self, x, y, d=0.28):
        return [(x + d, y + d, "iz", "ab"), (x + d, y - d, "iz", "ar"), (x - d, y + d, "de", "ab"),
                (x - d, y - d, "de", "ar"), (x + 2 * d, y, "iz", "ce"), (x - 2 * d, y, "de", "ce"),
                (x, y + 2 * d, "ce", "ab"), (x, y - 2 * d, "ce", "ar")]

    def rotulo_tramo(self, a, b, texto, lado=1, minimo=0.6, flujo=None):
        """Rotulo paralelo al tramo (Ø, pendiente), a un lado de la linea. Con
        `flujo` (vector) lleva la flecha del sentido del agua a continuacion del
        texto, como «← Ø4" PVC S=2%» (R-008 Art. 12 a: sentido del flujo)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        if math.hypot(dx, dy) < minimo:
            return None
        ang = math.atan2(dy, dx)
        if ang > math.pi / 2 + 1e-6:
            ang -= math.pi
        if ang < -math.pi / 2 + 1e-6:
            ang += math.pi
        nx, ny = -math.sin(ang), math.cos(ang)
        d = self.alto * 0.75
        cands = []
        for f in (0.5, 0.35, 0.65, 0.22, 0.78):
            for s in (lado, -lado):
                cands.append((a[0] + dx * f + nx * d * s, a[1] + dy * f + ny * d * s, "ce", "ce"))
        n = self.texto(0, 0, texto, rot=ang, candidatos=cands)
        if flujo is not None and n is not None:
            ux, uy = math.cos(ang), math.sin(ang)
            sg = 1.0 if flujo[0] * ux + flujo[1] * uy >= 0 else -1.0
            w, _ = self._medida(texto, "IS Texto")
            c = n.Coord
            px, py = c.X * M, c.Y * M
            self.flecha((px + ux * sg * (w / 2 + 0.30), py + uy * sg * (w / 2 + 0.30)), (ux * sg, uy * sg))
        return n

    def guia(self, p, texto, tipo="IS Texto", d=0.45):
        """Rotulo con linea de referencia al simbolo («BD-Ø4"», «CV-Ø3"», «VP»)."""
        DB = self.DB
        x, y = p
        cands = []
        for k in (1.0, 1.8, 2.6):
            cands += [(x + d * k, y + d * k * 0.8, "iz", "ce"), (x + d * k, y - d * k * 0.8, "iz", "ce"),
                      (x - d * k, y + d * k * 0.8, "de", "ce"), (x - d * k, y - d * k * 0.8, "de", "ce")]
        n = self.texto(x, y, texto, tipo, candidatos=cands)
        try:
            izq = n.HorizontalAlignment == DB.HorizontalTextAlignment.Left
            ld = n.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_L if izq else DB.TextNoteLeaderTypes.TNLT_STRAIGHT_R)
            ld.End = DB.XYZ(x * FT, y * FT, 0)
        except Exception:
            pass
        return n

    def flecha(self, p, d, largo=0.40):
        """Sentido del flujo o de la pendiente (R-008 Anexo 1 h, «S»)."""
        ux, uy = d
        n = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n, uy / n
        a = (p[0] - ux * largo / 2, p[1] - uy * largo / 2)
        b = (p[0] + ux * largo / 2, p[1] + uy * largo / 2)
        self.tramo(a, b, "IS Guia")
        base = math.atan2(uy, ux) + math.pi
        for s in (0.4, -0.4):
            self.tramo(b, (b[0] + math.cos(base + s) * largo * 0.3, b[1] + math.sin(base + s) * largo * 0.3), "IS Guia")
        self.reservar(min(a[0], b[0]) - 0.05, min(a[1], b[1]) - 0.05, max(a[0], b[0]) + 0.05, max(a[1], b[1]) + 0.05)


def _arbol_con_raiz(puntos, raiz, pesos=None):
    """Arbol de expansion minima (distancia en L, como se tiende la tuberia) desde
    `raiz`, y el peso que cuelga de cada arista. Devuelve [(i, j, peso_debajo_de_j)]."""
    n = len(puntos)
    pesos = pesos or [1] * n
    dentro = set([raiz])
    padre = {}
    while len(dentro) < n:
        mejor = None
        for i in dentro:
            for j in range(n):
                if j in dentro:
                    continue
                d = abs(puntos[i][0] - puntos[j][0]) + abs(puntos[i][1] - puntos[j][1])
                if mejor is None or d < mejor[0]:
                    mejor = (d, i, j)
        padre[mejor[2]] = mejor[1]
        dentro.add(mejor[2])
    debajo = dict((i, pesos[i]) for i in range(n))
    debajo[raiz] = 0
    for j in sorted(padre, key=lambda j: -_profundidad(j, padre)):
        debajo[padre[j]] = debajo.get(padre[j], 0) + debajo[j]
    return [(padre[j], j, debajo[j]) for j in padre]


def _profundidad(j, padre):
    d = 0
    while j in padre:
        j = padre[j]
        d += 1
    return d


def _red(L, raiz, objetivos, estilo, diametro, lado=1):
    """Red en arbol desde la raiz a cada objetivo (punto, peso) con su Ø por tramo."""
    if not objetivos:
        return 0
    pts = [raiz] + [p for p, _ in objetivos]
    pesos = [0] + [w for _, w in objetivos]
    for i, j, n in _arbol_con_raiz(pts, 0, pesos):
        tramos = L.ortogonal(pts[i], pts[j], estilo)
        largo = max(tramos, key=lambda s: _dist(s[0], s[1]))
        L.rotulo_tramo(largo[0], largo[1], "\xd8" + diametro(n), lado=lado)
    return len(objetivos)


def _colector(L, anillo, nodos, lado_salida, estilo, rotulo, texto_salida):
    """Colector por fuera de la casa (sobre el rectangulo `anillo`) que recoge los
    nodos [(punto sobre el anillo, carga)] y sale por el lado de la calle.

    Se elige el punto de salida del lado de la calle que hace el colector mas corto;
    el agua corre por las dos ramas del anillo hacia el. C.I. en cada nodo (empalme,
    Art. 133 a), en cada esquina (cambio de direccion, 133 c), cada 15 m como maximo
    (133 b) y en la salida (133 e). `rotulo(carga)` da el texto de cada tramo."""
    if not nodos:
        return None
    X0, Y0, X1, Y1 = anillo
    W, H = X1 - X0, Y1 - Y0
    P = 2 * (W + H)

    def t_de(q):
        x, y = q
        if abs(y - Y0) < 1e-6:
            return x - X0
        if abs(x - X1) < 1e-6:
            return W + (y - Y0)
        if abs(y - Y1) < 1e-6:
            return W + H + (X1 - x)
        return 2 * W + H + (Y1 - y)

    def pt_de(t):
        t = t % P
        if t <= W:
            return (X0 + t, Y0)
        if t <= W + H:
            return (X1, Y0 + (t - W))
        if t <= 2 * W + H:
            return (X1 - (t - W - H), Y1)
        return (X0, Y1 - (t - 2 * W - H))

    esquinas = [0.0, W, W + H, 2 * W + H]
    rango = {"S": (0.0, W), "E": (W, W + H), "N": (W + H, 2 * W + H), "O": (2 * W + H, P)}[lado_salida]
    ts = [(t_de(q), carga) for q, carga in nodos]
    candidatos = set([rango[0], rango[1], (rango[0] + rango[1]) / 2.0] +
                     [t for t, _ in ts if rango[0] <= t <= rango[1]])
    mejor = None
    for tO in sorted(candidatos):
        us = sorted((t - tO) % P for t, _ in ts)
        pts = [0.0] + us + [P]
        g, gi = max((pts[i + 1] - pts[i], i) for i in range(len(pts) - 1))
        costo = P - g
        if mejor is None or costo < mejor[0] - 1e-6:
            mejor = (costo, tO, pts[gi], pts[gi + 1])
    costo, tO, ua, ub = mejor
    carga_u = [((t - tO) % P, c) for t, c in ts]
    total = sum(c for _, c in ts)
    cajas = set()

    def esquinas_en(u0, u1):
        return [(e - tO) % P for e in esquinas if u0 + 1e-6 < (e - tO) % P < u1 - 1e-6]

    def partir(cortes):
        fuera = [cortes[0]]
        for u in cortes[1:]:
            largo = u - fuera[-1]
            if largo > CADA_M:
                n = int(math.ceil(largo / CADA_M))
                base = fuera[-1]
                for k in range(1, n):
                    fuera.append(base + largo * k / float(n))
            fuera.append(u)
        return fuera

    ramas = []
    if ua > 1e-6:          # rama A: de ua hacia la salida (u = 0)
        cortes = sorted(set([0.0, ua] + [u for u, _ in carga_u if 0 < u < ua] + esquinas_en(0.0, ua)))
        ramas.append(("A", partir(cortes)))
    if ub < P - 1e-6:      # rama B: de ub hacia la salida (u = P)
        cortes = sorted(set([ub, P] + [u for u, _ in carga_u if ub < u < P] + esquinas_en(ub, P)))
        ramas.append(("B", partir(cortes)))
    for nombre, cortes in ramas:
        for i in range(len(cortes) - 1):
            u0, u1 = cortes[i], cortes[i + 1]
            a, b = pt_de(tO + u0), pt_de(tO + u1)
            if nombre == "A":
                carga = sum(c for u, c in carga_u if u1 - 1e-6 <= u <= ua + 1e-6)
                desde, hacia = b, a
            else:
                carga = sum(c for u, c in carga_u if ub - 1e-6 <= u <= u0 + 1e-6)
                desde, hacia = a, b
            L.tramo(a, b, estilo)
            L.rotulo_tramo(desde, hacia, rotulo(carga), lado=1,
                           flujo=(hacia[0] - desde[0], hacia[1] - desde[1]))
        for u in cortes:
            cajas.add((round(pt_de(tO + u)[0], 3), round(pt_de(tO + u)[1], 3)))
    for u, _ in carga_u:
        cajas.add((round(pt_de(tO + u)[0], 3), round(pt_de(tO + u)[1], 3)))
    O = pt_de(tO)
    cajas.add((round(O[0], 3), round(O[1], 3)))
    for x, y in sorted(cajas):
        L.simbolo("IS Registro", x, y)
        L.texto(x, y, "CI", ha="ce", va="ce", evitar=False)
    nx, ny = NORMAL[lado_salida]
    fin = (O[0] + nx * 1.8, O[1] + ny * 1.8)
    L.tramo(O, fin, estilo)
    L.rotulo_tramo(O, fin, rotulo(total), lado=1, minimo=0.5, flujo=(nx, ny))
    L.flecha((fin[0] - nx * 0.20, fin[1] - ny * 0.20), (nx, ny), largo=0.30)
    if lado_salida in ("S", "N"):
        L.texto(fin[0], fin[1] + ny * 0.15, texto_salida, ha="ce", va="ar" if ny < 0 else "ab", evitar=False)
    else:
        L.texto(fin[0] + nx * 0.15, fin[1], texto_salida, ha="iz" if nx > 0 else "de", va="ce", evitar=False)
    return {"cajas_de_inspeccion": len(cajas), "colector_m": round(costo, 2), "salida": [round(O[0], 2), round(O[1], 2)]}


def _separar(nodos, minimo=0.9):
    """Dos C.I. no pueden pisarse: si caen a menos de `minimo` en el mismo lado se corre la segunda."""
    por_lado = {}
    for n in nodos:
        por_lado.setdefault(n["lado"], []).append(n)
    for lado, lista in por_lado.items():
        eje = 0 if lado in ("S", "N") else 1
        lista.sort(key=lambda n: n["Q"][eje])
        for a, b in zip(lista, lista[1:]):
            if b["Q"][eje] - a["Q"][eje] < minimo:
                q = list(b["Q"])
                q[eje] = a["Q"][eje] + minimo
                b["Q"] = tuple(q)


# --------------------------------------------------------------------------- plantas

def _preparar(doc, DB, app, nivel, nombre, titulo, mod, caja=None, techo=False):
    """Vista, estilos, textos, simbolos y nombres de espacios. Dentro de transaccion."""
    _motor()
    import is_familias
    estilos = dict((n, _estilo(doc, DB, n)) for n in ESTILOS)
    textos = dict((n, _tipo_texto(doc, DB, n)) for n in TEXTOS)
    if caja is None:
        caja = _recorte(mod, mod["anillo"])
    vista, nueva = _vista(doc, DB, nivel, nombre, titulo, caja, techo)
    _limpiar(doc, DB, vista, estilos, textos)
    simbolos = is_familias.cargar(doc, DB, is_familias.crear(app, DB, is_familias.carpeta(app)))
    L = _Lienzo(doc, DB, vista, simbolos, textos, estilos)
    if not techo:
        _espacios(doc, DB, vista, nivel, L)
    return vista, L


def _recorte(mod, anillo):
    """Recorte de la planta: el colector y medio metro para sus rotulos; del lado de
    la calle, la salida con su rotulo. Igual en todos los niveles del mismo sistema
    para que las plantas de una lamina tengan el mismo tamano."""
    X0, Y0, X1, Y1 = anillo
    extra = dict((k, 0.4) for k in "SNOE")
    extra[mod["salida"]] = 2.6
    return (X0 - extra["O"], Y0 - extra["S"], X1 + extra["E"], Y1 + extra["N"])


def _con_area(doc, DB):
    return sorted(r.Id.ToString() for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms)
                  .WhereElementIsNotElementType() if r.Area > 0)


def _en_transaccion(doc, DB, app, nivel, nombre, titulo, mod, dibujar, techo=False, caja=None):
    res = {"vista": nombre}
    antes = _con_area(doc, DB)
    t = DB.Transaction(doc, "Pascore: " + nombre)
    t.Start()
    try:
        vista, L = _preparar(doc, DB, app, nivel, nombre, titulo, mod, caja, techo)
        res.update(dibujar(L) or {})
        res["tramos"] = L.n_tramos
        doc.Regenerate()
        if _con_area(doc, DB) != antes:
            raise Exception("la planta sanitaria altero habitaciones del modelo; se deshace todo")
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    return res


def _sigla(L, a, texto=None):
    import is_reglas
    L.texto(a["x"], a["y"], texto or is_reglas.SIGLA.get(a["clase"], "?"), "IS Sigla",
            candidatos=L.alrededor(a["x"], a["y"]))


def _dibujar_ap(L, mod, piso):
    import is_reglas
    AF, AC = "IS Agua fria", "IS Agua caliente"
    k = piso["indice"]
    arriba = [c for p in mod["pisos"][k + 1:] for c in p["nucleos"]]
    res = {"aparatos": len(piso["aparatos"])}
    for a in piso["aparatos"]:
        pt, along = _pared(a)
        a["_af"] = pt
        a["_ac"] = (pt[0] + along[0] * 0.15, pt[1] + along[1] * 0.15)
        _sigla(L, a)
    frios = [(a["_af"], 1) for a in piso["aparatos"] if a.get("af")]
    calientes = [(a["_ac"], 1) for a in piso["aparatos"] if a.get("ac")]

    def d_col(n):
        return is_reglas.diametro_af(max(n, 3))          # CRITERIO DEL ESTUDIO: columna minimo 3/4"
    if piso["planta_baja"]:
        objetivos = list(frios) + [(c["caf"], c["n_af"]) for c in arriba if c["n_af"]]
        suben_c = [c for c in arriba if c["n_ac"]]
        ce = None
        if calientes or suben_c:
            ce, donde = _lugar_calentador(piso)
            objetivos.append((ce, 1))
            res["calentador_en"] = donde
        if objetivos:
            W, vp, E = _acometida(mod, objetivos)
            total = sum(w for _, w in objetivos)
            nx, ny = NORMAL[mod["salida"]]
            L.tramo((E[0] + nx * 0.6, E[1] + ny * 0.6), W, AF)
            L.rotulo_tramo(E, W, "\xd8%s PVC" % is_reglas.diametro_af(total), minimo=0.3)
            L.simbolo("IS Valvula", vp[0], vp[1])
            L.guia(vp, "VP")
            L.flecha((E[0] + nx * 0.35, E[1] + ny * 0.35), (-nx, -ny))
            L.texto(E[0] + nx * 0.9, E[1] + ny * 0.9, "DE LA CISTERNA", ha="ce",
                    va="ar" if ny < 0 else ("ab" if ny > 0 else "ce"), evitar=False)
            _red(L, W, objetivos, AF, is_reglas.diametro_af, lado=1)
            res["acometida"] = [round(W[0], 2), round(W[1], 2)]
        if ce:
            L.simbolo("IS Calentador", ce[0], ce[1])
            L.guia(ce, "C.E.")
            _red(L, ce, calientes + [(c["cac"], c["n_ac"]) for c in suben_c], AC, is_reglas.diametro_af, lado=-1)
        for c in arriba:
            L.simbolo("IS Columna AF", c["caf"][0], c["caf"][1])
            texto = "CAF \xd8%s" % d_col(c["n_af"])
            if c["n_ac"]:
                L.simbolo("IS Columna AF", c["cac"][0], c["cac"][1])
                texto += " + CAC \xd8%s" % d_col(c["n_ac"])
            L.guia(c["caf"], texto + "\rSUBEN AL " + _ordinal(c["nivel"]))
    else:
        for c in piso["nucleos"]:
            if c["n_af"]:
                L.simbolo("IS Columna AF", c["caf"][0], c["caf"][1])
                if not getattr(L, "iso", False):
                    L.guia(c["caf"], "CAF \xd8%s\rVIENE DEL %s" % (d_col(c["n_af"]), _ordinal(mod["pisos"][0]["nivel"].Name)))
                _red(L, c["caf"], [(a["_af"], 1) for a in c["aparatos"] if a.get("af")], AF, is_reglas.diametro_af)
            if c["n_ac"]:
                L.simbolo("IS Columna AF", c["cac"][0], c["cac"][1])
                if not getattr(L, "iso", False):
                    L.guia(c["cac"], "CAC \xd8%s" % d_col(c["n_ac"]))
                _red(L, c["cac"], [(a["_ac"], 1) for a in c["aparatos"] if a.get("ac")], AC, is_reglas.diametro_af,
                     lado=-1)
        for c in arriba:                    # columnas que pasan hacia plantas mas altas
            if getattr(L, "iso", False):
                continue
            L.simbolo("IS Columna AF", c["caf"][0], c["caf"][1])
            L.guia(c["caf"], "CAF + CAC\rSUBEN AL " + _ordinal(c["nivel"]))
    for a in piso["aparatos"]:
        if a.get("af"):
            L.simbolo("IS Salida", a["_af"][0], a["_af"][1])
        if a.get("ac"):
            L.simbolo("IS Salida", a["_ac"][0], a["_ac"][1])
    res["agua_fria"] = len(frios)
    res["agua_caliente"] = len(calientes)
    return res


def _lugar_calentador(piso):
    """C.E. en el lavado; si no hay, en la cocina; si no, en el bano mas grande. En la
    esquina del espacio mas lejos de sus aparatos (CRITERIO DEL ESTUDIO)."""
    import ie_reglas
    h = None
    for tipo in ("lavado", "cocina"):
        cand = [x for x in piso["habs"] if ie_reglas.tipo_de(x["nombre"]) == tipo]
        if cand:
            h = max(cand, key=lambda x: x["area_m2"])
            break
    if h is None:
        cand = [c["hab"] for c in piso["nucleos"] if c["hab"]]
        h = max(cand, key=lambda x: x["area_m2"]) if cand else piso["habs"][0]
    x0, y0, x1, y1 = h["caja"]
    r = 0.35
    esquinas = [(x0 + r, y0 + r), (x1 - r, y0 + r), (x1 - r, y1 - r), (x0 + r, y1 - r)]
    aps = [a for a in piso["aparatos"] if a.get("hab") is h] or piso["aparatos"]
    mejor = max(esquinas, key=lambda e: min([_dist(e, (a["x"], a["y"])) for a in aps] or [9.0]))
    return mejor, h["nombre"]


def _acometida(mod, objetivos):
    """Entrada del agua desde la cisterna por el lado de la calle, frente al punto
    de consumo mas cercano a ese lado. Devuelve (muro, valvula, fuera)."""
    X0, Y0, X1, Y1 = mod["huella"]
    lado = mod["salida"]
    nx, ny = NORMAL[lado]

    def al_lado(p):
        return {"S": p[1] - Y0, "N": Y1 - p[1], "O": p[0] - X0, "E": X1 - p[0]}[lado]
    p = min((o[0] for o in objetivos), key=al_lado)
    if lado in ("S", "N"):
        W = (min(max(p[0], X0 + 0.3), X1 - 0.3), Y0 if lado == "S" else Y1)
    else:
        W = (X0 if lado == "O" else X1, min(max(p[1], Y0 + 0.3), Y1 - 0.3))
    return W, (W[0] + nx * 0.45, W[1] + ny * 0.45), (W[0] + nx * ANILLO_M, W[1] + ny * ANILLO_M)


def _dibujar_ar(L, mod, piso):
    import is_reglas
    AR = "IS Agua residual"
    k = piso["indice"]
    arriba = [c for p in mod["pisos"][k + 1:] for c in p["nucleos"]]
    abajo = [c for p in mod["pisos"][:k] for c in p["nucleos"]]
    cv = is_reglas.RED["v"]["columna"]
    res = {"aparatos": len(piso["aparatos"]), "avisos": []}
    dps = is_reglas.desagues_de_piso(piso["habs"])
    for c in piso["nucleos"]:
        px = c["lado"] in ("O", "E")
        for a in c["aparatos"]:
            L.ortogonal((a["x"], a["y"]), c["P"], AR, primero_x=px)
            _sigla(L, a, "%s\r\xd8%s" % (is_reglas.SIGLA.get(a["clase"], "?"), a["ar"]))
        for d in dps:
            if c["hab"] and d["habitacion"] == c["nombre"] and \
                    c["caja"][0] <= d["x"] <= c["caja"][2] and c["caja"][1] <= d["y"] <= c["caja"][3]:
                d["_hecho"] = True
                L.simbolo("IS Desague de piso", d["x"], d["y"])
                L.ortogonal((d["x"], d["y"]), c["P"], AR, primero_x=px)
                L.guia((d["x"], d["y"]), "DP")
        iso = getattr(L, "iso", False)
        if not piso["planta_baja"]:
            L.simbolo("IS Bajante AR", c["P"][0], c["P"][1])
            if not iso:
                L.guia(c["P"], "BD-\xd8%s" % c["bd"])
        if c["inodoro"]:
            L.simbolo("IS Ventilacion", c["cv"][0], c["cv"][1])
            if not iso:
                L.guia(c["cv"], "CV-\xd8%s" % cv)
    if not piso["planta_baja"] and not getattr(L, "iso", False):
        for c in arriba:
            L.simbolo("IS Bajante AR", c["P"][0], c["P"][1])
            L.guia(c["P"], "BD-\xd8%s\rBAJA DEL %s" % (c["bd"], _ordinal(c["nivel"])))
    for c in ([] if getattr(L, "iso", False) else abajo):
        if c["inodoro"]:
            L.simbolo("IS Ventilacion", c["cv"][0], c["cv"][1])
            L.guia(c["cv"], "CV-\xd8%s\rSUBE DEL %s" % (cv, _ordinal(c["nivel"])))
    if piso["planta_baja"]:
        nodos = []
        propios = [dict(c, bajante=False) for c in piso["nucleos"]]
        for c in propios:
            # si la salida recta al colector atraviesa otro nucleo del mismo lado, empalma
            # en la salida de ese (sin cruzar el bano); la grasa va siempre a su T.G.
            otros = [o for o in propios if o is not c and not o.get("_hacia") and o["lado"] == c["lado"]
                     and _cruza(c["P"], c["Q"], o["caja"])]
            if otros and not c["grasa"]:
                o = min(otros, key=lambda o: _dist(c["P"], o["P"]))
                c["_hacia"] = o
                o["inodoro"] = o["inodoro"] or c["inodoro"]
        for c in propios:
            if c.get("_hacia"):
                o = c["_hacia"]
                tramos = L.ortogonal(c["P"], o["P"], AR, primero_x=c["lado"] in ("S", "N"))
                largo = max(tramos, key=lambda s: _dist(s[0], s[1]))
                L.rotulo_tramo(largo[0], largo[1], "\xd8%s PVC S=2%%" % ('4"' if c["inodoro"] else '3"'),
                               flujo=(largo[1][0] - largo[0][0], largo[1][1] - largo[0][1]))
            else:
                nodos.append(c)
        for c in arriba:
            L.simbolo("IS Bajante AR", c["P"][0], c["P"][1])
            L.guia(c["P"], "BD-\xd8%s\rBAJA DEL %s" % (c["bd"], _ordinal(c["nivel"])))
            nodos.append(dict(c, bajante=True))
        _separar(nodos)
        for n in nodos:
            nx, ny = NORMAL[n["lado"]]
            Q = n["Q"]
            d = '4"' if n["inodoro"] else '3"'
            px = n["lado"] in ("S", "N")
            if n["grasa"]:
                T = (Q[0] - nx * 0.85, Q[1] - ny * 0.85)       # T.G. entre la casa y el colector
                tramos = L.ortogonal(n["P"], T, AR, primero_x=px)
                L.tramo(T, Q, AR)
                L.simbolo("IS Trampa de grasa", T[0], T[1])
                L.guia(T, "TG", d=0.75)
                for a in n["aparatos"]:
                    if a["clase"] == "fregadero" and _dist((a["x"], a["y"]), T) > is_reglas.TRAMPA["max_del_fregadero_m"]:
                        res["avisos"].append("fregadero de %s a %.1f m de la TG (Art. 135 b: max. 5 m)"
                                             % (n["nombre"], _dist((a["x"], a["y"]), T)))
                res["trampas_de_grasa"] = res.get("trampas_de_grasa", 0) + 1
            else:
                tramos = L.ortogonal(n["P"], Q, AR, primero_x=px)
            largo = max(tramos, key=lambda s: _dist(s[0], s[1]))
            L.rotulo_tramo(largo[0], largo[1], "\xd8%s PVC S=2%%" % d,
                           flujo=(largo[1][0] - largo[0][0], largo[1][1] - largo[0][1]))
        r = _colector(L, mod["anillo"], [(n["Q"], 1) for n in nodos], mod["salida"], AR,
                      lambda carga: "\xd8%s PVC S=2%%" % is_reglas.RED["ar"]["colector"],
                      "HACIA COLECTOR\rMUNICIPAL")
        if r:
            res.update(r)
    if not res["avisos"]:
        del res["avisos"]
    return res


def _cruza(a, b, caja, holgura=0.05):
    """True si el tramo a-b (recto) pasa por dentro de la caja."""
    x0, y0, x1, y1 = caja[0] + holgura, caja[1] + holgura, caja[2] - holgura, caja[3] - holgura
    sx0, sx1 = min(a[0], b[0]), max(a[0], b[0])
    sy0, sy1 = min(a[1], b[1]), max(a[1], b[1])
    return sx0 < x1 and sx1 > x0 and sy0 < y1 and sy1 > y0


def _proyectar(p, anillo):
    X0, Y0, X1, Y1 = anillo
    ops = [(p[0] - X0, (X0, p[1])), (X1 - p[0], (X1, p[1])), (p[1] - Y0, (p[0], Y0)), (Y1 - p[1], (p[0], Y1))]
    return min(ops, key=lambda o: o[0])[1]


def _dibujar_pl(L, mod, piso):
    import is_reglas
    PL = "IS Pluvial"
    techo = mod["techo"]
    if techo is None:
        return {"aviso": "no se encontro la losa o cubierta del techo: sin bajantes pluviales"}
    res = {"bajantes": len(techo["bajantes"]), "area_techo_m2": round(techo["area_m2"], 1)}
    nodos = []
    for b in techo["bajantes"]:
        p = (b["x"], b["y"])
        L.simbolo("IS Bajante pluvial", p[0], p[1])
        L.guia(p, "BP \xd8%s\rBAJA DEL TECHO" % b["diametro"])
        if piso["planta_baja"]:
            q = _proyectar(p, mod["anillo_pl"])
            L.tramo(p, q, PL)
            L.rotulo_tramo(p, q, "\xd8%s PVC" % b["diametro"], minimo=0.4)
            nodos.append((q, b["area_m2"]))
    if piso["planta_baja"]:
        r = _colector(L, mod["anillo_pl"], nodos, mod["salida"], PL,
                      lambda area: "\xd8%s PVC S=2%%" % is_reglas.colector_pluvial(area, 2.0),
                      "HACIA ALCANTARILLADO\rPLUVIAL")
        if r:
            res.update(r)
    return res


def _dibujar_techo(L, mod):
    techo = mod["techo"]
    T = "IS Techo"
    if not techo.get("plano"):
        for b in techo["bajantes"]:
            L.simbolo("IS Bajante pluvial", b["x"], b["y"])
            L.guia((b["x"], b["y"]), "BP \xd8%s" % b["diametro"])
        return {"aviso": "el techo (%s) no es plano: el patron de limahoyas del R-008 Anexo 1 g es de techos planos; "
                         "dibujar las pendientes reales de la cubierta y sus canaletas" % techo["tipo"],
                "bajantes": len(techo["bajantes"])}
    DB, doc = L.DB, L.doc
    from System.Collections.Generic import List
    ocultos = List[DB.ElementId]()
    for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall):
        bb = w.get_BoundingBox(None)
        if bb is not None and bb.Max.Z * M <= techo["z"] + 0.05 and w.CanBeHidden(L.vista):
            ocultos.Add(w.Id)
    if ocultos.Count:
        L.vista.HideElements(ocultos)
    x0, y0, x1, y1 = techo["caja"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    # R-008 Anexo 1 g: limatesas por el centro y limahoyas del centro a cada bajante
    for a, b in (((cx, cy), (cx, y1 - 0.15)), ((cx, cy), (cx, y0 + 0.15)),
                 ((cx, cy), (x0 + 0.15, cy)), ((cx, cy), (x1 - 0.15, cy))):
        L.tramo(a, b, T)
        L.rotulo_tramo(a, b, "LT", minimo=0.3)
    for b in techo["bajantes"]:
        p = (b["x"], b["y"])
        L.tramo((cx, cy), p, T)
        L.rotulo_tramo((cx, cy), p, "LH  S=1%", minimo=0.3)
        f = 0.72
        L.flecha((cx + (p[0] - cx) * f, cy + (p[1] - cy) * f), (p[0] - cx, p[1] - cy), largo=0.7)
        L.simbolo("IS Bajante pluvial", p[0], p[1])
        L.guia(p, "BP \xd8%s" % b["diametro"])
    for zn in techo["zonas_sin_desague"]:
        L.texto(zn["centro"][0], zn["centro"][1], "ZONA SIN DESAG\xdcE (%.1f m2):\rPREVER G\xc1RGOLA O BAJANTE" % zn["area_m2"],
                ha="ce", va="ce", evitar=False)
    return {"area_techo_m2": round(techo["area_m2"], 1), "bajantes": len(techo["bajantes"]),
            "zonas_sin_desague": len(techo["zonas_sin_desague"]),
            "diametro": techo["bajantes"][0]["diametro"], "techo": techo["tipo"], "plano": techo["plano"],
            "huecos_en_losa": len(techo["huecos"])}


def agua_potable(doc, DB, app, nivel_nombre="Nivel 1", modelo=None):
    mod = modelo or _modelo(doc, DB)
    piso = _piso(mod, nivel_nombre)
    if piso is None:
        return {"nivel": nivel_nombre, "aviso": "el nivel no tiene espacios con area"}
    r = _en_transaccion(doc, DB, app, piso["nivel"], PREFIJO_AP + nivel_nombre, TITULO["ap"] % _ordinal(nivel_nombre),
                        mod, lambda L: _dibujar_ap(L, mod, piso))
    r["nivel"] = nivel_nombre
    return r


def agua_residual(doc, DB, app, nivel_nombre="Nivel 1", modelo=None):
    mod = modelo or _modelo(doc, DB)
    piso = _piso(mod, nivel_nombre)
    if piso is None:
        return {"nivel": nivel_nombre, "aviso": "el nivel no tiene espacios con area"}
    r = _en_transaccion(doc, DB, app, piso["nivel"], PREFIJO_AR + nivel_nombre, TITULO["ar"] % _ordinal(nivel_nombre),
                        mod, lambda L: _dibujar_ar(L, mod, piso))
    r["nivel"] = nivel_nombre
    return r


def pluvial(doc, DB, app, nivel_nombre="Nivel 1", modelo=None):
    mod = modelo or _modelo(doc, DB)
    piso = _piso(mod, nivel_nombre)
    if piso is None:
        return {"nivel": nivel_nombre, "aviso": "el nivel no tiene espacios con area"}
    r = _en_transaccion(doc, DB, app, piso["nivel"], PREFIJO_PL + nivel_nombre, TITULO["pl"] % _ordinal(nivel_nombre),
                        mod, lambda L: _dibujar_pl(L, mod, piso), caja=_recorte(mod, mod["anillo_pl"]))
    r["nivel"] = nivel_nombre
    return r


def desague_techo(doc, DB, app, modelo=None):
    mod = modelo or _modelo(doc, DB)
    techo = mod["techo"]
    if techo is None or techo["nivel"] is None:
        return {"aviso": "no se encontro la losa o cubierta del techo sobre el ultimo nivel"}
    x0, y0, x1, y1 = techo["caja"]
    caja = (x0 - 2.0, y0 - 2.0, x1 + 2.0, y1 + 2.0)
    r = _en_transaccion(doc, DB, app, techo["nivel"], VISTA_TECHO, TITULO["techo"], mod,
                        lambda L: _dibujar_techo(L, mod), techo=True, caja=caja)
    r["nivel"] = techo["nivel"].Name
    return r


def proyecto(doc, DB, app, salida=SALIDA):
    """Las plantas sanitarias de TODOS los niveles con espacios (agua potable, agua
    residual y pluvial) y la planta de desague de techo. Devuelve lo hecho por planta."""
    mod = _modelo(doc, DB, salida)
    res = {"revision": mod["ajustes"] or ["sin choques con ventanas, puertas ni columnas"]}
    if mod["techo"]:
        t = mod["techo"]
        res["techo"] = "%s, %s (cara superior horizontal), %.1f m2 proyectados, %d huecos, %s" % (
            t["tipo"], "plano" if t["plano"] else "NO plano", t["area_m2"], len(t["huecos"]),
            ("pretil de %.2f m (%d muros)" % (t["pretiles"]["altura_m"], t["pretiles"]["muros"]))
            if t["pretiles"]["muros"] else "sin pretil")
    for p in mod["pisos"]:
        n = p["nivel"].Name
        res["AP " + n] = agua_potable(doc, DB, app, n, mod)
        res["AR " + n] = agua_residual(doc, DB, app, n, mod)
        res["PL " + n] = pluvial(doc, DB, app, n, mod)
    res["Techo"] = desague_techo(doc, DB, app, mod)
    res.update(isometricas(doc, DB, app, mod))
    return res


# --------------------------------------------------------------------------- isometricas

class _Iso(object):
    """Proyecta el dibujo de planta en isometrica a 30 grados: el mismo trazado de
    las plantas (_dibujar_ap / _ar / _pl) a la altura de cada nivel, mas los tramos
    verticales. Asi la isometrica cuadra con las plantas tubo a tubo."""
    C = math.cos(math.radians(30))
    S = math.sin(math.radians(30))

    ALTO = {"IS Agua caliente": 0.35 * ZF}      # la caliente paralela y por encima de la fria

    def __init__(self, L, origen):
        self.L = L
        self.ox, self.oy = origen
        self.z = 0.0
        self.iso = True

    def __getattr__(self, k):
        return getattr(self.L, k)

    def pr(self, p, z=None):
        z = self.z if z is None else z
        x, y = p[0] - self.ox, p[1] - self.oy
        return ((x - y) * self.C, (x + y) * self.S + z)

    def reservar(self, *a):
        pass

    def tramo(self, a, b, estilo, za=None, zb=None):
        d = self.ALTO.get(estilo, 0.0)
        za = (self.z if za is None else za) + d
        zb = (self.z if zb is None else zb) + d
        return self.L.tramo(self.pr(a, za), self.pr(b, zb), estilo)

    def ortogonal(self, a, b, estilo, primero_x=True):
        codo = (b[0], a[1]) if primero_x else (a[0], b[1])
        self.tramo(a, codo, estilo)
        self.tramo(codo, b, estilo)
        return [(a, codo), (codo, b)]

    def simbolo(self, nombre, x, y, z=None):
        q = self.pr((x, y), z)
        return self.L.simbolo(nombre, q[0], q[1])

    def texto(self, x, y, texto, tipo="IS Texto", ha="iz", va="ce", rot=0.0, candidatos=None, evitar=True, z=None):
        if candidatos:
            candidatos = [self.pr((cx, cy), z) + (cha, cva) for cx, cy, cha, cva in candidatos]
        q = self.pr((x, y), z)
        return self.L.texto(q[0], q[1], texto, tipo, ha, va, rot, candidatos, evitar)

    def guia(self, p, texto, tipo="IS Texto", d=0.45, z=None):
        return self.L.guia(self.pr(p, z), texto, tipo, d)

    def rotulo_tramo(self, a, b, texto, lado=1, minimo=0.6, flujo=None):
        minimo = max(minimo, 1.0)
        z = self.z + (self.ALTO["IS Agua caliente"] if lado == -1 else 0.0)
        pa, pb = self.pr(a, z), self.pr(b, z)
        fl = None
        if flujo is not None:
            f = self.pr((a[0] + flujo[0], a[1] + flujo[1]), z)
            fl = (f[0] - pa[0], f[1] - pa[1])
        return self.L.rotulo_tramo(pa, pb, texto, lado, minimo, fl)

    def flecha(self, p, d, largo=0.40):
        q = self.pr(p)
        f = self.pr((p[0] + d[0], p[1] + d[1]))
        return self.L.flecha(q, (f[0] - q[0], f[1] - q[1]), largo)


def _zi(mod, piso_o_z):
    """Altura de dibujo (m) de un nivel o de una cota real, desde el 1er nivel."""
    base = mod["pisos"][0]["nivel"].Elevation * M
    z = piso_o_z["nivel"].Elevation * M if isinstance(piso_o_z, dict) else piso_o_z
    return (z - base) * ZF


def _vista_dibujo(doc, DB, nombre, titulo):
    v = None
    for x in DB.FilteredElementCollector(doc).OfClass(DB.ViewDrafting):
        if x.Name == nombre:
            v = x
            break
    if v is None:
        vft = [t for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType)
               if t.ViewFamily == DB.ViewFamily.Drafting][0]
        v = DB.ViewDrafting.Create(doc, vft.Id)
        v.Name = nombre
    v.Scale = ESCALA_ISO
    p = v.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION)
    if p and not p.IsReadOnly:
        p.Set(titulo)
    return v


def _en_isometrica(doc, DB, app, clave, mod, dibujar):
    _motor()
    import is_familias
    nombre, titulo = ISO[clave], TITULO[clave]
    res = {"vista": nombre}
    antes = _con_area(doc, DB)
    t = DB.Transaction(doc, "Pascore: " + nombre)
    t.Start()
    try:
        estilos = dict((n, _estilo(doc, DB, n)) for n in ESTILOS)
        textos = dict((n, _tipo_texto(doc, DB, n)) for n in TEXTOS)
        v = _vista_dibujo(doc, DB, nombre, titulo)
        _limpiar(doc, DB, v, estilos, textos)
        simbolos = is_familias.cargar(doc, DB, is_familias.crear(app, DB, is_familias.carpeta(app)))
        L = _Lienzo(doc, DB, v, simbolos, textos, estilos)
        I = _Iso(L, (mod["huella"][0], mod["huella"][1]))
        res.update(dibujar(I) or {})
        res["tramos"] = L.n_tramos
        doc.Regenerate()
        if _con_area(doc, DB) != antes:
            raise Exception("la isometrica altero habitaciones del modelo; se deshace todo")
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    return res


def _dibujar_iso_ap(I, mod):
    AF, AC = "IS Agua fria", "IS Agua caliente"
    for p in mod["pisos"]:
        I.z = _zi(mod, p)
        _dibujar_ap(I, mod, p)
    z0 = _zi(mod, mod["pisos"][0])
    for p in mod["pisos"][1:]:                      # columnas que suben a cada nucleo
        zc = _zi(mod, p)
        for c in p["nucleos"]:
            if c["n_af"]:
                I.tramo(c["caf"], c["caf"], AF, za=z0, zb=zc)
            if c["n_ac"]:
                I.tramo(c["cac"], c["cac"], AC, za=z0, zb=zc)
    sube = 0.6 * ZF                                  # salida de cada aparato
    for p in mod["pisos"]:
        z = _zi(mod, p)
        for a in p["aparatos"]:
            if a.get("af"):
                I.tramo(a["_af"], a["_af"], AF, za=z, zb=z + sube)
            if a.get("ac"):
                I.tramo(a["_ac"], a["_ac"], AC, za=z, zb=z + sube)
    return {"niveles": len(mod["pisos"])}


def _dibujar_iso_ar(I, mod):
    import is_reglas
    AR, V = "IS Agua residual", "IS Ventilacion"
    bajo = 0.4 * ZF                                   # la red va bajo la losa de cada nivel
    for p in mod["pisos"]:
        zp = _zi(mod, p)
        I.z = zp - bajo
        _dibujar_ar(I, mod, p)
        for a in p["aparatos"]:                       # descarga de cada aparato
            I.tramo((a["x"], a["y"]), (a["x"], a["y"]), AR, za=zp + 0.15 * ZF, zb=zp - bajo)
    z0 = _zi(mod, mod["pisos"][0]) - bajo
    for p in mod["pisos"][1:]:                        # bajantes hasta el 1er nivel
        for c in p["nucleos"]:
            I.tramo(c["P"], c["P"], AR, za=_zi(mod, p) - bajo, zb=z0)
    techo = mod["techo"]
    z_techo = _zi(mod, techo["z"]) if techo else _zi(mod, mod["pisos"][-1]) + 3.0 * ZF
    arriba = z_techo + 0.35 * ZF                      # Art. 130 e: 35 cm sobre el techo
    n = 0
    for p in mod["pisos"]:
        for c in p["nucleos"]:
            if c["inodoro"]:
                I.tramo(c["cv"], c["cv"], V, za=_zi(mod, p) - bajo, zb=arriba)
                I.guia(c["cv"], "CV-\xd8%s\r0.35 m S/TECHO" % is_reglas.RED["v"]["columna"], z=arriba)
                n += 1
    return {"ventilaciones": n}


def _dibujar_iso_pl(I, mod):
    techo = mod["techo"]
    if techo is None:
        return {"aviso": "sin losa de techo"}
    PL, T = "IS Pluvial", "IS Techo"
    z0 = _zi(mod, mod["pisos"][0]) - 0.4 * ZF
    zt = _zi(mod, techo["z"])
    I.z = z0
    r = _dibujar_pl(I, mod, mod["pisos"][0])
    c = techo["contorno"] or [(techo["caja"][0], techo["caja"][1]), (techo["caja"][2], techo["caja"][1]),
                              (techo["caja"][2], techo["caja"][3]), (techo["caja"][0], techo["caja"][3])]
    for i in range(len(c)):
        I.tramo(c[i - 1], c[i], T, za=zt, zb=zt)
    for b in techo["bajantes"]:
        I.tramo((b["x"], b["y"]), (b["x"], b["y"]), PL, za=zt, zb=z0)
        I.guia((b["x"], b["y"]), "BP \xd8%s" % b["diametro"], z=zt)
    return r


def isometricas(doc, DB, app, modelo=None):
    """Isometricas de agua potable, aguas residuales y desague pluvial (R-008 Art. 6)."""
    mod = modelo or _modelo(doc, DB)
    return {"iso_ap": _en_isometrica(doc, DB, app, "iso_ap", mod, lambda I: _dibujar_iso_ap(I, mod)),
            "iso_ar": _en_isometrica(doc, DB, app, "iso_ar", mod, lambda I: _dibujar_iso_ar(I, mod)),
            "iso_pl": _en_isometrica(doc, DB, app, "iso_pl", mod, lambda I: _dibujar_iso_pl(I, mod))}
