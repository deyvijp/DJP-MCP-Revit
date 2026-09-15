# -*- coding: utf-8 -*-
"""Leyenda, cuadro de aparatos y notas de las laminas sanitarias (IronPython).

La leyenda sigue la del MOPC (R-008 Art. 127 y Anexo 1 h): tabla «LEYENDA» con
SIMBOLOGIA | ABREVIATURA | NOMBRE, y en el techo la del Anexo 1 g (BP, LT, LH,
direccion de la pendiente, Ø). El R-008 Art. 128 pide ademas una tabla de
especificaciones de materiales: va como notas bajo el cuadro «INFORMACION DE
APARATOS SANITARIOS» del juego del estudio. Materiales: agua fria PVC SCH-40 y
caliente CPVC (notas de Casa Samuel), drenaje y ventilacion PVC SDR-41 (R-008 Art.
129 e), pluvial PVC SDR-41 (Tabla 12).
"""
import math

import ie_tablas
import is_familias
import is_reglas

FT = 1.0 / 0.3048
ESCALA = 25
MM = ESCALA / 1000.0
FILA_MM = 6.5

# (dibujo, abreviatura, nombre). dibujo: ("estilo", estilo IS) | ("simbolo", familia IS)
# | ("texto", texto) | ("flecha",)
SUMINISTRO = [
    (("estilo", "IS Agua fria"), "A.F.", "TUBER\xcdA DE AGUA FR\xcdA (PVC SCH-40)"),
    (("estilo", "IS Agua caliente"), "A.C.", "TUBER\xcdA DE AGUA CALIENTE (CPVC)"),
    (("simbolo", "IS Columna AF"), "C.A.F.", "COLUMNA AGUA FR\xcdA"),
    (("simbolo", "IS Columna AF"), "C.A.C.", "COLUMNA AGUA CALIENTE"),
    (("simbolo", "IS Valvula"), "VP", "V\xc1LVULA DE PASO"),
    (("simbolo", "IS Calentador"), "C.E.", "CALENTADOR EL\xc9CTRICO"),
    (("simbolo", "IS Salida"), "", "SALIDA AGUA FR\xcdA Y CALIENTE"),
    (("texto", "\xd8"), "\xd8", "DI\xc1METRO DE TUBER\xcdA"),
]
DRENAJE = [
    (("estilo", "IS Agua residual"), "T.A.", "TUBER\xcdA DE ARRASTRE (PVC SDR-41)"),
    (("simbolo", "IS Bajante AR"), "B.D.", "BAJANTE DE DESCARGA"),
    (("simbolo", "IS Ventilacion"), "C.V.", "COLUMNA DE VENTILACI\xd3N"),
    (("simbolo", "IS Registro"), "C.I.", "CAJA DE INSPECCI\xd3N"),
    (("simbolo", "IS Desague de piso"), "DP", "DESAG\xdcE DE PISO"),
    (("simbolo", "IS Trampa de grasa"), "T.G.", "TRAMPA DE GRASA"),
    (("flecha",), "S", "PENDIENTE EN %"),
    (("texto", "\xd8"), "\xd8", "DI\xc1METRO DE TUBER\xcdA"),
]
PLUVIAL = [
    (("estilo", "IS Pluvial"), "T.A.", "TUBER\xcdA DE DRENAJE PLUVIAL (PVC SDR-41)"),
    (("simbolo", "IS Bajante pluvial"), "B.P.", "BAJANTE PLUVIAL"),
    (("simbolo", "IS Registro"), "C.I.", "CAJA DE INSPECCI\xd3N"),
    (("flecha",), "S", "PENDIENTE EN %"),
    (("texto", "\xd8"), "\xd8", "DI\xc1METRO DE TUBER\xcdA"),
]
TECHO = [
    (("simbolo", "IS Bajante pluvial"), "BP", "BAJANTE PLUVIAL"),
    (("estilo", "IS Techo"), "LT", "LIMATESA"),
    (("estilo", "IS Techo"), "LH", "LIMAHOYA"),
    (("flecha",), "", "DIRECCI\xd3N DE LA PENDIENTE"),
    (("texto", "\xd8"), "\xd8", "DI\xc1METRO DE TUBER\xcdA"),
]

NOTAS_SUMINISTRO = [
    "1- PARA LA UBICACI\xd3N DE LOS APARATOS SANITARIOS VER PLANOS ARQUITECT\xd3NICOS.",
    "2- SALVO SE INDIQUE LO CONTRARIO LA ALIMENTACI\xd3N DE LOS APARATOS SER\xc1 EN \xd81/2\".",
    "3- AGUA FR\xcdA EN PVC SCH-40; AGUA CALIENTE EN CPVC.",
    "4- LAS L\xcdNEAS DE AGUA POTABLE IR\xc1N POR ENCIMA DE LAS DE AGUA RESIDUAL.",
    "5- UBICACI\xd3N DE LA CISTERNA Y EQUIPO DE BOMBEO: VER PLANTA DE CONJUNTO Y DETALLES.",
]
NOTAS_DRENAJE = [
    "1- PARA LA UBICACI\xd3N DE LOS APARATOS SANITARIOS VER PLANOS ARQUITECT\xd3NICOS.",
    "2- DRENAJE Y VENTILACI\xd3N EN PVC SDR-41 (R-008 ART. 129 e).",
    "3- PENDIENTE DE LAS TUBER\xcdAS 2% SALVO SE INDIQUE LO CONTRARIO.",
    "4- CAJAS DE INSPECCI\xd3N EN CADA EMPALME Y CAMBIO DE DIRECCI\xd3N, A NO M\xc1S DE 15 m ENTRE S\xcd Y "
    "ANTES DE LA ACOMETIDA (R-008 ART. 133); M\xcdNIMO 0.50 x 0.50 m (ART. 134).",
    "5- TRAMPA DE GRASA M\xcdNIMO 1.00 x 0.80 x 1.00 m, A NO M\xc1S DE 5 m DEL FREGADERO (ART. 135).",
    "6- LAS VENTILACIONES REMATAR\xc1N 35 cm SOBRE EL TECHO (R-008 ART. 130 e).",
]
NOTAS_PLUVIAL = [
    "1- EL DRENAJE PLUVIAL NO SE CONECTAR\xc1 AL SANITARIO (R-008 ART. 105).",
    "2- TUBER\xcdA PLUVIAL EN PVC SDR-41 (R-008 TABLA 12); DI\xc1METRO M\xcdNIMO 3\" (ART. 119).",
    "3- BAJANTES Y COLECTORES DIMENSIONADOS CON 100 mm/h (R-008 TABLAS 15 Y 16).",
    "4- PENDIENTE DEL COLECTOR 2% SALVO SE INDIQUE LO CONTRARIO.",
]


def _partir(nota, ancho=72):
    """Nota en lineas de `ancho` caracteres como maximo; las siguientes con sangria."""
    palabras, lineas, actual = nota.split(" "), [], ""
    for p in palabras:
        if actual and len(actual) + 1 + len(p) > ancho:
            lineas.append(actual)
            actual = "   " + p
        else:
            actual = (actual + " " + p) if actual else p
    if actual:
        lineas.append(actual)
    return lineas


def _notas(doc, DB, vista, tipo_texto, y, lineas, fila, titulo="NOTAS:"):
    ie_tablas._texto(doc, DB, vista, 0.0, y, titulo, tipo_texto)
    for n in lineas:
        for l in _partir(n):
            y -= fila * 0.85
            ie_tablas._texto(doc, DB, vista, 0.0, y, l, tipo_texto)
    return y


class _Lienzo(object):
    """Hace de documento de familia para is_familias._dibujar dentro de una vista de dibujo."""

    def __init__(self, doc, DB, vista, cx, cy, escala):
        self.FamilyCreate = self
        self.doc, self.vista = doc, vista
        t = DB.Transform.Identity.ScaleBasisAndOrigin(escala)
        self.t = DB.Transform.CreateTranslation(DB.XYZ(cx * FT, cy * FT, 0)).Multiply(t)

    def NewDetailCurve(self, vista, curva):
        return self.doc.Create.NewDetailCurve(self.vista, curva.CreateTransformed(self.t))


def _linea(doc, DB, vista, x0, y0, x1, y1, estilo=None):
    c = ie_tablas._linea(doc, DB, vista, x0, y0, x1, y1)
    if estilo is not None:
        c.LineStyle = estilo
    return c


def _flecha(doc, DB, vista, cx, cy, largo):
    _linea(doc, DB, vista, cx - largo / 2, cy, cx + largo / 2, cy)
    for s in (1, -1):
        _linea(doc, DB, vista, cx - largo / 2, cy, cx - largo / 2 + largo * 0.25, cy + s * largo * 0.12)


def leyenda(doc, DB, tipo_texto, filas, nombre, estilos=None, titulo="LEYENDA"):
    """Tabla «LEYENDA | SIMBOLOGIA | ABREVIATURA | NOMBRE» (R-008 Anexo 1 h)."""
    vista = ie_tablas._vista(doc, DB, nombre)
    vista.Scale = ESCALA
    anchos = (20 * MM, 22 * MM, 84 * MM)
    xs = [0.0]
    for w in anchos:
        xs.append(xs[-1] + w)
    fila = FILA_MM * MM
    y = 0.0
    ie_tablas._texto(doc, DB, vista, xs[-1] / 2, y - fila * 0.6, titulo, tipo_texto, "ce")
    y -= fila * 1.2
    ys = [0.0, y]
    for i, c in enumerate(("SIMBOLOG\xcdA", "ABREVIATURA", "NOMBRE")):
        ie_tablas._texto(doc, DB, vista, (xs[i] + xs[i + 1]) / 2, y - fila / 2, c, tipo_texto, "ce")
    y -= fila
    ys.append(y)
    for dibujo, abrev, texto in filas:
        cy = y - fila / 2
        cx = (xs[0] + xs[1]) / 2
        if dibujo[0] == "estilo":
            _linea(doc, DB, vista, cx - 9 * MM, cy, cx + 9 * MM, cy, (estilos or {}).get(dibujo[1]))
        elif dibujo[0] == "simbolo":
            s = is_familias.FAMILIAS[dibujo[1]]
            tam = 2.6 * MM if dibujo[1] not in ("IS Registro", "IS Trampa de grasa") else 4.0 * MM
            is_familias._dibujar(dibujo[1], DB, _Lienzo(doc, DB, vista, cx, cy, tam / max(s, 0.03)), None, s)
            if dibujo[1] == "IS Registro":
                ie_tablas._texto(doc, DB, vista, cx, cy, "CI", tipo_texto, "ce")
        elif dibujo[0] == "flecha":
            _flecha(doc, DB, vista, cx, cy, 14 * MM)
        else:
            ie_tablas._texto(doc, DB, vista, cx, cy, dibujo[1], tipo_texto, "ce")
        ie_tablas._texto(doc, DB, vista, (xs[1] + xs[2]) / 2, cy, abrev, tipo_texto, "ce")
        ie_tablas._texto(doc, DB, vista, xs[2] + 1.5 * MM, cy, texto, tipo_texto)
        y -= fila
        ys.append(y)
    for fy in ys:
        _linea(doc, DB, vista, 0, fy, xs[-1], fy)
    _linea(doc, DB, vista, 0, ys[0], 0, ys[-1])
    _linea(doc, DB, vista, xs[-1], ys[0], xs[-1], ys[-1])
    for x in xs[1:-1]:
        _linea(doc, DB, vista, x, ys[1], x, ys[-1])
    return vista


def filas_aparatos(clases):
    """Filas de siglas de los aparatos que hay en el proyecto (se suman a la leyenda)."""
    orden = ("inodoro", "lavamanos", "ducha", "banera", "fregadero", "lavadero", "lavadora")
    return [(("texto", is_reglas.SIGLA[c]), is_reglas.SIGLA[c], is_reglas.NOMBRE[c]) for c in orden if c in clases]


def aparatos(doc, DB, tipo_texto, nombre, clases, suministro=True, notas=None):
    """Cuadro «INFORMACION DE APARATOS SANITARIOS» con los diametros de is_reglas
    (agua en suministro; trampa y drenaje en drenaje) y las notas debajo."""
    vista = ie_tablas._vista(doc, DB, nombre)
    vista.Scale = ESCALA
    if suministro:
        cols = ((14, ""), (46, "APARATO"), (22, "AGUA FR\xcdA"), (26, "AGUA CALIENTE"))
        claves = ("af", "ac")
    else:
        cols = ((14, ""), (46, "APARATO"), (22, "TRAMPA"), (26, "DRENAJE"))
        claves = ("trampa", "ar")
    xs = [0.0]
    for w, _ in cols:
        xs.append(xs[-1] + w * MM)
    fila = FILA_MM * MM
    y = 0.0
    ys = []
    lista = [c for c in ("inodoro", "lavamanos", "ducha", "banera", "fregadero", "lavadero", "lavadora")
             if c in clases]
    if not suministro:
        lista.append("desague_piso")
    if lista:
        ie_tablas._texto(doc, DB, vista, xs[-1] / 2, y - fila * 0.6, "INFORMACI\xd3N DE APARATOS SANITARIOS",
                         tipo_texto, "ce")
        y -= fila * 1.2
        ys = [0.0, y]
        for i, (_, c) in enumerate(cols):
            ie_tablas._texto(doc, DB, vista, (xs[i] + xs[i + 1]) / 2, y - fila / 2, c, tipo_texto, "ce")
        y -= fila
        ys.append(y)
        for c in lista:
            f = is_reglas.ficha(c)
            cy = y - fila / 2
            valores = [is_reglas.SIGLA[c], is_reglas.NOMBRE[c]] + \
                      [("\xd8" + f[k]) if f.get(k) and f[k] != "INT." else (f.get(k) or "-") for k in claves]
            for i, val in enumerate(valores):
                if i == 1:
                    ie_tablas._texto(doc, DB, vista, xs[i] + 1.5 * MM, cy, val, tipo_texto)
                else:
                    ie_tablas._texto(doc, DB, vista, (xs[i] + xs[i + 1]) / 2, cy, val, tipo_texto, "ce")
            y -= fila
            ys.append(y)
        for fy in ys:
            _linea(doc, DB, vista, 0, fy, xs[-1], fy)
        _linea(doc, DB, vista, 0, ys[0], 0, ys[-1])
        _linea(doc, DB, vista, xs[-1], ys[0], xs[-1], ys[-1])
        for x in xs[1:-1]:
            _linea(doc, DB, vista, x, ys[1], x, ys[-1])
    if notas:
        _notas(doc, DB, vista, tipo_texto, y - fila, notas, fila)
    return vista


def notas(doc, DB, tipo_texto, nombre, lineas, titulo="NOTAS:"):
    """Solo notas (lamina del techo)."""
    vista = ie_tablas._vista(doc, DB, nombre)
    vista.Scale = ESCALA
    _notas(doc, DB, vista, tipo_texto, 0.0, lineas, FILA_MM * MM, titulo)
    return vista
