# -*- coding: utf-8 -*-
"""Leyenda de simbologia electrica del estudio en una vista de dibujo (IronPython).

El juego de referencia (convenciones-electricas.md, seccion 2) repite en cada
lamina de plantas una tabla «Leyenda Simbologia Electrica» con cuatro columnas:
SIMBOLO | DESCRIPCION | ALTURA | NOTA. Aqui se dibuja igual en una vista de
dibujo, con los mismos simbolos de las familias IE (se reutiliza su dibujo) y
las filas que el generador usa. Revit no deja crear vistas de leyenda por API;
una vista de dibujo se coloca en tantas hojas como haga falta... no: una vista
de dibujo solo va en UNA hoja, asi que se crea una por lamina.

    import ie_leyenda
    vista = ie_leyenda.crear(doc, DB, "IE Leyenda luminarias", filas=ie_leyenda.LUMINARIAS)
"""
import ie_familias

FT = 1.0 / 0.3048
ESCALA = 25                  # la tabla se dibuja a 1:25
MM = ESCALA / 1000.0         # 1 mm de papel en metros de modelo a esa escala

# (familia IE cuyo dibujo se reutiliza | None, DESCRIPCION, ALTURA, NOTA) tal como la leyenda del estudio
LUMINARIAS = [
    ("IE Luz de techo", "SALIDA LUZ DE TECHO", "", ""),
    ("IE Luz de pared", "SALIDA LUZ DE PARED", "", ""),
    ("IE Abanico con luz", "SALIDA ABANICO DE TECHO CON LUZ", "", ""),
    ("IE Interruptor", "SALIDA INTERRUPTOR SENCILLO (S)", "1.20m", "SNPT, EIC"),
    ("IE Interruptor", "SALIDA INTERRUPTOR DOBLE (S2)", "1.20m", "SNPT, EIC"),
    ("IE Panel", "PANEL DE DISTRIBUCION INDICADO EN UNIFILAR Y DIAGRAMAS", "", "SNPT, EIC"),
    (None, "TUBERIA EMPOTRADA EN LOSA DE TECHO \xd81/2\" PVC SDR26", "", "EIC"),
]
TOMACORRIENTES = [
    ("IE Tomacorriente 120V", "SALIDA TOMACORRIENTE DOBLE 120V", "0.30m", "SNPT, EIC"),
    ("IE Tomacorriente 240V", "SALIDA TOMACORRIENTE 240V", "0.30m", "SNPT, EIC"),
    ("IE Panel", "PANEL DE DISTRIBUCION INDICADO EN UNIFILAR Y DIAGRAMAS", "", "SNPT, EIC"),
    (None, "TUBERIA EMPOTRADA EN LOSA DE PISO \xd81/2\" PVC SDR26", "", "EIC"),
]

AIRES = [
    ("IE Evaporadora", "UNIDAD EVAPORADORA (INTERIOR), CAPACIDAD INDICADA", "2.20m", "SNPT, EIC"),
    ("IE Condensadora", "UNIDAD CONDENSADORA (EXTERIOR) SOBRE REPISA O BASE", "", "EIC"),
    ("IE Tomacorriente 240V", "SALIDA PARA UNIDAD A/A EXTERIOR, CAPACIDAD INDICADA", "2.5m", "SNPT, EIC"),
    ("IE Panel", "PANEL DE DISTRIBUCION INDICADO EN UNIFILAR Y DIAGRAMAS", "", "SNPT, EIC"),
    (None, "DUCTO DE REFRIGERACI\xd3N Y DRENAJE \xd82\" ENTRE UNIDADES", "", "EIC"),
]

COLUMNAS_MM = (22.0, 114.0, 16.0, 20.0)
RADIO_MM = 2.6
# hasta donde llega el dibujo de cada familia, en multiplos de su tamano s (ie_familias._dibujar)
ALCANCE = {"IE Evaporadora": 0.55, "IE Condensadora": 0.55, "IE Luz de techo": 1.8, "IE Abanico con luz": 1.0, "IE Luz de pared": 2.2, "IE Tomacorriente 120V": 1.7,
           "IE Tomacorriente 240V": 1.7, "IE Interruptor": 1.0, "IE Panel": 0.55}
FILA_MM = 7.0


class _Lienzo(object):
    """Hace de «documento de familia» para ie_familias._dibujar: cada curva
    simbolica se convierte en una linea de detalle trasladada y escalada."""

    def __init__(self, doc, DB, vista, cx, cy, escala):
        self.FamilyCreate = self
        self.doc, self.DB, self.vista = doc, DB, vista
        t = DB.Transform.Identity.ScaleBasisAndOrigin(escala)
        self.t = DB.Transform.CreateTranslation(DB.XYZ(cx * FT, cy * FT, 0)).Multiply(t)

    def NewSymbolicCurve(self, curva, plano):
        return self.doc.Create.NewDetailCurve(self.vista, curva.CreateTransformed(self.t))


def _linea(doc, DB, vista, x0, y0, x1, y1):
    doc.Create.NewDetailCurve(vista, DB.Line.CreateBound(DB.XYZ(x0 * FT, y0 * FT, 0), DB.XYZ(x1 * FT, y1 * FT, 0)))


def _texto(doc, DB, vista, x, y, texto, tipo, centrado=False):
    op = DB.TextNoteOptions(tipo.Id)
    op.HorizontalAlignment = DB.HorizontalTextAlignment.Center if centrado else DB.HorizontalTextAlignment.Left
    op.VerticalAlignment = DB.VerticalTextAlignment.Middle
    return DB.TextNote.Create(doc, vista.Id, DB.XYZ(x * FT, y * FT, 0), texto, op)


def crear(doc, DB, nombre, filas, tipo_texto, titulo="Leyenda Simbolog\xeda El\xe9ctrica"):
    """Crea (o rehace) la vista de dibujo `nombre` con la tabla. Dentro de una transaccion."""
    # Si ya existe, se reutiliza vaciandola: borrar la vista falla cuando esta
    # abierta o colocada en una hoja («ElementId cannot be deleted»).
    vista = None
    for v in list(DB.FilteredElementCollector(doc).OfClass(DB.ViewDrafting)):
        if v.Name == nombre:
            vista = v
            for e in list(DB.FilteredElementCollector(doc, v.Id).WhereElementIsNotElementType()):
                if isinstance(e, (DB.TextNote, DB.CurveElement)):
                    doc.Delete(e.Id)
            break
    if vista is None:
        vft = [t for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Drafting][0]
        vista = DB.ViewDrafting.Create(doc, vft.Id)
        vista.Name = nombre
    vista.Scale = ESCALA
    anchos = [c * MM for c in COLUMNAS_MM]
    total = sum(anchos)
    fila = FILA_MM * MM
    xs = [0.0]
    for a in anchos:
        xs.append(xs[-1] + a)
    y = 0.0
    # titulo y cabecera
    _texto(doc, DB, vista, total / 2, y + fila * 0.9, titulo, tipo_texto, centrado=True)
    _texto(doc, DB, vista, total / 2, y + fila * 0.35, "NO ESCALA", tipo_texto, centrado=True)
    cab = ("SIMBOLO", "DESCRIPCION", "ALTURA", "NOTA")
    filas_y = [y, y - fila]
    for i, c in enumerate(cab):
        _texto(doc, DB, vista, (xs[i] + xs[i + 1]) / 2, y - fila / 2, c, tipo_texto, centrado=True)
    y -= fila
    for fam, desc, alto, nota in filas:
        cy = y - fila / 2
        if fam:
            _, s = ie_familias.FAMILIAS[fam]
            # cada simbolo cabe en un circulo de 2.5 mm de radio en papel: se escala
            # por lo que alcanza su dibujo (luz de techo llega a 1.8 s, aplique a 2.2 s...)
            factor = RADIO_MM * MM / (s * ALCANCE.get(fam, 1.0))
            sx = xs[0] + 7 * MM
            ie_familias._dibujar(fam, DB, _Lienzo(doc, DB, vista, sx, cy, factor), None, s)
            if "(S2)" in desc or "(S)" in desc:
                _texto(doc, DB, vista, sx + 4 * MM, cy, "S2" if "(S2)" in desc else "S", tipo_texto)
        else:
            # tuberia: arco suave como en la leyenda del estudio
            a = DB.Arc.Create(DB.XYZ((xs[0] + 3 * MM) * FT, (cy - 1 * MM) * FT, 0), DB.XYZ((xs[1] - 3 * MM) * FT, (cy - 1 * MM) * FT, 0),
                              DB.XYZ((xs[0] + xs[1]) / 2 * FT, (cy + 1.5 * MM) * FT, 0))
            doc.Create.NewDetailCurve(vista, a)
        _texto(doc, DB, vista, xs[1] + 1.5 * MM, cy, desc, tipo_texto)
        _texto(doc, DB, vista, (xs[2] + xs[3]) / 2, cy, alto, tipo_texto, centrado=True)
        _texto(doc, DB, vista, (xs[3] + xs[4]) / 2, cy, nota, tipo_texto, centrado=True)
        y -= fila
        filas_y.append(y)
    # rejilla de la tabla
    for fy in filas_y:
        _linea(doc, DB, vista, xs[0], fy, xs[-1], fy)
    for x in xs:
        _linea(doc, DB, vista, x, filas_y[0], x, filas_y[-1])
    return vista
