# -*- coding: utf-8 -*-
"""Montaje de laminas: recorte de vistas, extension de niveles y colocacion de viewports.

Resuelve de una vez los tropiezos que se repetian en cada juego de planos:

  - La LINEA DE TITULO del viewport entra en su caja. Si es mas larga que el dibujo,
    la vista "se sale del marco" aunque el dibujo quepa. Se ajusta al ancho del dibujo.
  - Los NIVELES se dibujan con la extension del modelo y cruzan todo el solar. Hay que
    darles extension especifica de vista; SetCurveInView exige una curva COINCIDENTE con
    la del datum, asi que se reutiliza su recta (origen y direccion) y solo se mueven los
    extremos. Si la vista aun no tiene curva especifica, se parte de la del modelo.
  - Las CAMARAS y marcadores de vista no son dibujo: se ocultan.
  - El area util de la hoja no es el marco: hay que descontar el cajetin.

Se ejecuta dentro de Revit.
"""
M = 0.3048
FT = 1.0 / M

# area util de la hoja de este estudio (cajetin a la derecha), en metros de hoja
AREA_UTIL = (-0.485, -0.295, 0.250, 0.275)


def acotar_niveles(d, DB, v, margen=0.5):
    """Limita la extension de los niveles al ancho del recorte de la vista."""
    cb = v.CropBox
    tr = cb.Transform
    esq = [tr.OfPoint(DB.XYZ(x, y, 0)) for x in (cb.Min.X, cb.Max.X) for y in (cb.Min.Y, cb.Max.Y)]
    niveles = list(DB.FilteredElementCollector(d, v.Id).OfClass(DB.Level))
    # Primero se devuelve la extension al modelo. Si la vista arrastra una extension 2D
    # antigua que quedo FUERA del recorte actual, GetCurvesInView no devuelve nada y
    # SetCurveInView responde "curve not coincident": hay que resetear y regenerar.
    for l in niveles:
        try:
            l.SetDatumExtentType(DB.DatumEnds.End0, v, DB.DatumExtentType.Model)
            l.SetDatumExtentType(DB.DatumEnds.End1, v, DB.DatumExtentType.Model)
        except Exception:
            pass
    d.Regenerate()
    for l in niveles:
        try:
            l.SetDatumExtentType(DB.DatumEnds.End0, v, DB.DatumExtentType.ViewSpecific)
            l.SetDatumExtentType(DB.DatumEnds.End1, v, DB.DatumExtentType.ViewSpecific)
        except Exception:
            pass
    d.Regenerate()
    n = 0
    for l in niveles:
        try:
            cur = list(l.GetCurvesInView(DB.DatumExtentType.ViewSpecific, v))
            if not cur:
                cur = list(l.GetCurvesInView(DB.DatumExtentType.Model, v))
            if not cur:
                continue
            c = cur[0]
            o = c.GetEndPoint(0)
            dr = (c.GetEndPoint(1) - o).Normalize()
            ts = [(p - o).DotProduct(dr) for p in esq]
            l.SetCurveInView(DB.DatumExtentType.ViewSpecific, v,
                             DB.Line.CreateBound(o + dr.Multiply(min(ts) - margen * FT),
                                                 o + dr.Multiply(max(ts) + margen * FT)))
            n += 1
        except Exception:
            pass
    return n


def ocultar_ayudas(d, DB, v):
    """Oculta camaras y marcadores de vista: son ayudas de modelado, no dibujo.

    Muchas veces CanBeHidden devuelve False para el marcador de otra vista; entonces
    hay que ocultar la CATEGORIA en esta vista, no el elemento.
    """
    from System.Collections.Generic import List
    for nom in ("OST_Cameras", "OST_Viewers"):
        bic = getattr(DB.BuiltInCategory, nom, None)
        if bic is None:
            continue
        c = DB.Category.GetCategory(d, bic)
        if c is None:
            continue
        try:
            if v.CanCategoryBeHidden(c.Id) and not v.GetCategoryHidden(c.Id):
                v.SetCategoryHidden(c.Id, True)
        except Exception:
            pass
    ids = []
    for nom in ("OST_Cameras", "OST_Viewers"):
        bic = getattr(DB.BuiltInCategory, nom, None)
        if bic is None:
            continue
        try:
            for e in DB.FilteredElementCollector(d, v.Id).OfCategory(bic).WhereElementIsNotElementType():
                if e.CanBeHidden(v):
                    ids.append(e.Id)
        except Exception:
            pass
    if ids:
        try:
            v.HideElements(List[DB.ElementId](ids))
        except Exception:
            return 0
    return len(ids)


def ajustar_titulo(d, DB, vp):
    """Pone la linea de titulo del viewport del ancho del dibujo."""
    v = d.GetElement(vp.ViewId)
    try:
        cb = v.CropBox
        w = (cb.Max.X - cb.Min.X) / float(v.Scale)
    except Exception:
        return False
    if w <= 0:
        return False
    try:
        vp.LabelLineLength = w
        vp.LabelOffset = DB.XYZ(0.0, -0.012 * FT, 0.0)
        return True
    except Exception:
        return False


def caja(vp):
    o = vp.GetBoxOutline()
    return (o.MinimumPoint.X * M, o.MinimumPoint.Y * M,
            o.MaximumPoint.X * M, o.MaximumPoint.Y * M)


def acomodar(d, DB, hoja, area=None, sep=0.03):
    """Coloca los viewports de una hoja en filas dentro del area util, sin solapes.

    Devuelve el informe de la hoja. No abre transaccion: llamar dentro de una.
    """
    a = area or AREA_UTIL
    vps = [d.GetElement(i) for i in hoja.GetAllViewports()]
    if not vps:
        return u"hoja %s: vacia" % hoja.SheetNumber
    datos = []
    for vp in vps:
        c = caja(vp)
        datos.append([vp, c[2] - c[0], c[3] - c[1]])
    # filas: se van llenando mientras quepan a lo ancho
    filas = []
    act = []
    ancho = 0.0
    util_w = a[2] - a[0]
    for it in datos:
        w = it[1]
        if act and ancho + sep + w > util_w:
            filas.append(act); act = []; ancho = 0.0
        act.append(it)
        ancho += (sep if ancho else 0.0) + w
    if act:
        filas.append(act)
    alto = sum(max(i[2] for i in f) for f in filas) + sep * (len(filas) - 1)
    y = a[3] - max(0.0, ((a[3] - a[1]) - alto) / 2.0)
    for f in filas:
        h = max(i[2] for i in f)
        w = sum(i[1] for i in f) + sep * (len(f) - 1)
        x = a[0] + max(0.0, (util_w - w) / 2.0)
        for vp, iw, ih in f:
            c = caja(vp)
            cx = x + iw / 2.0
            cy = y - h / 2.0
            cen = vp.GetBoxCenter()
            vp.SetBoxCenter(DB.XYZ(cen.X + (cx - (c[0] + c[2]) / 2.0) * FT,
                                   cen.Y + (cy - (c[1] + c[3]) / 2.0) * FT, 0))
            x += iw + sep
        y -= h + sep
    return u"hoja %s: %d vistas en %d filas" % (hoja.SheetNumber, len(vps), len(filas))


def revisar(d, DB, hoja):
    """Devuelve las incidencias de encaje de una hoja."""
    tb = DB.FilteredElementCollector(d, hoja.Id).OfCategory(
        DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().FirstElement()
    inc = []
    marco = None
    if tb is not None:
        b = tb.get_BoundingBox(hoja)
        marco = (b.Min.X * M, b.Min.Y * M, b.Max.X * M, b.Max.Y * M)
    cajas = []
    for i in hoja.GetAllViewports():
        vp = d.GetElement(i)
        c = caja(vp)
        nom = d.GetElement(vp.ViewId).Name
        if marco and (c[0] < marco[0] or c[2] > marco[2] or c[1] < marco[1] or c[3] > marco[3]):
            inc.append(u"'%s' se sale del marco" % nom)
        for c2, n2 in cajas:
            if not (c[2] < c2[0] or c[0] > c2[2] or c[3] < c2[1] or c[1] > c2[3]):
                inc.append(u"'%s' se solapa con '%s'" % (nom, n2))
        cajas.append((c, nom))
    return inc


# ---------------------------------------------------------------------------
# Anotacion de elevaciones y secciones
# ---------------------------------------------------------------------------

def _plano(DB, v):
    """Devuelve p(h, z): punto del plano de la vista a distancia h a la derecha y cota z."""
    base = DB.XYZ(v.Origin.X, v.Origin.Y, 0.0)
    r = v.RightDirection

    def p(h, z):
        return DB.XYZ(base.X + r.X * h * FT, base.Y + r.Y * h * FT, z * FT)
    return p


def _rango_h(DB, v):
    """Rango horizontal del recorte, medido sobre la direccion derecha de la vista."""
    cb = v.CropBox
    tr = cb.Transform
    base = DB.XYZ(v.Origin.X, v.Origin.Y, 0.0)
    r = v.RightDirection
    hs = []
    zs = []
    for x in (cb.Min.X, cb.Max.X):
        for y in (cb.Min.Y, cb.Max.Y):
            q = tr.OfPoint(DB.XYZ(x, y, 0))
            hs.append((q - base).DotProduct(r) * M)
            zs.append(q.Z * M)
    return min(hs), max(hs), min(zs), max(zs)


def cotas_de_niveles(d, DB, v, dtipo, z0=-2.0, z1=12.0, fuera=1.2):
    """Cadena vertical de cotas apoyada en los niveles, a la izquierda del dibujo.

    R-005 7.2: se acota en plantas, elevaciones Y secciones. Las referencias de nivel
    son lo unico estable entre versiones; hay que crearlas DESPUES de fijar la extension
    de los niveles, porque si la extension cambia Revit borra la cota sin avisar.
    """
    p = _plano(DB, v)
    hmin, hmax, _, _ = _rango_h(DB, v)
    niveles = sorted(DB.FilteredElementCollector(d).OfClass(DB.Level), key=lambda l: l.Elevation)
    refs = DB.ReferenceArray()
    zs = []
    for l in niveles:
        z = l.Elevation * M
        if z0 <= z <= z1:
            refs.Append(DB.Reference(l))
            zs.append(z)
    if refs.Size < 2:
        return 0
    h = hmin - fuera
    ln = DB.Line.CreateBound(p(h, min(zs)), p(h, max(zs)))
    dim = d.Create.NewDimension(v, ln, refs, dtipo)
    n = refs.Size - 1
    # cota total, mas afuera
    if refs.Size > 2:
        try:
            tot = DB.ReferenceArray()
            tot.Append(DB.Reference(niveles[0]))
            tot.Append(DB.Reference([l for l in niveles if l.Elevation * M <= z1][-1]))
            ln2 = DB.Line.CreateBound(p(h - 0.6, min(zs)), p(h - 0.6, max(zs)))
            d.Create.NewDimension(v, ln2, tot, dtipo)
            n += 1
        except Exception:
            pass
    return n


# Redaccion normalizada de las notas de material. El modelo de este proyecto trae los
# tipos genericos de Revit ("Por defecto - 20 cm") sin material asignado, asi que poner
# el nombre del tipo en el plano no informa de nada. Se mide el ESPESOR REAL en el modelo
# y se completa con la especificacion del proyecto, la misma que llevan las secciones.
CATS_MAT = (("OST_Roofs", u"CUBIERTA"), ("OST_Walls", u"MURO"),
            ("OST_Floors", u"LOSA"), ("OST_Windows", u"VENTANA"),
            ("OST_Doors", u"PUERTA"))

REDACCION = {
    u"MURO": u"MURO DE BLOQUE DE HORMIGON e=%.2f m\nPAÑETADO Y PINTADO AMBAS CARAS",
    u"LOSA": u"LOSA DE HORMIGON ARMADO e=%.2f m\nPISO DE PORCELANATO",
    u"CUBIERTA": u"LOSA DE TECHO H.A. e=%.2f m\nFINO E IMPERMEABILIZACION",
}
GENERICOS = (u"POR DEFECTO", u"DEFAULT", u"<POR CATEGOR", u"BASIC WALL", u"MURO BASICO")
PREFIJOS = (u"MURO", u"LOSA", u"CUBIERTA", u"VENTANA", u"PUERTA")


def _espesor(d, DB, e):
    """Espesor real del elemento, medido en el modelo."""
    try:
        t = d.GetElement(e.GetTypeId())
        cs = t.GetCompoundStructure()
        if cs:
            return sum(l.Width for l in cs.GetLayers()) * M
    except Exception:
        pass
    for bip in ("WALL_ATTR_WIDTH_PARAM", "FLOOR_ATTR_THICKNESS_PARAM", "ROOF_ATTR_THICKNESS_PARAM"):
        b = getattr(DB.BuiltInParameter, bip, None)
        if b is None:
            continue
        try:
            t = d.GetElement(e.GetTypeId())
            pr = t.get_Parameter(b) or e.get_Parameter(b)
            if pr:
                v = pr.AsDouble() * M
                if v > 0:
                    return v
        except Exception:
            pass
    return 0.0


def _materiales(d, DB, e):
    out = []
    try:
        for mid in e.GetMaterialIds(False):
            m = d.GetElement(mid)
            if m is None:
                continue
            n = m.Name
            if n and not any(g in n.upper() for g in GENERICOS) and n not in out:
                out.append(n)
    except Exception:
        pass
    return out


CATS_MAT = (("OST_Roofs", u"CUBIERTA"), ("OST_Walls", u"MURO"),
            ("OST_Floors", u"LOSA"), ("OST_Windows", u"VENTANA"),
            ("OST_Doors", u"PUERTA"))


def _nombre_tipo(d, DB, e):
    try:
        t = d.GetElement(e.GetTypeId())
        p = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        if p and p.AsString():
            return p.AsString()
        p = t.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME)
        if p and p.AsString():
            return p.AsString()
    except Exception:
        pass
    return None


def notas_material(d, DB, v, tt, cats=CATS_MAT, limpiar=True):
    """Una nota por tipo de elemento presente en la vista, con directriz a su elemento.

    El espesor se MIDE en el modelo; el acabado es el del pliego del proyecto (el mismo
    que llevan las secciones). En puertas y ventanas se usan los materiales reales, que
    si estan cargados en las familias.
    """
    if limpiar:
        viejos = []
        for t in DB.FilteredElementCollector(d, v.Id).OfClass(DB.TextNote):
            s0 = (t.Text or "").strip().upper()
            if any(s0.startswith(p + u":") or s0.startswith(p + u" DE ") for p in PREFIJOS):
                viejos.append(t.Id)
        for i in viejos:
            try:
                d.Delete(i)
            except Exception:
                pass

    hmin, hmax, zmin, zmax = _rango_h(DB, v)
    p = _plano(DB, v)
    n = 0
    z = zmax - 0.8
    for nom, titulo in cats:
        bic = getattr(DB.BuiltInCategory, nom, None)
        if bic is None:
            continue
        elegido = None
        try:
            for e in DB.FilteredElementCollector(d, v.Id).OfCategory(bic).WhereElementIsNotElementType():
                b = e.get_BoundingBox(v)
                if b is None:
                    continue
                elegido = (e, b)
                break
        except Exception:
            pass
        if elegido is None:
            continue
        e, b = elegido
        if titulo in REDACCION:
            esp = _espesor(d, DB, e)
            if esp <= 0:
                continue
            texto = REDACCION[titulo] % esp
        else:
            mats = _materiales(d, DB, e)
            tipo = _nombre_tipo(d, DB, e) or u""
            med = tipo if not any(g in tipo.upper() for g in GENERICOS) else u""
            med = med.rstrip(u" 0123456789") if med else u""
            texto = u"%s DE %s%s" % (titulo, u" Y ".join(m.split(" - ")[0].upper() for m in mats[:2])
                                     or u"CARPINTERIA", (u"\n%s" % med) if med else u"")
        try:
            o = DB.TextNoteOptions(tt.Id)
            o.HorizontalAlignment = DB.HorizontalTextAlignment.Left
            # OJO: Revit separa lineas de un TextNote con \r, no con \n.
            t = DB.TextNote.Create(d, v.Id, p(hmax + 0.9, z), texto.replace(u"\n", u"\r"), o)
            try:
                ldr = t.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_L)
                ldr.End = DB.XYZ((b.Min.X + b.Max.X) / 2.0, (b.Min.Y + b.Max.Y) / 2.0,
                                 (b.Min.Z + b.Max.Z) / 2.0)
            except Exception:
                pass
            n += 1
            z -= 1.3
        except Exception:
            pass
    return n


def limpiar_fuera(d, DB, v, margen=5.0, clases=None):
    """Borra la anotacion que quedo FUERA del recorte de la vista.

    Una cota o un texto abandonado a 60 m del dibujo no se ve al trabajar, pero engorda
    la caja del viewport y hace que la vista "se salga del marco" en la hoja.
    Devuelve el numero de elementos borrados.
    """
    plano = str(v.ViewType) in ("FloorPlan", "CeilingPlan", "EngineeringPlan",
                                "AreaPlan", "Detail")
    if plano:
        cb = v.CropBox
        x0, y0 = cb.Min.X * M - margen, cb.Min.Y * M - margen
        x1, y1 = cb.Max.X * M + margen, cb.Max.Y * M + margen
    else:
        hmin, hmax, zmin, zmax = _rango_h(DB, v)
        base = DB.XYZ(v.Origin.X, v.Origin.Y, 0.0)
        r = v.RightDirection
    clases = clases or (DB.Dimension, DB.TextNote, DB.IndependentTag)
    fuera = []
    for cl in clases:
        try:
            # la vista puede no haberse dibujado nunca: se filtra por OwnerViewId
            for e in DB.FilteredElementCollector(d).OfClass(cl):
                if e.OwnerViewId != v.Id:
                    continue
                b = e.get_BoundingBox(v)
                if b is None:
                    continue
                if plano:
                    if (b.Min.X * M > x1 or b.Max.X * M < x0 or
                            b.Min.Y * M > y1 or b.Max.Y * M < y0):
                        fuera.append(e.Id)
                    continue
                hs = []
                for X in (b.Min.X, b.Max.X):
                    for Y in (b.Min.Y, b.Max.Y):
                        hs.append((DB.XYZ(X, Y, 0) - base).DotProduct(r) * M)
                # basta con que SOBRESALGA: una cota abandonada suele empezar junto al
                # dibujo y estirarse decenas de metros, asi que exigir que este entera
                # fuera del recorte no la detecta.
                if max(hs) > hmax + margen or min(hs) < hmin - margen:
                    fuera.append(e.Id)
        except Exception:
            pass
    n = 0
    for i in fuera:
        try:
            d.Delete(i)
            n += 1
        except Exception:
            pass
    return n


# ---------------------------------------------------------------------------
# Acotacion de plantas (R-005 7.2)
# ---------------------------------------------------------------------------

def nivel_de(d, DB, v):
    """Nivel de una vista en planta. ViewPlan no expone GenLevel en IronPython."""
    try:
        if v.GenLevel is not None:
            return v.GenLevel
    except Exception:
        pass
    try:
        p = v.get_Parameter(DB.BuiltInParameter.PLAN_VIEW_LEVEL)
        if p and p.AsString():
            for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
                if l.Name == p.AsString():
                    return l
    except Exception:
        pass
    return None


def _caras_de(d, DB, v, eje, x0, y0, x1, y1, tol, muros, vista_geom=None):
    """OJO: con `op.View` puesto, la geometria es la del CORTE de la vista y sus
    referencias salen degeneradas si el muro no se dibuja en ella: aparecen cotas de
    valor cero que Revit ni siquiera pinta. Con la geometria del MODELO (sin op.View)
    las caras son solidas y la referencia sirve para acotar."""
    op = DB.Options()
    op.ComputeReferences = True
    op.IncludeNonVisibleObjects = False
    op.DetailLevel = DB.ViewDetailLevel.Fine
    if vista_geom is not None:
        op.View = vista_geom
    res = []
    op2 = DB.Options()
    op2.ComputeReferences = True
    op2.IncludeNonVisibleObjects = False
    op2.DetailLevel = DB.ViewDetailLevel.Fine
    op = op2
    for w in muros:
        try:
            for obj in w.get_Geometry(op):
                if not isinstance(obj, DB.Solid):
                    continue
                for f in obj.Faces:
                    if not isinstance(f, DB.PlanarFace):
                        continue
                    nrm = f.FaceNormal
                    if abs(nrm.Z) > 0.2:
                        continue
                    if eje == "x" and abs(abs(nrm.X) - 1.0) > 0.05:
                        continue
                    if eje == "y" and abs(abs(nrm.Y) - 1.0) > 0.05:
                        continue
                    if f.Reference is None:
                        continue
                    o = f.Origin
                    px, py = o.X * M, o.Y * M
                    if not (x0 <= px <= x1 and y0 <= py <= y1):
                        continue
                    res.append((px if eje == "x" else py, f.Reference))
        except Exception:
            pass
    res.sort()
    out = []
    for val, r in res:
        if not out or abs(val - out[-1][0]) > tol:
            out.append((val, r))
    return out


def _caras_planta(d, DB, v, eje, x0, y0, x1, y1, tol=0.02):
    """Referencias de caras de muro perpendiculares al eje, dentro del recorte.

    La linea de localizacion de un muro NO sirve como referencia de cota: hay que sacar
    las CARAS de la geometria con ComputeReferences.
    """
    op = DB.Options()
    op.ComputeReferences = True
    op.IncludeNonVisibleObjects = False
    op.View = v
    res = []
    # OJO: FilteredElementCollector(d, v.Id) devuelve 0 elementos de modelo si la vista
    # no se ha llegado a dibujar nunca en la sesion. Para acotar hay que buscar los muros
    # en todo el documento y filtrarlos por nivel y por el recorte.
    nivel = None
    try:
        nivel = v.GenLevel
    except Exception:
        pass
    # Solo sirven los muros VISIBLES en la vista: de los demas, get_Geometry con op.View
    # devuelve geometria degenerada y salen cotas de valor cero que no se dibujan.
    muros = list(DB.FilteredElementCollector(d, v.Id).OfCategory(
        DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType())
    if muros:
        muros = [w for w in muros
                 if w.get_BoundingBox(None) is not None and
                 not (w.get_BoundingBox(None).Max.X * M < x0 or w.get_BoundingBox(None).Min.X * M > x1 or
                      w.get_BoundingBox(None).Max.Y * M < y0 or w.get_BoundingBox(None).Min.Y * M > y1)]
        return _caras_de(d, DB, v, eje, x0, y0, x1, y1, tol, muros)
    nivel = nivel_de(d, DB, v)
    for w in DB.FilteredElementCollector(d).OfCategory(
            DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType():
        try:
            b = w.get_BoundingBox(None)
            if b is None:
                continue
            if b.Max.X * M < x0 or b.Min.X * M > x1 or b.Max.Y * M < y0 or b.Min.Y * M > y1:
                continue
            if nivel is not None:
                lid = w.get_Parameter(DB.BuiltInParameter.WALL_BASE_CONSTRAINT)
                if lid and lid.AsElementId() != nivel.Id:
                    continue
            muros.append(w)
        except Exception:
            pass
    op2 = DB.Options()
    op2.ComputeReferences = True
    op2.IncludeNonVisibleObjects = False
    op2.DetailLevel = DB.ViewDetailLevel.Fine
    op = op2
    for w in muros:
        try:
            for obj in w.get_Geometry(op):
                if not isinstance(obj, DB.Solid):
                    continue
                for f in obj.Faces:
                    if not isinstance(f, DB.PlanarFace):
                        continue
                    nrm = f.FaceNormal
                    if abs(nrm.Z) > 0.2:
                        continue
                    if eje == "x" and abs(abs(nrm.X) - 1.0) > 0.05:
                        continue
                    if eje == "y" and abs(abs(nrm.Y) - 1.0) > 0.05:
                        continue
                    if f.Reference is None:
                        continue
                    o = f.Origin
                    px, py = o.X * M, o.Y * M
                    if not (x0 <= px <= x1 and y0 <= py <= y1):
                        continue
                    res.append((px if eje == "x" else py, f.Reference))
        except Exception:
            pass
    res.sort()
    out = []
    for val, r in res:
        if not out or abs(val - out[-1][0]) > tol:
            out.append((val, r))
    return out


def cotas_planta(d, DB, v, dtipo, fuera=1.2, sep=0.8):
    """Cadenas de cotas exteriores de una planta: panos en los dos ejes y cota total.

    R-005 7.2: en plantas se inscriben todas las dimensiones exteriores e interiores,
    dejando LIBRE la superficie central de los espacios; por eso las cadenas van fuera.
    """
    cb = v.CropBox
    x0, y0 = cb.Min.X * M, cb.Min.Y * M
    x1, y1 = cb.Max.X * M, cb.Max.Y * M
    n = 0
    for eje in ("x", "y"):
        caras = _caras_planta(d, DB, v, eje, x0, y0, x1, y1)
        if len(caras) < 2:
            continue
        refs = DB.ReferenceArray()
        for _, r in caras:
            refs.Append(r)
        a, b = caras[0][0], caras[-1][0]
        if eje == "x":
            pos = y0 + fuera
            ln = DB.Line.CreateBound(DB.XYZ(a / M, pos / M, 0), DB.XYZ(b / M, pos / M, 0))
            ln2 = DB.Line.CreateBound(DB.XYZ(a / M, (pos - sep) / M, 0), DB.XYZ(b / M, (pos - sep) / M, 0))
        else:
            pos = x0 + fuera
            ln = DB.Line.CreateBound(DB.XYZ(pos / M, a / M, 0), DB.XYZ(pos / M, b / M, 0))
            ln2 = DB.Line.CreateBound(DB.XYZ((pos - sep) / M, a / M, 0), DB.XYZ((pos - sep) / M, b / M, 0))
        try:
            d.Create.NewDimension(v, ln, refs, dtipo)
            n += refs.Size - 1
        except Exception:
            pass
        # cota total, por fuera de la cadena de panos
        try:
            tot = DB.ReferenceArray()
            tot.Append(caras[0][1])
            tot.Append(caras[-1][1])
            d.Create.NewDimension(v, ln2, tot, dtipo)
            n += 1
        except Exception:
            pass
    return n
