# -*- coding: utf-8 -*-
"""Materiales de presentacion (IronPython, dentro de Revit).

Un modelo de trabajo suele tener muros y suelos "por defecto" sin material:
en Realista todo sale gris. Aqui se crean tres materiales de presentacion
del estudio (con color y apariencia, para que Realista los pinte) y se
asignan a los tipos de muro, suelo y techo que no tienen material propio.
Todo dentro de una transaccion del que llama; se deshace con Ctrl+Z.

    import vestir
    hecho = vestir.presentacion(doc, DB)      # {"materiales": [...], "tipos": n}
"""
PALETA = {
    # nombre: (R, G, B)
    "Pascore Pintura blanco calido": (238, 237, 233),
    "Pascore Madera clara": (190, 158, 118),
    "Pascore Techo blanco": (247, 247, 245),
}
POR_CATEGORIA = {
    "OST_Walls": "Pascore Pintura blanco calido",
    "OST_Floors": "Pascore Madera clara",
    "OST_Ceilings": "Pascore Techo blanco",
}


def _material(doc, DB, nombre, rgb):
    for m in DB.FilteredElementCollector(doc).OfClass(DB.Material):
        if m.Name == nombre:
            return m
    mid = DB.Material.Create(doc, nombre)
    m = doc.GetElement(mid)
    color = DB.Color(*rgb)
    m.Color = color
    m.UseRenderAppearanceForShading = False
    # Apariencia para Realista: se duplica un aspecto existente y se le pone el color.
    try:
        # Base generica (con generic_diffuse) y sin textura conectada: si se copia
        # una con textura o de otro tipo (madera, ceramica), el color nuevo se
        # ignora en Realista y todo sale del mismo tono.
        base = None
        for a in DB.FilteredElementCollector(doc).OfClass(DB.AppearanceAssetElement):
            try:
                p = a.GetRenderingAsset().FindByName("generic_diffuse")
                if p is not None and p.NumberOfConnectedProperties == 0:
                    base = a
                    break
            except Exception:
                pass
        if base is not None:
            nuevo = base.Duplicate(nombre + " aspecto")
            m.AppearanceAssetId = nuevo.Id
            scope = DB.Visual.AppearanceAssetEditScope(doc)
            asset = scope.Start(nuevo.Id)
            prop = asset.FindByName("generic_diffuse")
            if prop is not None:
                prop.SetValueAsColor(color)
            scope.Commit(True)
    except Exception:
        pass
    return m


def _sin_material(estructura, DB):
    for capa in estructura.GetLayers():
        if capa.MaterialId != DB.ElementId.InvalidElementId:
            return False
    return True


def presentacion(doc, DB, solo_sin_material=True):
    """Asigna los materiales de presentacion. Devuelve lo hecho."""
    mats = {n: _material(doc, DB, n, rgb) for n, rgb in PALETA.items()}
    tipos = 0
    clases = {"OST_Walls": DB.WallType, "OST_Floors": DB.FloorType, "OST_Ceilings": DB.CeilingType}
    for cat, nombre in POR_CATEGORIA.items():
        clase = clases[cat]
        for t in DB.FilteredElementCollector(doc).OfClass(clase):
            try:
                estr = t.GetCompoundStructure()
                if estr is None:
                    continue
                if solo_sin_material and not _sin_material(estr, DB):
                    continue
                capas = estr.GetLayers()
                for i in range(capas.Count):
                    estr.SetMaterialId(i, mats[nombre].Id)
                t.SetCompoundStructure(estr)
                tipos += 1
            except Exception:
                pass
    return {"materiales": list(PALETA.keys()), "tipos": tipos}
