# -*- coding: utf-8 -*-
"""Convierte un juego de AutoCAD enlazado en Revit en modelo nativo.

Pensado para juegos bien organizados por capas, como los del estudio de Miami
(3770 SW 28th St): cada material de muro va en su propia capa (A-CMU, A-STUCCO,
A-DRYWALL, A-FRAMING), los ejes en X-CENTER LINES y los niveles quedan dibujados
como lineas horizontales de referencia en las elevaciones y secciones.

Se ejecuta dentro de Revit. El CAD se lee por la geometria del ImportInstance:
Revit expone curvas y polilineas con su capa, pero NO los textos, asi que de aqui
salen muros, niveles y aperturas, no nombres de espacio ni cuadros de carpinteria.

Unidades: el DWG viene en pies y Revit trabaja en pies internamente, asi que las
coordenadas se usan tal cual y solo se convierten para informar.
"""
M = 0.3048
FT = 1.0 / M


def capa_de(d, DB, g):
    """Nombre de la capa CAD de un objeto de geometria."""
    gid = g.GraphicsStyleId
    if gid and gid.Value > 0:
        gs = d.GetElement(gid)
        if gs is not None and gs.GraphicsStyleCategory is not None:
            return gs.GraphicsStyleCategory.Name
    return "(sin capa)"


def enlace(d, DB, nombre):
    for e in DB.FilteredElementCollector(d).OfClass(DB.ImportInstance):
        if e.Category.Name == nombre:
            return e
    return None


def segmentos(d, DB, inst, capas):
    """Todos los segmentos rectos de las capas pedidas: [(capa, x0,y0, x1,y1)] en pies."""
    out = []

    def recorrer(ge):
        for g in ge:
            if isinstance(g, DB.GeometryInstance):
                recorrer(g.GetInstanceGeometry())
                continue
            n = capa_de(d, DB, g)
            if n not in capas:
                continue
            pts = []
            if isinstance(g, DB.PolyLine):
                pts = list(g.GetCoordinates())
            elif isinstance(g, DB.Curve):
                try:
                    pts = [g.GetEndPoint(0), g.GetEndPoint(1)]
                except Exception:
                    pts = []
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                if a.DistanceTo(b) < 0.02:
                    continue
                out.append((n, a.X, a.Y, b.X, b.Y))
    recorrer(inst.get_Geometry(_opciones(DB)))
    return out


def _opciones(DB):
    op = DB.Options()
    op.IncludeNonVisibleObjects = False
    op.DetailLevel = DB.ViewDetailLevel.Fine
    op.ComputeReferences = False
    return op


def ejes_de_muro(segs, espesores=(0.667, 0.5), tol=0.03, solape_min=0.6):
    """Deduce ejes de muro a partir de las DOS CARAS dibujadas.

    En un plano de CAD el muro no es una linea: son dos lineas paralelas separadas
    por su espesor. Se buscan pares de segmentos paralelos a la distancia de un
    espesor conocido y con solape suficiente; el eje es la paralela media y el
    largo, el solape. Asi se reconstruye tambien el perimetro, que viene dibujado
    como una sola polilinea que va y vuelve por cada cara.

    Devuelve [(orientacion, coordenada_del_eje, desde, hasta, espesor)].
    """
    hor, ver = [], []
    for _, x0, y0, x1, y1 in segs:
        if abs(y1 - y0) < 0.01 and abs(x1 - x0) > 0.05:
            hor.append((round((y0 + y1) / 2.0, 4), min(x0, x1), max(x0, x1)))
        elif abs(x1 - x0) < 0.01 and abs(y1 - y0) > 0.05:
            ver.append((round((x0 + x1) / 2.0, 4), min(y0, y1), max(y0, y1)))

    def emparejar(lista):
        res = []
        lista = sorted(lista)
        for i in range(len(lista)):
            c1, a1, b1 = lista[i]
            for j in range(i + 1, len(lista)):
                c2, a2, b2 = lista[j]
                sep = c2 - c1
                if sep > max(espesores) + tol:
                    break                      # ordenado: mas alla ya no hay pareja
                if not any(abs(sep - e) <= tol for e in espesores):
                    continue
                desde, hasta = max(a1, a2), min(b1, b2)
                if hasta - desde < solape_min:
                    continue
                res.append(((c1 + c2) / 2.0, desde, hasta, sep))
        return res

    muros = [("H", c, a, b, t) for c, a, b, t in emparejar(hor)]
    muros += [("V", c, a, b, t) for c, a, b, t in emparejar(ver)]
    return _fusionar(muros)


def _fusionar(muros, tol=0.03):
    """Une tramos colineales que se solapan o se tocan, para no crear muros partidos."""
    muros = sorted(muros, key=lambda m: (m[0], round(m[1], 2), round(m[4], 3), m[2]))
    out = []
    for m in muros:
        if out:
            p = out[-1]
            if (p[0] == m[0] and abs(p[1] - m[1]) <= tol and abs(p[4] - m[4]) <= tol
                    and m[2] <= p[3] + tol):
                out[-1] = (p[0], p[1], p[2], max(p[3], m[3]), p[4])
                continue
        out.append(m)
    return out


def tipo_muro(d, DB, espesor_ft, nombre):
    """Tipo de muro de bloque del espesor pedido, creado si no existe."""
    for wt in DB.FilteredElementCollector(d).OfClass(DB.WallType):
        try:
            if wt.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == nombre:
                return wt
        except Exception:
            pass
    base = None
    for wt in DB.FilteredElementCollector(d).OfClass(DB.WallType):
        if wt.Kind == DB.WallKind.Basic:
            base = wt
            break
    nuevo = base.Duplicate(nombre)
    mat = None
    for mm in DB.FilteredElementCollector(d).OfClass(DB.Material):
        n = mm.Name.upper()
        if "MAMPOST" in n or "BLOQUE" in n or "MASONRY" in n or "CONCRET" in n:
            mat = mm
            break
    capa = DB.CompoundStructureLayer(espesor_ft, DB.MaterialFunctionAssignment.Structure,
                                     mat.Id if mat else DB.ElementId.InvalidElementId)
    cs = DB.CompoundStructure.CreateSimpleCompoundStructure(
        __import__("System").Collections.Generic.List[DB.CompoundStructureLayer]([capa]))
    nuevo.SetCompoundStructure(cs)
    return nuevo


def crear_niveles(d, DB, cotas_ft, base_ft):
    """Crea niveles a partir de las cotas leidas del CAD, con la planta baja en 0."""
    hechos = {}
    ya = {}
    for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
        ya[round(l.Elevation, 3)] = l
    for nombre, cota in cotas_ft:
        z = round(cota - base_ft, 3)
        if z in ya:
            hechos[nombre] = ya[z]
            continue
        l = DB.Level.Create(d, z)
        try:
            l.Name = nombre
        except Exception:
            pass
        hechos[nombre] = l
        ya[z] = l
    return hechos


def levantar_muros(d, DB, muros, tipos, nivel, altura_ft, log):
    """Crea los muros de Revit. Una transaccion por muro: un fallo no tumba el resto."""
    n = 0
    for ori, c, desde, hasta, esp in muros:
        if ori == "H":
            p0, p1 = DB.XYZ(desde, c, 0), DB.XYZ(hasta, c, 0)
        else:
            p0, p1 = DB.XYZ(c, desde, 0), DB.XYZ(c, hasta, 0)
        clave = min(tipos, key=lambda k: abs(k - esp))
        t = DB.Transaction(d, "muro")
        t.Start()
        try:
            w = DB.Wall.Create(d, DB.Line.CreateBound(p0, p1), tipos[clave].Id,
                               nivel.Id, altura_ft, 0.0, False, False)
            w.get_Parameter(DB.BuiltInParameter.WALL_KEY_REF_PARAM).Set(0)  # eje = linea de localizacion
            t.Commit()
            n += 1
        except Exception as ex:
            t.RollBack()
            log.append("muro %s %.2f: %s" % (ori, c, str(ex)[:70]))
    return n
