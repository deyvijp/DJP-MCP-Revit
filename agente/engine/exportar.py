# -*- coding: utf-8 -*-
"""Exportar vistas y laminas a imagen sobre fondo blanco (IronPython, dentro de Revit).

Revit exporta con el color del lienzo: con el tema oscuro, todas las imagenes
salian con fondo oscuro (plantas, laminas, tablas). Aqui se pone el lienzo en
claro un instante, se exporta y se devuelve como estaba, pase lo que pase.

    import exportar
    ruta = exportar.vista_en_blanco(doc, DB, vista, r"C:\\...\\salida", pixeles=4000)
"""
from Autodesk.Revit.UI import UIThemeManager, UITheme


def vista_en_blanco(doc, DB, vista, ruta_sin_extension, pixeles=4000, linea_oculta=True):
    """Exporta la vista en PNG sobre blanco. Si la vista es una planta en Sombreado y
    linea_oculta=True, la pasa a Linea oculta dentro de una transaccion propia."""
    from System.Collections.Generic import List
    if linea_oculta and hasattr(vista, "DisplayStyle") and vista.DisplayStyle != DB.DisplayStyle.HLR \
            and vista.ViewType in (DB.ViewType.FloorPlan, DB.ViewType.CeilingPlan, DB.ViewType.Section,
                                   DB.ViewType.Elevation):
        t = DB.Transaction(doc, "Pascore: vista en linea oculta")
        t.Start()
        vista.DisplayStyle = DB.DisplayStyle.HLR
        t.Commit()
    antes = UIThemeManager.CurrentCanvasTheme
    try:
        UIThemeManager.CurrentCanvasTheme = UITheme.Light
        opts = DB.ImageExportOptions()
        opts.ExportRange = DB.ExportRange.SetOfViews
        opts.SetViewsAndSheets(List[DB.ElementId]([vista.Id]))
        opts.FilePath = ruta_sin_extension
        opts.HLRandWFViewsFileType = DB.ImageFileType.PNG
        opts.ShadowViewsFileType = DB.ImageFileType.PNG
        opts.ZoomType = DB.ZoomFitType.FitToPage
        opts.PixelSize = pixeles
        doc.ExportImage(opts)
    finally:
        UIThemeManager.CurrentCanvasTheme = antes
    return ruta_sin_extension


def guardar_json(ruta, datos):
    """JSON con acentos y enes desde IronPython. json.dumps con ensure_ascii (el
    defecto) falla en IronPython con 'unknown codec' ante BANO con enie; se escribe
    sin escapar y en UTF-8 con .NET."""
    import json
    from System.IO import File
    from System.Text import UTF8Encoding
    File.WriteAllText(ruta, json.dumps(datos, ensure_ascii=False), UTF8Encoding(False))
    return ruta


# Vistas que no son la planta principal de un nivel aunque sean plantas de planta.
NO_PRINCIPAL = ("conjunto", "detalle", "d-", "bano", "baño", "cocina", "techo", "cubierta", "losa",
                "estructura", "electric", "sanitari", "plomer")


def plano_principal(doc, DB, nivel):
    """La planta arquitectonica de un nivel para una lamina: cubre la casa entera (su
    recorte abarca al menos el 60 % de la huella), no es un detalle ni el conjunto,
    y entre las que quedan, la mas acotada ("dimensionada"). None si no hay."""
    try:
        import vistas3d
    except ImportError:
        vistas3d = None          # el paquete del cliente no lleva vistas3d: se elige sin filtro de area
    casa = (vistas3d._caja_casa(doc, DB, nivel) or vistas3d._caja_casa(doc, DB)) if vistas3d else None
    area_casa = None
    if casa is not None:
        area_casa = (casa[1][0] - casa[0][0]) * (casa[1][1] - casa[0][1])
    candidatas = []
    for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if v.IsTemplate or v.ViewType != DB.ViewType.FloorPlan or v.GenLevel is None or v.GenLevel.Id != nivel.Id:
            continue
        nombre = v.Name.lower()
        if any(p in nombre for p in NO_PRINCIPAL):
            continue
        if area_casa and v.CropBoxActive:
            cb = v.CropBox
            if (cb.Max.X - cb.Min.X) * (cb.Max.Y - cb.Min.Y) < 0.6 * area_casa:
                continue
        cotas = DB.FilteredElementCollector(doc, v.Id).OfCategory(DB.BuiltInCategory.OST_Dimensions) \
            .WhereElementIsNotElementType().GetElementCount()
        prefiere = 1 if ("dimension" in nombre or "arquitect" in nombre) else 0
        candidatas.append((prefiere, cotas, v))
    if not candidatas:
        return None
    candidatas.sort(key=lambda c: (c[0], c[1]), reverse=True)
    return candidatas[0][2]
