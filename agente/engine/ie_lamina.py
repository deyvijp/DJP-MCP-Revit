# -*- coding: utf-8 -*-
"""Lamina IE del estudio: planta de luminarias + leyenda en una hoja (IronPython).

Formato del juego de referencia (convenciones-electricas.md): planta a 1:50 con
titulo «PLANTA LUMINARIA 1ER NIVEL» y «ESC. 1:50», y la «Leyenda Simbologia
Electrica» a la derecha, en la hoja con el cajetin del proyecto.

    import ie_lamina
    hoja = ie_lamina.luminarias(doc, DB, "Nivel 1", numero="IE-01")
"""
import os
import re

import ie_leyenda

FT = 1.0 / 0.3048
ORDINAL = {"Nivel 1": "1ER NIVEL", "Nivel 2": "2DO NIVEL", "Nivel 3": "3ER NIVEL", "Nivel 4": "4TO NIVEL"}


GENERICOS = re.compile(r"^(a\d|carta|legal|tabloide)\b.*(m\xe9trico|metrico|metric|vac\xedo|vacio|empty|imperial)?", re.I)
CARPETA_CAJETINES = os.path.join(os.environ.get("APPDATA", ""), "Pascore", "cajetines")


def _cajetin(doc, DB):
    """El cajetin de la oficina, nunca el generico de Autodesk:
    1) el que ya usan las hojas del proyecto (sin contar las que hizo Pascore);
    2) cualquier cajetin cargado que no sea de los genericos (A0..A4 metrico/vacio);
    3) el que el estudio dejo en %APPDATA%\\Pascore\\cajetines (se carga al proyecto);
    4) si no hay otro, el generico, y se avisa."""
    uso = {}
    for h in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet):
        if h.SheetNumber.upper().startswith(("IE-", "IS-", "EST-")):
            continue
        for tb in DB.FilteredElementCollector(doc, h.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks):
            uso[tb.GetTypeId()] = uso.get(tb.GetTypeId(), 0) + 1
    if uso:
        return doc.GetElement(max(uso, key=uso.get)), None
    tipos = list(DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsElementType())
    propios = [t for t in tipos if not GENERICOS.match((t.FamilyName or "").strip())]
    if not propios and os.path.isdir(CARPETA_CAJETINES):
        import clr
        for f in sorted(os.listdir(CARPETA_CAJETINES)):
            if f.lower().endswith(".rfa"):
                ref = clr.Reference[DB.Family]()
                if doc.LoadFamily(os.path.join(CARPETA_CAJETINES, f), ref):
                    tipos = list(DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsElementType())
                    propios = [t for t in tipos if not GENERICOS.match((t.FamilyName or "").strip())]
                    break
    if propios:
        # de la familia de la oficina, el tipo que usa el juego de referencia si esta; si no, el primero
        for t in propios:
            if t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "A0 portrait 000":
                return t, None
        return propios[0], None
    if not tipos:
        raise Exception("el proyecto no tiene cajetin (familia de hoja) cargado")
    return tipos[0], "no hay cajetin de la oficina: se uso el generico " + tipos[0].FamilyName


def _tipo_ventana_sin_titulo(doc, DB, ventana):
    """Tipo de ventana de vista «IE Sin titulo» (copia del actual con el titulo apagado)."""
    for t in DB.FilteredElementCollector(doc).OfClass(DB.ElementType):
        if t.FamilyName == doc.GetElement(ventana.GetTypeId()).FamilyName and \
                t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "IE Sin titulo":
            return t
    nuevo = doc.GetElement(ventana.GetTypeId()).Duplicate("IE Sin titulo")
    p = nuevo.get_Parameter(DB.BuiltInParameter.VIEWPORT_ATTR_SHOW_LABEL)
    if p and not p.IsReadOnly:
        p.Set(0)
    return nuevo


def _centrar(doc, DB, ventana, cx, cy):
    """Centra la caja de la ventana en (cx, cy)."""
    c = ventana.GetBoxOutline()
    mx = (c.MinimumPoint.X + c.MaximumPoint.X) / 2.0
    my = (c.MinimumPoint.Y + c.MaximumPoint.Y) / 2.0
    DB.ElementTransformUtils.MoveElement(doc, ventana.Id, DB.XYZ(cx - mx, cy - my, 0))


def _colocar(doc, DB, ventana, x, y, ancla_x="iz", ancla_y="ar", alto_extra=0.0):
    """Mueve la ventana para que su caja quede anclada en (x, y). Viewport.Create
    coloca por el centro; asi se controla el borde."""
    c = ventana.GetBoxOutline()
    px = c.MinimumPoint.X if ancla_x == "iz" else c.MaximumPoint.X
    py = c.MaximumPoint.Y if ancla_y == "ar" else c.MinimumPoint.Y - alto_extra
    DB.ElementTransformUtils.MoveElement(doc, ventana.Id, DB.XYZ(x - px, y - py, 0))


def _inicio_franja(doc, DB, hoja, x0, x1):
    """Donde empieza la franja del cajetin (su bloque de datos, a la derecha):
    la linea vertical larga mas a la derecha que no sea el borde de la hoja."""
    mejor = None
    o = DB.Options()
    tb = [e for e in DB.FilteredElementCollector(doc, hoja.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0]
    try:
        for g in tb.get_Geometry(o):
            trozos = g.GetInstanceGeometry() if isinstance(g, DB.GeometryInstance) else [g]
            for e in trozos:
                if not isinstance(e, DB.Line):
                    continue
                a, b = e.GetEndPoint(0), e.GetEndPoint(1)
                if abs(a.X - b.X) > 1e-6 or abs(a.Y - b.Y) < (x1 - x0) * 0.25:
                    continue                      # solo verticales largas
                if a.X > x0 + (x1 - x0) * 0.5 and a.X < x1 - 1e-6:
                    mejor = a.X if mejor is None else min(mejor, a.X)
    except Exception:
        pass
    return mejor if mejor else x0 + (x1 - x0) * 0.85


def _tipo_titulo(doc, DB):
    """Texto de titulo de dibujo del estudio: 5 mm (juego-de-planos.md: titulo de 5 mm subrayado)."""
    for t in DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType):
        if t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "IE Titulo 5mm":
            return t
    nuevo = _tipo_texto(doc, DB).Duplicate("IE Titulo 5mm")
    nuevo.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).Set(5.0 / 304.8)
    return nuevo


def _tipo_texto(doc, DB):
    for t in DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType):
        if t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "IE Texto":
            return t
    raise Exception("falta el tipo de texto IE Texto: genera antes la planta de luminarias")


PLANOS = {
    "luminarias": ("IE Luminarias ", "PLANTA LUMINARIA %s", "LUMINARIAS"),
    "tomacorrientes": ("IE Tomacorrientes ", "PLANTA TOMACORRIENTES %s", "TOMACORRIENTES"),
    "aires": ("IE A-A ", "PLANTA A/A %s", "AIRES"),
}


def aires(doc, DB, nivel_nombre="Nivel 1", numero="IE-06"):
    """Lamina de aire acondicionado."""
    return _lamina(doc, DB, nivel_nombre, numero, "aires")


def tomacorrientes(doc, DB, nivel_nombre="Nivel 1", numero="IE-02"):
    """Lamina de tomacorrientes (misma maqueta que la de luminarias)."""
    return _lamina(doc, DB, nivel_nombre, numero, "tomacorrientes")


def luminarias(doc, DB, nivel_nombre="Nivel 1", numero="IE-01"):
    return _lamina(doc, DB, nivel_nombre, numero, "luminarias")


def diagramas(doc, DB, numero="IE-05", titulo="DIAGRAMA UNIFILAR Y CUADRO DE CARGAS"):
    """Lamina de diagramas: unifilar arriba y cuadro de cargas + memoria debajo."""
    unifilar = _por_nombre(doc, DB, DB.ViewDrafting, "IE Diagrama unifilar")
    cuadro = _por_nombre(doc, DB, DB.ViewDrafting, "IE Cuadro de cargas")
    hoja, cajetin, aviso = _hoja(doc, DB, numero, titulo)
    doc.Regenerate()
    x0, y0, x1, y1, margen, franja = _zona(doc, DB, hoja)
    ux0, ux1, uy0, uy1 = x0 + margen, franja - margen, y0 + margen, y1 - margen
    vps = []
    for v in (unifilar, cuadro):
        vp = DB.Viewport.Create(doc, hoja.Id, v.Id, DB.XYZ(0, 0, 0))
        vp.ChangeTypeId(_tipo_ventana_sin_titulo(doc, DB, vp).Id)
        vps.append(vp)
    doc.Regenerate()
    # unifilar arriba y cuadro debajo, los dos centrados en la zona util
    _centrar(doc, DB, vps[0], (ux0 + ux1) / 2.0, 0)
    doc.Regenerate()
    c0 = vps[0].GetBoxOutline()
    _colocar(doc, DB, vps[0], (ux0 + ux1) / 2.0 - (c0.MaximumPoint.X - c0.MinimumPoint.X) / 2.0, uy1, "iz", "ar")
    doc.Regenerate()
    c0 = vps[0].GetBoxOutline()
    c1 = vps[1].GetBoxOutline()
    _colocar(doc, DB, vps[1], (ux0 + ux1) / 2.0 - (c1.MaximumPoint.X - c1.MinimumPoint.X) / 2.0,
             c0.MinimumPoint.Y - margen * 2, "iz", "ar")
    doc.Regenerate()
    return {"hoja": hoja, "cajetin": cajetin.FamilyName, "aviso": aviso}


def _por_nombre(doc, DB, clase, nombre):
    for v in DB.FilteredElementCollector(doc).OfClass(clase):
        if v.Name == nombre:
            return v
    raise Exception("falta la vista " + nombre)


def _hoja(doc, DB, numero, titulo):
    """Crea o reutiliza la hoja con el cajetin del proyecto."""
    hoja = None
    for h in list(DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)):
        if h.SheetNumber == numero:
            hoja = h
            break
    aviso = None
    if hoja is None:
        cajetin, aviso = _cajetin(doc, DB)
        hoja = DB.ViewSheet.Create(doc, cajetin.Id)
        hoja.SheetNumber = numero
    else:
        cajetin = doc.GetElement([e for e in DB.FilteredElementCollector(doc, hoja.Id)
                                  .OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0].GetTypeId())
        for e in list(DB.FilteredElementCollector(doc, hoja.Id).WhereElementIsNotElementType()):
            if isinstance(e, (DB.Viewport, DB.TextNote, DB.CurveElement)):
                doc.Delete(e.Id)
    hoja.Name = titulo
    return hoja, cajetin, aviso


def _zona(doc, DB, hoja):
    tb = [e for e in DB.FilteredElementCollector(doc, hoja.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0]
    bb = tb.get_BoundingBox(hoja)
    x0, y0, x1, y1 = bb.Min.X, bb.Min.Y, bb.Max.X, bb.Max.Y
    return x0, y0, x1, y1, 10.0 / 304.8, _inicio_franja(doc, DB, hoja, x0, x1)


def _lamina(doc, DB, nivel_nombre, numero, clase):
    """Crea (o rehace) la hoja. Dentro de una transaccion. Devuelve la hoja."""
    prefijo, plantilla_titulo, filas = PLANOS[clase]
    vista = [v for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan) if v.Name == prefijo + nivel_nombre]
    if not vista:
        raise Exception("no existe la vista " + prefijo + nivel_nombre)
    vista = vista[0]
    titulo = plantilla_titulo % ORDINAL.get(nivel_nombre, nivel_nombre.upper())
    # Reutilizar la hoja si ya existe (borrarla falla si esta abierta): se le quitan
    # las ventanas y lo que dibujo Pascore y se vuelve a montar.
    hoja = None
    for h in list(DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)):
        if h.SheetNumber == numero:
            hoja = h
            break
    aviso = None
    if hoja is None:
        cajetin, aviso = _cajetin(doc, DB)
        hoja = DB.ViewSheet.Create(doc, cajetin.Id)
        hoja.SheetNumber = numero
    else:
        cajetin = doc.GetElement([e for e in DB.FilteredElementCollector(doc, hoja.Id)
                                  .OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0].GetTypeId())
        for e in list(DB.FilteredElementCollector(doc, hoja.Id).WhereElementIsNotElementType()):
            if isinstance(e, (DB.Viewport, DB.TextNote, DB.CurveElement)):
                doc.Delete(e.Id)
    hoja.Name = titulo
    p = vista.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION)
    if p and not p.IsReadOnly:
        p.Set(titulo)
    leyenda = ie_leyenda.crear(doc, DB, "IE Leyenda " + numero, getattr(ie_leyenda, filas), _tipo_texto(doc, DB))
    p = leyenda.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION)
    if p and not p.IsReadOnly:
        p.Set("LEYENDA SIMBOLOG\xcdA EL\xc9CTRICA")
    doc.Regenerate()
    # Zona util = la hoja menos la franja del cajetin. La franja se detecta midiendo
    # donde empieza el bloque de textos del cajetin (a la derecha en los dos formatos
    # que usa el estudio); si no se puede medir, se asume el 85 % del ancho.
    tb = [e for e in DB.FilteredElementCollector(doc, hoja.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0]
    bb = tb.get_BoundingBox(hoja)
    x0, y0, x1, y1 = bb.Min.X, bb.Min.Y, bb.Max.X, bb.Max.Y
    margen = 10.0 / 304.8
    franja = _inicio_franja(doc, DB, hoja, x0, x1)
    ux0, ux1 = x0 + margen, franja - margen
    uy0, uy1 = y0 + margen, y1 - margen

    vp = DB.Viewport.Create(doc, hoja.Id, vista.Id, DB.XYZ(0, 0, 0))
    vl = DB.Viewport.Create(doc, hoja.Id, leyenda.Id, DB.XYZ(0, 0, 0))
    vl.ChangeTypeId(_tipo_ventana_sin_titulo(doc, DB, vl).Id)
    vp.ChangeTypeId(_tipo_ventana_sin_titulo(doc, DB, vp).Id)
    doc.Regenerate()
    # La planta va CENTRADA en la zona util (la hoja menos la franja del cajetin),
    # dejando abajo una banda para su titulo; la leyenda, arriba a la derecha de esa
    # zona, y si pisaria la planta, debajo de la leyenda no cabe: se baja a la
    # esquina inferior derecha.
    banda = 20.0 / 304.8
    _centrar(doc, DB, vp, (ux0 + ux1) / 2.0, (uy0 + banda + uy1) / 2.0)
    doc.Regenerate()
    cp = vp.GetBoxOutline()
    cl = vl.GetBoxOutline()
    ancho_l = cl.MaximumPoint.X - cl.MinimumPoint.X
    alto_l = cl.MaximumPoint.Y - cl.MinimumPoint.Y
    if ux1 - ancho_l - margen > cp.MaximumPoint.X:
        _colocar(doc, DB, vl, ux1, uy1, "de", "ar")                 # arriba a la derecha
    elif cp.MinimumPoint.X - margen - ancho_l > ux0:
        _colocar(doc, DB, vl, ux0, uy1, "iz", "ar")                 # arriba a la izquierda
    else:
        _colocar(doc, DB, vl, ux1, uy0 + alto_l, "de", "ar")        # abajo a la derecha
    doc.Regenerate()
    # titulo como en el juego de referencia: texto grande subrayado con doble linea
    # y «ESC. 1:50» debajo a la derecha (la etiqueta de vista de Revit partia el nombre)
    caja = vp.GetBoxOutline()
    tx, ty = caja.MinimumPoint.X, caja.MinimumPoint.Y - 12.0 / 304.8
    grande = _tipo_titulo(doc, DB)
    nota = DB.TextNote.Create(doc, hoja.Id, DB.XYZ(tx, ty, 0), titulo, grande.Id)
    doc.Regenerate()
    largo = max(nota.Width * vista.Scale / vista.Scale, 110.0 / 304.8)
    for dy in (1.2, 2.0):
        doc.Create.NewDetailCurve(hoja, DB.Line.CreateBound(DB.XYZ(tx, ty - (6.5 + dy) / 304.8, 0),
                                                            DB.XYZ(tx + largo, ty - (6.5 + dy) / 304.8, 0)))
    op = DB.TextNoteOptions(_tipo_texto(doc, DB).Id)
    op.HorizontalAlignment = DB.HorizontalTextAlignment.Right
    DB.TextNote.Create(doc, hoja.Id, DB.XYZ(tx + largo, ty - 9.5 / 304.8, 0), "ESC. 1:%d" % vista.Scale, op)
    doc.Regenerate()
    return {"hoja": hoja, "cajetin": cajetin.FamilyName, "aviso": aviso, "vp_planta": vp, "vp_leyenda": vl, "caja_hoja_mm": [round(v * 304.8) for v in (x0, y0, x1, y1)],
            "caja_planta_mm": [round(v * 304.8) for v in (vp.GetBoxOutline().MinimumPoint.X, vp.GetBoxOutline().MinimumPoint.Y,
                                                         vp.GetBoxOutline().MaximumPoint.X, vp.GetBoxOutline().MaximumPoint.Y)],
            "caja_leyenda_mm": [round(v * 304.8) for v in (vl.GetBoxOutline().MinimumPoint.X, vl.GetBoxOutline().MinimumPoint.Y,
                                                          vl.GetBoxOutline().MaximumPoint.X, vl.GetBoxOutline().MaximumPoint.Y)]}
