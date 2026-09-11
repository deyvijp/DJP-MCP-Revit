# -*- coding: utf-8 -*-
"""Crea por codigo las familias que la version destino no tiene en disco.

En este equipo la biblioteca de Revit 2024 esta casi vacia (446 .rfa, sin puertas ni
ventanas) y un .rfa guardado en 2025 NO se puede cargar en 2024, igual que un .rvt.
Por eso las familias necesarias se generan desde las plantillas metricas de 2024
(C:\\ProgramData\\Autodesk\\RVT 2024\\Family Templates\\English\\Metric *.rft).

Cada funcion devuelve la ruta del .rfa creado. Convenciones:
  - Puertas y ventanas: hueco (vacio) que corta el muro + hoja/vidrio solido.
  - Pilares y vigas: sólido con parametro de instancia que ajusta largo o altura.
"""
import os

FT = 1.0 / 0.3048
TPL = r"C:\ProgramData\Autodesk\RVT 2024\Family Templates\English"


def _rect(DB, x0, z0, x1, z1, y=0.0):
    """Rectangulo en el plano XZ (normal Y) a la altura y."""
    p = [DB.XYZ(x0, y, z0), DB.XYZ(x1, y, z0), DB.XYZ(x1, y, z1), DB.XYZ(x0, y, z1)]
    arr = DB.CurveArray()
    for i in range(4):
        arr.Append(DB.Line.CreateBound(p[i], p[(i + 1) % 4]))
    aa = DB.CurveArrArray()
    aa.Append(arr)
    return aa


def _rect_xy(DB, x0, y0, x1, y1, z=0.0):
    """Rectangulo en el plano XY (normal Z)."""
    p = [DB.XYZ(x0, y0, z), DB.XYZ(x1, y0, z), DB.XYZ(x1, y1, z), DB.XYZ(x0, y1, z)]
    arr = DB.CurveArray()
    for i in range(4):
        arr.Append(DB.Line.CreateBound(p[i], p[(i + 1) % 4]))
    aa = DB.CurveArrArray()
    aa.Append(arr)
    return aa


def _guardar(fd, DB, ruta):
    so = DB.SaveAsOptions()
    so.OverwriteExistingFile = True
    d = os.path.dirname(ruta)
    if not os.path.isdir(d):
        os.makedirs(d)
    fd.SaveAs(ruta, so)
    fd.Close(False)
    return ruta


def puerta(app, DB, ruta, ancho, alto, hoja=True, corredera=False):
    """Puerta: vacio que corta el muro + hoja(s). Medidas en metros."""
    fd = app.NewFamilyDocument(os.path.join(TPL, "Metric Door.rft"))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        w = ancho * FT
        h = alto * FT
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisY, DB.XYZ.Zero))
        # hueco pasante (30 cm a cada lado cubre cualquier espesor de muro de la casa)
        v = fd.FamilyCreate.NewExtrusion(False, _rect(DB, -w / 2.0, 0.0, w / 2.0, h), sp, 1.0)
        v.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-1.0)
        if hoja:
            e = 0.045 * FT
            if corredera:
                # dos hojas de vidrio, una por mitad
                for k in (-1, 0):
                    s = fd.FamilyCreate.NewExtrusion(
                        True, _rect(DB, k * w / 2.0 + 0.01 * FT, 0.02 * FT, (k + 1) * w / 2.0 - 0.01 * FT, h - 0.02 * FT),
                        sp, e / 2.0)
                    s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-e / 2.0)
            else:
                s = fd.FamilyCreate.NewExtrusion(
                    True, _rect(DB, -w / 2.0 + 0.01 * FT, 0.0, w / 2.0 - 0.01 * FT, h - 0.01 * FT), sp, e / 2.0)
                s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-e / 2.0)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def ventana(app, DB, ruta, ancho, alto):
    """Ventana: vacio pasante + vidrio. El alfeizar lo pone la instancia."""
    fd = app.NewFamilyDocument(os.path.join(TPL, "Metric Window.rft"))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        w = ancho * FT
        h = alto * FT
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisY, DB.XYZ.Zero))
        v = fd.FamilyCreate.NewExtrusion(False, _rect(DB, -w / 2.0, 0.0, w / 2.0, h), sp, 1.0)
        v.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-1.0)
        # marco perimetral (4 tiras) y vidrio central
        m = 0.05 * FT
        e = 0.05 * FT
        for x0, z0, x1, z1 in ((-w / 2.0, 0.0, w / 2.0, m), (-w / 2.0, h - m, w / 2.0, h),
                               (-w / 2.0, m, -w / 2.0 + m, h - m), (w / 2.0 - m, m, w / 2.0, h - m)):
            s = fd.FamilyCreate.NewExtrusion(True, _rect(DB, x0, z0, x1, z1), sp, e / 2.0)
            s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-e / 2.0)
        g = fd.FamilyCreate.NewExtrusion(True, _rect(DB, -w / 2.0 + m, m, w / 2.0 - m, h - m), sp, 0.006 * FT)
        g.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-0.006 * FT)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def pilar(app, DB, ruta, ancho, fondo, altura):
    """Pilar estructural de altura FIJA (una familia por altura).

    Se intento una familia parametrica con un parametro de instancia asociado a
    EXTRUSION_END_PARAM: en Revit 2024 la asociacion no llega a crearse y todos los pilares
    salian con la altura por defecto. Con altura fija la geometria es exacta.
    """
    fd = app.NewFamilyDocument(os.path.join(TPL, "Metric Structural Column.rft"))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        a = ancho * FT / 2.0
        b = fondo * FT / 2.0
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
        s = fd.FamilyCreate.NewExtrusion(True, _rect_xy(DB, -a, -b, a, b), sp, altura * FT)
        s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(0.0)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def viga(app, DB, ruta, ancho, canto, largo):
    """Viga de longitud FIJA (una familia por longitud), centrada en el origen.

    El origen de la plantilla de armazon esta en el CENTRO del vano, asi que la extrusion
    va de -L/2 a +L/2; si se extruye de 0 a L la viga sobresale por un extremo.
    El canto cuelga por debajo de la linea de colocacion, como en el original.
    """
    fd = app.NewFamilyDocument(os.path.join(TPL, "Metric Structural Framing - Beams and Braces.rft"))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        a = ancho * FT / 2.0
        c = canto * FT
        L = largo * FT
        p = [DB.XYZ(0, -a, 0), DB.XYZ(0, a, 0), DB.XYZ(0, a, -c), DB.XYZ(0, -a, -c)]
        arr = DB.CurveArray()
        for i in range(4):
            arr.Append(DB.Line.CreateBound(p[i], p[(i + 1) % 4]))
        aa = DB.CurveArrArray()
        aa.Append(arr)
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisX, DB.XYZ.Zero))
        s = fd.FamilyCreate.NewExtrusion(True, aa, sp, L / 2.0)
        s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-L / 2.0)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def zapata(app, DB, ruta, ancho, largo, canto):
    """Zapata aislada o combinada: prisma bajo la cota 0 de la familia."""
    fd = app.NewFamilyDocument(os.path.join(TPL, "Metric Structural Foundation.rft"))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        a = ancho * FT / 2.0
        b = largo * FT / 2.0
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
        # el punto de insercion del original esta en la CARA SUPERIOR de la zapata:
        # se extruye hacia abajo (de -canto a 0), si no la zapata queda un canto alta
        s = fd.FamilyCreate.NewExtrusion(True, _rect_xy(DB, -a, -b, a, b), sp, 0.0)
        s.get_Parameter(DB.BuiltInParameter.EXTRUSION_START_PARAM).Set(-canto * FT)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def caja(app, DB, ruta, plantilla, dx, dy, dz):
    """Volumen simple (mobiliario, sanitarios, equipos) con la caja del original."""
    fd = app.NewFamilyDocument(os.path.join(TPL, plantilla))
    t = DB.Transaction(fd, "geometria")
    t.Start()
    try:
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
        s = fd.FamilyCreate.NewExtrusion(True, _rect_xy(DB, -dx * FT / 2.0, -dy * FT / 2.0,
                                                        dx * FT / 2.0, dy * FT / 2.0), sp, dz * FT)
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)


def cajetin(app, DB, ruta, ancho, alto):
    """Cajetin (cuadro de rotulacion) del tamano pedido, en metros. 0.9144 x 0.6096 = 36 x 24 pulgadas."""
    import os as _os
    fd = app.NewFamilyDocument(_os.path.join(TPL, "Titleblocks", "New Size metric.rft"))
    t = DB.Transaction(fd, "marco")
    t.Start()
    try:
        w = ancho * FT
        h = alto * FT
        v = list(DB.FilteredElementCollector(fd).OfClass(DB.View))
        vw = None
        for x in v:
            if x.ViewType == DB.ViewType.DraftingView or x.ViewType == DB.ViewType.FloorPlan:
                vw = x
                break
        if vw is None:
            vw = v[0]
        sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
        m = 0.02 * FT
        for x0, y0, x1, y1 in ((0, 0, w, 0), (w, 0, w, h), (w, h, 0, h), (0, h, 0, 0),
                               (m, m, w - m, m), (w - m, m, w - m, h - m), (w - m, h - m, m, h - m), (m, h - m, m, m)):
            fd.FamilyCreate.NewDetailCurve(vw, DB.Line.CreateBound(DB.XYZ(x0, y0, 0), DB.XYZ(x1, y1, 0)))
        t.Commit()
    except Exception:
        t.RollBack()
        try:
            fd.Close(False)
        except Exception:
            pass
        raise
    return _guardar(fd, DB, ruta)
