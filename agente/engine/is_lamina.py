# -*- coding: utf-8 -*-
"""Laminas sanitarias (IronPython). Nombres acordados con el usuario (2026-09-13):

  IS-01  AGUA POTABLE       las plantas «IS Agua potable <nivel>» de todos los niveles
  IS-02  AGUA RESIDUAL      las plantas «IS Agua residual <nivel>»
  IS-03  DESAGUE PLUVIAL    las plantas «IS Pluvial <nivel>»
  IS-04  DESAGUE DE TECHO   «IS Desagüe de techo»
  IS-05  ISOMETRICOS        «IS Isométrico AP» e «IS Isométrico AR»
  IS-06  ISOMETRICO PLUVIAL «IS Isométrico pluvial» (R-008 Art. 6 g: techo plano, mas de 150 m2)

    import is_lamina
    r = is_lamina.juego(doc, DB)     # despues de is_planta.proyecto

Plantas lado a lado a 1:50 con su titulo subrayado y la escala; a la derecha, de
arriba abajo, la leyenda del MOPC (R-008 Art. 127, Anexo 1 h / g), el cuadro de
aparatos y las notas con los materiales (Art. 128). El cajetin es el que ya usan
las hojas del proyecto (ie_lamina._cajetin).
"""
import ie_lamina
import is_planta
import is_tablas

FT = 1.0 / 0.3048
MM = 1.0 / 304.8

HOJAS = (
    ("ap", "IS-01", "AGUA POTABLE", is_planta.PREFIJO_AP),
    ("ar", "IS-02", "AGUA RESIDUAL", is_planta.PREFIJO_AR),
    ("pl", "IS-03", "DESAGUE PLUVIAL", is_planta.PREFIJO_PL),
)


def _vista(doc, DB, nombre):
    for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if not v.IsTemplate and v.Name == nombre:
            return v
    return None


def _lineas(DB, geo, fuera):
    for g in geo:
        if isinstance(g, DB.GeometryInstance):
            _lineas(DB, g.GetInstanceGeometry(), fuera)
        elif isinstance(g, DB.Line):
            fuera.append((g.GetEndPoint(0), g.GetEndPoint(1)))


def _marco(doc, DB, hoja, x0, y0, x1, y1):
    """Borde interior del cajetin (el marco dibujado dentro de la hoja): las lineas
    largas mas cercanas a los bordes. Si no se encuentran, 30 mm (lo que mide el
    marco de la oficina)."""
    tb = [e for e in DB.FilteredElementCollector(doc, hoja.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks)][0]
    lineas = []
    try:
        _lineas(DB, tb.get_Geometry(DB.Options()), lineas)
    except Exception:
        pass
    e = 2 * MM
    hor = [a.Y for a, b in lineas if abs(a.Y - b.Y) < 1e-6 and abs(a.X - b.X) > 0.4 * (x1 - x0)]
    ver = [a.X for a, b in lineas if abs(a.X - b.X) < 1e-6 and abs(a.Y - b.Y) > 0.4 * (y1 - y0)]
    arriba = [y for y in hor if y < y1 - e and y > (y0 + y1) / 2]
    abajo = [y for y in hor if y > y0 + e and y < (y0 + y1) / 2]
    izq = [x for x in ver if x > x0 + e and x < (x0 + x1) / 2]
    return (min(izq) if izq else x0 + 30 * MM, max(abajo) if abajo else y0 + 30 * MM,
            max(arriba) if arriba else y1 - 30 * MM)


def _titulo(doc, DB, hoja, vp, texto, escala, tipo_titulo, tipo_texto, escala_texto=None):
    """Titulo del estudio centrado bajo la planta: 5 mm, doble subrayado y la escala."""
    caja = vp.GetBoxOutline()
    cx = (caja.MinimumPoint.X + caja.MaximumPoint.X) / 2.0
    ty = caja.MinimumPoint.Y - 6 * MM
    op = DB.TextNoteOptions(tipo_titulo.Id)
    op.HorizontalAlignment = DB.HorizontalTextAlignment.Center
    nota = DB.TextNote.Create(doc, hoja.Id, DB.XYZ(cx, ty, 0), texto, op)
    doc.Regenerate()
    largo = max(nota.Width * 1.02, 80 * MM)
    for dy in (7.6, 8.4):
        doc.Create.NewDetailCurve(hoja, DB.Line.CreateBound(DB.XYZ(cx - largo / 2, ty - dy * MM, 0),
                                                            DB.XYZ(cx + largo / 2, ty - dy * MM, 0)))
    op = DB.TextNoteOptions(tipo_texto.Id)
    op.HorizontalAlignment = DB.HorizontalTextAlignment.Center
    DB.TextNote.Create(doc, hoja.Id, DB.XYZ(cx, ty - 10 * MM, 0), escala_texto or "ESC. 1:%d" % escala, op)


def _montar(doc, DB, numero, titulo_hoja, vistas, tablas, tipo_titulo, tipo_texto):
    """Hoja con las plantas `vistas` [(vista, titulo)] y las `tablas` (vistas de dibujo)."""
    hoja, cajetin, aviso = ie_lamina._hoja(doc, DB, numero, titulo_hoja)
    doc.Regenerate()
    x0, y0, x1, y1, margen, franja = ie_lamina._zona(doc, DB, hoja)
    mx0, my0, my1 = _marco(doc, DB, hoja, x0, y0, x1, y1)
    ux0, ux1, uy0, uy1 = mx0 + margen, franja - margen, my0 + margen, my1 - margen
    avisos = [aviso] if aviso else []
    y = uy1
    ancho = 0.0
    for v in tablas:
        vp = DB.Viewport.Create(doc, hoja.Id, v.Id, DB.XYZ(0, 0, 0))
        vp.ChangeTypeId(ie_lamina._tipo_ventana_sin_titulo(doc, DB, vp).Id)
        doc.Regenerate()
        c = vp.GetBoxOutline()
        w = c.MaximumPoint.X - c.MinimumPoint.X
        ie_lamina._colocar(doc, DB, vp, ux1 - w, y, "iz", "ar")
        doc.Regenerate()
        y = vp.GetBoxOutline().MinimumPoint.Y - 8 * MM
        ancho = max(ancho, w)
    if y < uy0:
        avisos.append("las tablas no caben en la columna derecha de " + numero)
    col = ux1 - ancho - margen
    n = len(vistas)
    hueco = (col - ux0) / max(n, 1)
    for i, (v, titulo) in enumerate(vistas):
        vp = DB.Viewport.Create(doc, hoja.Id, v.Id, DB.XYZ(0, 0, 0))
        vp.ChangeTypeId(ie_lamina._tipo_ventana_sin_titulo(doc, DB, vp).Id)
        doc.Regenerate()
        ie_lamina._centrar(doc, DB, vp, ux0 + hueco * (i + 0.5), 0)
        doc.Regenerate()
        c = vp.GetBoxOutline()
        ie_lamina._colocar(doc, DB, vp, c.MinimumPoint.X, uy1 - 4 * MM, "iz", "ar")
        doc.Regenerate()
        c = vp.GetBoxOutline()
        if c.MaximumPoint.X - c.MinimumPoint.X > hueco + 1 * MM:
            avisos.append("%s mide %.0f mm y su hueco en %s %.0f mm" % (
                v.Name, (c.MaximumPoint.X - c.MinimumPoint.X) * 304.8, numero, hueco * 304.8))
        if c.MinimumPoint.Y - 17 * MM < my0:                 # titulo + escala: 17 mm hasta el marco
            avisos.append("%s deja %.0f mm a su titulo en %s (hacen falta 17)" % (
                v.Name, (c.MinimumPoint.Y - my0) * 304.8, numero))
        _titulo(doc, DB, hoja, vp, titulo, v.Scale, tipo_titulo, tipo_texto)
    doc.Regenerate()
    r = {"hoja": numero, "nombre": titulo_hoja, "cajetin": cajetin.FamilyName, "plantas": n}
    if avisos:
        r["avisos"] = avisos
    return r


def _montar_isometricas(doc, DB, numero, titulo_hoja, vistas, tipo_titulo, tipo_texto):
    """Isometricas en filas de izquierda a derecha, cada una con su titulo y «NO ESC.»."""
    hoja, cajetin, aviso = ie_lamina._hoja(doc, DB, numero, titulo_hoja)
    doc.Regenerate()
    x0, y0, x1, y1, margen, franja = ie_lamina._zona(doc, DB, hoja)
    mx0, my0, my1 = _marco(doc, DB, hoja, x0, y0, x1, y1)
    ux0, ux1, uy0, uy1 = mx0 + margen, franja - margen, my0 + margen, my1 - margen
    avisos = [aviso] if aviso else []
    x, y, alto_fila = ux0, uy1 - 4 * MM, 0.0
    for v, titulo in vistas:
        vp = DB.Viewport.Create(doc, hoja.Id, v.Id, DB.XYZ(0, 0, 0))
        vp.ChangeTypeId(ie_lamina._tipo_ventana_sin_titulo(doc, DB, vp).Id)
        doc.Regenerate()
        c = vp.GetBoxOutline()
        w, h = c.MaximumPoint.X - c.MinimumPoint.X, c.MaximumPoint.Y - c.MinimumPoint.Y
        if x + w > ux1 and x > ux0:                  # fila nueva
            x, y, alto_fila = ux0, y - alto_fila - 26 * MM, 0.0
        ie_lamina._colocar(doc, DB, vp, x, y, "iz", "ar")
        doc.Regenerate()
        _titulo(doc, DB, hoja, vp, titulo, v.Scale, tipo_titulo, tipo_texto, "NO ESC.")
        if y - h - 17 * MM < my0 or x + w > ux1:
            avisos.append("%s no cabe entera en %s" % (v.Name, numero))
        x += w + 12 * MM
        alto_fila = max(alto_fila, h)
    doc.Regenerate()
    r = {"hoja": numero, "nombre": titulo_hoja, "cajetin": cajetin.FamilyName, "isometricas": len(vistas)}
    if avisos:
        r["avisos"] = avisos
    return r


def juego(doc, DB, salida=is_planta.SALIDA):
    """Monta IS-01..IS-04 con las plantas que haya. Una transaccion."""
    mod = is_planta._modelo(doc, DB, salida)
    clases = set(a["clase"] for p in mod["pisos"] for a in p["aparatos"])
    t = DB.Transaction(doc, "Pascore: laminas sanitarias")
    t.Start()
    try:
        estilos = dict((n, is_planta._estilo(doc, DB, n)) for n in is_planta.ESTILOS)
        tt = is_planta._tipo_texto(doc, DB, "IS Texto")
        tit = is_planta._tipo_texto(doc, DB, "IS Titulo 5mm")
        res = {}
        for clave, numero, nombre, prefijo in HOJAS:
            vistas = []
            for p in mod["pisos"]:
                n = p["nivel"].Name
                v = _vista(doc, DB, prefijo + n)
                if v is not None:
                    vistas.append((v, is_planta.TITULO[clave] % is_planta._ordinal(n)))
            if not vistas:
                res[numero] = {"aviso": "no hay plantas " + prefijo.strip() + ": genera antes is_planta.proyecto"}
                continue
            if clave == "ap":
                filas = is_tablas.SUMINISTRO + is_tablas.filas_aparatos(clases)
                tablas = [is_tablas.leyenda(doc, DB, tt, filas, "IS Leyenda " + numero, estilos),
                          is_tablas.aparatos(doc, DB, tt, "IS Aparatos " + numero, clases, True,
                                             is_tablas.NOTAS_SUMINISTRO)]
            elif clave == "ar":
                filas = is_tablas.DRENAJE + is_tablas.filas_aparatos(clases)
                tablas = [is_tablas.leyenda(doc, DB, tt, filas, "IS Leyenda " + numero, estilos),
                          is_tablas.aparatos(doc, DB, tt, "IS Aparatos " + numero, clases, False,
                                             is_tablas.NOTAS_DRENAJE)]
            else:
                tablas = [is_tablas.leyenda(doc, DB, tt, is_tablas.PLUVIAL, "IS Leyenda " + numero, estilos),
                          is_tablas.notas(doc, DB, tt, "IS Notas " + numero, is_tablas.NOTAS_PLUVIAL)]
            res[numero] = _montar(doc, DB, numero, nombre, vistas, tablas, tit, tt)
        v = _vista(doc, DB, is_planta.VISTA_TECHO)
        techo = mod["techo"]
        if v is not None and techo:
            import is_reglas
            b = techo["bajantes"]
            tope = dict(is_reglas.BAJANTE_PLUVIAL_M2).get(b[0]["diametro"])
            notas = ["1- PENDIENTE DEL TECHO 1% HACIA LOS BAJANTES PLUVIALES (R-008 ANEXO 1 g).",
                     "2- \xc1REA DE TECHO %.1f m2: %d BAJANTES DE \xd8%s, %.1f m2 CADA UNO (M\xc1X. %d m2 A 100 mm/h, "
                     "R-008 TABLA 15)." % (techo["area_m2"], len(b), b[0]["diametro"], b[0]["area_m2"], tope),
                     "3- LOS BAJANTES DESCARGAN AL DRENAJE PLUVIAL, NUNCA AL SANITARIO (ART. 105).",
                     "4- REJILLAS CON \xc1REA EFECTIVA DE 1.5 VECES LA DEL BAJANTE COMO M\xcdNIMO (ART. 112)."]
            if techo["pretiles"]["muros"]:
                notas.append("5- TECHO CON PRETIL DE %.2f m: EL AGUA CORRE AL PIE DEL PRETIL HASTA LAS REJILLAS DE LOS "
                             "BAJANTES; NO DESCARGA POR LOS BORDES." % techo["pretiles"]["altura_m"])
            tablas = [is_tablas.leyenda(doc, DB, tt, is_tablas.TECHO, "IS Leyenda IS-04", estilos),
                      is_tablas.notas(doc, DB, tt, "IS Notas IS-04", notas)]
            res["IS-04"] = _montar(doc, DB, "IS-04", "DESAGUE DE TECHO", [(v, is_planta.TITULO["techo"])],
                                   tablas, tit, tt)
        for numero, nombre, claves in (("IS-05", "ISOMETRICOS", ("iso_ap", "iso_ar")),
                                       ("IS-06", "ISOMETRICO PLUVIAL", ("iso_pl",))):
            isos = []
            for clave in claves:
                for x in DB.FilteredElementCollector(doc).OfClass(DB.ViewDrafting):
                    if x.Name == is_planta.ISO[clave]:
                        isos.append((x, is_planta.TITULO[clave]))
            if isos:
                res[numero] = _montar_isometricas(doc, DB, numero, nombre, isos, tit, tt)
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    return res
