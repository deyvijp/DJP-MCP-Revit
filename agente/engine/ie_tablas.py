# -*- coding: utf-8 -*-
"""Cuadro de cargas, memoria y diagrama unifilar dibujados en Revit (IronPython).

El R-003 (Art. 1.4) exige en el juego: detalle de paneles, memoria de caida de
voltaje y de demanda maxima, y el diagrama unifilar. El juego de referencia del
estudio no los trae, asi que Pascore los calcula (ie_cargas, con los valores del
propio reglamento) y los dibuja como vistas de dibujo, que luego van a la lamina.

    import ie_tablas
    v1 = ie_tablas.cuadro(doc, DB, filas, demanda, tipo_texto)     # cuadro de cargas + memoria
    v2 = ie_tablas.unifilar(doc, DB, filas, demanda, tipo_texto)   # diagrama unifilar
"""
import math

FT = 1.0 / 0.3048
ESCALA = 25
MM = ESCALA / 1000.0
FILA_MM = 6.0
COLUMNAS = ((14.0, "CIRC."), (62.0, "DESCRIPCI\xd3N"), (14.0, "SALIDAS"), (18.0, "CARGA (W)"),
            (14.0, "AMP."), (16.0, "BREAKER"), (18.0, "CALIBRE"))


def _linea(doc, DB, vista, x0, y0, x1, y1):
    return doc.Create.NewDetailCurve(vista, DB.Line.CreateBound(DB.XYZ(x0 * FT, y0 * FT, 0), DB.XYZ(x1 * FT, y1 * FT, 0)))


def _texto(doc, DB, vista, x, y, texto, tipo, alineacion="iz"):
    op = DB.TextNoteOptions(tipo.Id)
    op.HorizontalAlignment = {"iz": DB.HorizontalTextAlignment.Left, "ce": DB.HorizontalTextAlignment.Center,
                              "de": DB.HorizontalTextAlignment.Right}[alineacion]
    op.VerticalAlignment = DB.VerticalTextAlignment.Middle
    return DB.TextNote.Create(doc, vista.Id, DB.XYZ(x * FT, y * FT, 0), texto, op)


def _vista(doc, DB, nombre):
    """Vista de dibujo vacia (se reutiliza si ya existe: borrarla falla si esta abierta)."""
    for v in list(DB.FilteredElementCollector(doc).OfClass(DB.ViewDrafting)):
        if v.Name == nombre:
            for e in list(DB.FilteredElementCollector(doc, v.Id).WhereElementIsNotElementType()):
                if isinstance(e, (DB.TextNote, DB.CurveElement)):
                    doc.Delete(e.Id)
            return v
    vft = [t for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Drafting][0]
    v = DB.ViewDrafting.Create(doc, vft.Id)
    v.Name = nombre
    v.Scale = ESCALA
    return v


def cuadro(doc, DB, filas, resumen, tipo_texto, panel="PA", nombre="IE Cuadro de cargas"):
    """Cuadro de cargas del panel + memoria de demanda maxima (R-003 4.3 y Tabla 4.7)."""
    vista = _vista(doc, DB, nombre)
    anchos = [c * MM for c, _ in COLUMNAS]
    xs = [0.0]
    for a in anchos:
        xs.append(xs[-1] + a)
    total = xs[-1]
    fila = FILA_MM * MM
    y = 0.0
    _texto(doc, DB, vista, total / 2, y + fila * 1.2, "CUADRO DE CARGAS — PANEL %s" % panel[-1], tipo_texto, "ce")
    _texto(doc, DB, vista, total / 2, y + fila * 0.5, "120/240 V, 1ø, 3 hilos", tipo_texto, "ce")
    ys = [y]
    for i, (_, cab) in enumerate(COLUMNAS):
        _texto(doc, DB, vista, (xs[i] + xs[i + 1]) / 2, y - fila / 2, cab, tipo_texto, "ce")
    y -= fila
    ys.append(y)
    for f in filas:
        cy = y - fila / 2
        celdas = ("%s-%02d" % (panel, f["circuito"]), f["descripcion"], str(f["salidas"]),
                  "{:,}".format(f["carga_w"]).replace(",", " "), "%.1f" % f["amperios"], f["breaker"], f["calibre"])
        for i, texto in enumerate(celdas):
            al = "iz" if i == 1 else "ce"
            x = xs[i] + 1.5 * MM if i == 1 else (xs[i] + xs[i + 1]) / 2
            _texto(doc, DB, vista, x, cy, texto, tipo_texto, al)
        y -= fila
        ys.append(y)
    # totales
    _texto(doc, DB, vista, xs[1] + 1.5 * MM, y - fila / 2, "CARGA INSTALADA", tipo_texto)
    _texto(doc, DB, vista, (xs[3] + xs[4]) / 2, y - fila / 2, "{:,}".format(resumen["suma_w"]).replace(",", " "), tipo_texto, "ce")
    y -= fila
    ys.append(y)
    for fy in ys:
        _linea(doc, DB, vista, xs[0], fy, total, fy)
    for x in xs:
        _linea(doc, DB, vista, x, ys[0], x, ys[-1])
    # memoria de demanda maxima, debajo
    y -= fila * 1.2
    memoria = [
        "MEMORIA DE DEMANDA M\xc1XIMA (R-003 art. 4.3 y Tabla 4.7)",
        "\xc1rea construida: %s m\xb2" % resumen["area_m2"],
        "Alumbrado general 30 W/m\xb2 (Tabla 4.2): %s W" % resumen["alumbrado_w"],
        "Utensilios peque\xf1os 1 500 W por circuito (art. 4.3.6): %s W" % resumen["utensilios_w"],
        "Tomacorrientes generales 150 VA por salida (art. 4.1.3): %s W" % resumen["tomas_w"],
        "Equipos de 240 V (estufa, calentador): %s W" % resumen["equipos_240_w"],
        "Suma: %s W → con factor de demanda 100 %% / 35 %% (Tabla 4.7): %s W" % (resumen["suma_w"], resumen["demanda_w"]),
        "Corriente a 240 V: %s A. %s" % (resumen["amperios"], resumen["nota"]),
        "Ca\xedda de tensi\xf3n admisible: 3 % alimentador + 3 % ramal, 5 % total (art. 3.1.4).",
    ]
    for linea in memoria:
        _texto(doc, DB, vista, 0.0, y, linea, tipo_texto)
        y -= fila * 0.8
    return vista


def unifilar(doc, DB, filas, resumen, tipo_texto, panel="PA", nombre="IE Diagrama unifilar"):
    """Unifilar como el del juego de referencia: acometida de la distribuidora,
    medidor, main breaker, barra y un ramal por circuito con su breaker y calibre."""
    vista = _vista(doc, DB, nombre)
    paso = 22.0 * MM
    ancho = max(len(filas), 6) * paso
    ytop, ybarra, yram = 46.0 * MM, 26.0 * MM, 18.0 * MM
    x0 = 0.0
    _texto(doc, DB, vista, ancho / 2, ytop + 8 * MM, "ALIMENTACI\xd3N PRINCIPAL EDENORTE", tipo_texto, "ce")
    # acometida -> medidor -> main
    _linea(doc, DB, vista, ancho / 2, ytop + 6 * MM, ancho / 2, ytop)
    for dx in (-2.5 * MM, 2.5 * MM):
        _linea(doc, DB, vista, ancho / 2 + dx, ytop + 2.0 * MM, ancho / 2, ytop + 6 * MM)
    for (dx, dy) in ((-4 * MM, 0), (4 * MM, 0)):
        pass
    r = 4.0 * MM
    c = DB.XYZ((ancho / 2) * FT, (ytop - r) * FT, 0)
    for a0 in (0.0, math.pi):
        doc.Create.NewDetailCurve(vista, DB.Arc.Create(c, r * FT, a0, a0 + math.pi, DB.XYZ.BasisX, DB.XYZ.BasisY))
    _texto(doc, DB, vista, ancho / 2, ytop - r, "M", tipo_texto, "ce")
    _texto(doc, DB, vista, ancho / 2 + r + 1.5 * MM, ytop - r, "MEDIDOR kWh", tipo_texto)
    _linea(doc, DB, vista, ancho / 2, ytop - 2 * r, ancho / 2, ybarra)
    _texto(doc, DB, vista, ancho / 2 + 2 * MM, (ytop - 2 * r + ybarra) / 2,
           "MAIN %d/2 AMP" % resumen["acometida_a"], tipo_texto)
    # barra
    _linea(doc, DB, vista, x0, ybarra, ancho, ybarra)
    _texto(doc, DB, vista, x0, ybarra + 2 * MM, "BARRA %d A — PANEL %s" % (resumen["acometida_a"], panel[-1]), tipo_texto)
    for i, f in enumerate(filas):
        x = x0 + paso * (i + 0.5)
        _linea(doc, DB, vista, x, ybarra, x, yram)
        _linea(doc, DB, vista, x - 1.2 * MM, yram - 1.2 * MM, x + 1.2 * MM, yram - 3.0 * MM)   # breaker
        _linea(doc, DB, vista, x, yram - 3.0 * MM, x, yram - (15.0 if i % 2 else 12.0) * MM)
        corto = {"Tomacorrientes generales": "Tomas", "Alumbrado": "Alumbrado",
                 "Lavadora / secadora (circuito propio, 4.2.2)": "Lavadora"}.get(f["descripcion"], f["descripcion"][:14])
        desfase = 3.2 * MM if i % 2 else 0.0        # se alternan para que no se pisen
        for k, texto in enumerate(("%s-%02d" % (panel, f["circuito"]), f["breaker"] + " A", f["calibre"], corto)):
            _texto(doc, DB, vista, x, yram - 4.5 * MM - k * 3.2 * MM - desfase, texto, tipo_texto, "ce")
    return vista
