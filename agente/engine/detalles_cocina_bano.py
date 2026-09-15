# -*- coding: utf-8 -*-
"""Detalles ampliados de cocina y banos: llamada 1:25, cotas entre caras de muro y notas de material.

Se ejecuta dentro de Revit. Las cotas se apoyan en las CARAS de los muros obtenidas de la
geometria con ComputeReferences: es la unica forma fiable de acotar por codigo, porque la
linea de localizacion de un muro no sirve como referencia de cota.
"""
M = 0.3048
FT = 1.0 / M


def _caras(d, DB, vista, x0, y0, x1, y1, eje):
    """Referencias de caras de muro perpendiculares al eje pedido ('x' o 'y'), dentro del recorte."""
    op = DB.Options()
    op.ComputeReferences = True
    op.IncludeNonVisibleObjects = False
    op.View = vista
    res = []
    for w in DB.FilteredElementCollector(d, vista.Id).OfCategory(DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType():
        try:
            for obj in w.get_Geometry(op):
                if not isinstance(obj, DB.Solid):
                    continue
                for f in obj.Faces:
                    if not isinstance(f, DB.PlanarFace):
                        continue
                    n = f.FaceNormal
                    if abs(n.Z) > 0.2:
                        continue
                    if eje == "x" and abs(abs(n.X) - 1.0) > 0.05:
                        continue
                    if eje == "y" and abs(abs(n.Y) - 1.0) > 0.05:
                        continue
                    o = f.Origin
                    px, py = o.X * M, o.Y * M
                    if not (x0 - 0.4 <= px <= x1 + 0.4 and y0 - 0.4 <= py <= y1 + 0.4):
                        continue
                    if f.Reference is None:
                        continue
                    res.append((px if eje == "x" else py, f.Reference))
        except Exception:
            pass
    # una referencia por posicion (2 cm de tolerancia)
    res.sort()
    out = []
    for v, r in res:
        if not out or abs(v - out[-1][0]) > 0.02:
            out.append((v, r))
    return out


def detalle(d, DB, plano, vft, nombre, x0, y0, x1, y1, escala, notas, tt_mat, dtipo, log):
    """Crea la llamada, la acota en los dos ejes y le pone las notas de material."""
    p1 = DB.XYZ(x0 * FT, y0 * FT, 0)
    p2 = DB.XYZ(x1 * FT, y1 * FT, 0)
    v = DB.ViewSection.CreateCallout(d, plano.Id, vft.Id, p1, p2)
    try:
        v.Name = nombre
    except Exception as ex:
        log.append("  nombre %s: %s" % (nombre, str(ex)[:50]))
    v.Scale = escala
    v.DetailLevel = DB.ViewDetailLevel.Fine
    d.Regenerate()

    n_cot = 0
    for eje, pos in (("x", y0 - 0.55), ("y", x0 - 0.55)):
        try:
            caras = _caras(d, DB, v, x0, y0, x1, y1, eje)
            if len(caras) < 2:
                continue
            refs = DB.ReferenceArray()
            for _, r in caras:
                refs.Append(r)
            if eje == "x":
                ln = DB.Line.CreateBound(DB.XYZ(caras[0][0] * FT, pos * FT, 0),
                                         DB.XYZ(caras[-1][0] * FT, pos * FT, 0))
            else:
                ln = DB.Line.CreateBound(DB.XYZ(pos * FT, caras[0][0] * FT, 0),
                                         DB.XYZ(pos * FT, caras[-1][0] * FT, 0))
            dim = d.Create.NewDimension(v, ln, refs, dtipo)
            if dim is not None:
                n_cot += max(0, refs.Size - 1)
        except Exception as ex:
            log.append("  cota %s de %s: %s" % (eje, nombre, str(ex)[:60]))

    n_not = 0
    ty = y1 + 0.35
    for texto, dx_, dy_ in notas:
        try:
            o = DB.TextNoteOptions(tt_mat.Id)
            o.HorizontalAlignment = DB.HorizontalTextAlignment.Left
            tn = DB.TextNote.Create(d, v.Id, DB.XYZ((x1 + 0.55) * FT, ty * FT, 0), texto, o)
            try:
                ldr = tn.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_L)
                ldr.End = DB.XYZ(dx_ * FT, dy_ * FT, 0)
            except Exception:
                pass
            ty -= 0.42
            n_not += 1
        except Exception as ex:
            log.append("  nota de %s: %s" % (nombre, str(ex)[:60]))
    return v, n_cot, n_not
