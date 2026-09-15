# -*- coding: utf-8 -*-
"""Anota secciones de Revit: nombres de espacio, notas de material con directriz y cotas.

Pensado para el proyecto de Promotora Elian (3 casas iguales en un mismo archivo). Se ejecuta
dentro de Revit (pyRevit Routes / execute_code).

Criterios:
  - Los nombres de espacio salen de los rotulos de texto que el autor puso en las plantas
    (el modelo no tiene habitaciones de Revit). Se colocan pequenos (2 mm) para no tapar el dibujo.
  - Solo se rotulan los espacios que el plano de corte atraviesa (banda de +-2.5 m).
  - Las notas de material describen lo que el corte realmente secciona.
  - Las cotas verticales encadenan los niveles; se apoyan en las referencias de los niveles,
    que es lo unico estable entre versiones.
"""
M = 0.3048
FT = 1.0 / M

MAT = [
    (u"LOSA DE TECHO H.A. e=0.15 m\nFINO E IMPERMEABILIZACION", "techo"),
    (u"LOSA DE ENTREPISO H.A. e=0.15 m\nPLAFON PAÑETADO Y PINTADO", "entrepiso"),
    (u"MURO DE BLOQUE DE H. 0.20 m\nPAÑETADO Y PINTADO AMBAS CARAS", "muro"),
    (u"PISO DE PORCELANATO SOBRE\nLOSA DE PISO H.A. e=0.10 m", "piso"),
    (u"PRETIL DE BLOQUE h=1.00 m", "pretil"),
]


def _tipo_texto(d, DB, mm):
    mejor = None
    dif = 1e9
    for tt in DB.FilteredElementCollector(d).OfClass(DB.TextNoteType):
        try:
            v = tt.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * 1000
            if abs(v - mm) < dif:
                dif = abs(v - mm)
                mejor = tt
        except Exception:
            pass
    return mejor


def _tipo_cota(d, DB, nombre=None):
    lin = []
    for dt in DB.FilteredElementCollector(d).OfClass(DB.DimensionType):
        try:
            if str(dt.StyleType) != "Linear":
                continue
            n = dt.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()
            lin.append((n, dt))
        except Exception:
            pass
    if nombre:
        for n, dt in lin:
            if n == nombre:
                return dt
    return lin[0][1] if lin else None


def etiquetas_planta(d, DB):
    """Rotulos de espacio del autor, por nivel: [(nombre, x, y, nivel)]."""
    out = []
    for v in DB.FilteredElementCollector(d).OfClass(DB.View):
        try:
            if v.IsTemplate or v.ViewType != DB.ViewType.FloorPlan:
                continue
            nv = v.Name
            if nv not in ("Nivel 1", "Nivel 2"):
                continue
            for t in DB.FilteredElementCollector(d, v.Id).OfClass(DB.TextNote):
                s = (t.Text or "").strip().replace("\r", " ").replace("\n", " ")
                s = " ".join(s.split())
                if 2 < len(s) < 30:
                    out.append((s, t.Coord.X * M, t.Coord.Y * M, nv))
        except Exception:
            pass
    return out


def anotar(d, DB, vista, casa_dx, corte, coord, x0, x1, y0, y1, etiquetas,
           tt_esp, tt_mat, dtipo, log):
    """corte: 'transversal' (corta en Y) o 'longitudinal' (corta en X)."""
    Z1, Z2 = 1.35, 4.35              # altura del rotulo en cada nivel
    n_esp = n_mat = 0

    def pt(h, z):
        """h = posicion sobre el eje horizontal de la seccion."""
        if corte == "transversal":
            return DB.XYZ(h * FT, coord * FT, z * FT)
        return DB.XYZ(coord * FT, h * FT, z * FT)

    # ---- nombres de espacio que el corte atraviesa
    usados = []
    for nom, ex, ey, niv in etiquetas:
        ex = ex + casa_dx
        prop = ey if corte == "transversal" else ex
        eje = ex if corte == "transversal" else ey
        dist = abs((coord if corte == "transversal" else coord) - (ey if corte == "transversal" else ex))
        if dist > 2.6:
            continue
        z = Z1 if niv == "Nivel 1" else Z2
        # evitar solapes: separar rotulos a menos de 1.6 m en el mismo nivel
        choca = False
        for h2, z2 in usados:
            if abs(eje - h2) < 1.6 and abs(z - z2) < 0.5:
                choca = True
                break
        if choca:
            continue
        try:
            o = DB.TextNoteOptions(tt_esp.Id)
            o.HorizontalAlignment = DB.HorizontalTextAlignment.Center
            DB.TextNote.Create(d, vista.Id, pt(eje, z), nom, o)
            usados.append((eje, z))
            n_esp += 1
        except Exception as ex2:
            log.append("   rotulo %s: %s" % (nom, str(ex2)[:50]))

    # ---- notas de material: cada una JUNTO a su elemento, con directriz corta.
    # (colocarlas todas en una columna lateral hace que las directrices crucen el dibujo entero)
    hmin = x0 if corte == "transversal" else y0
    hmax = x1 if corte == "transversal" else y1
    hc = (hmin + hmax) / 2.0
    # (texto_x, texto_z, destino_x, destino_z) por clave
    sitios = {
        "techo":     (hc + 3.0, 7.60, hc + 1.2, 6.08),
        "entrepiso": (hmin - 0.6, 4.90, hc - 3.0, 3.08),
        "muro":      (hmin - 0.6, 1.90, hmin + 0.10, 1.60),
        "piso":      (hc - 1.0, -1.25, hc + 1.0, -0.05),
        "pretil":    (hmax - 6.0, 7.95, hmax - 1.20, 6.30),
    }
    for texto, clave in MAT:
        tx, tz, dx_, dz = sitios[clave]
        try:
            o = DB.TextNoteOptions(tt_mat.Id)
            o.HorizontalAlignment = DB.HorizontalTextAlignment.Left
            tn = DB.TextNote.Create(d, vista.Id, pt(tx, tz), texto, o)
            try:
                ldr = tn.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_R)
                ldr.End = pt(dx_, dz)
            except Exception:
                pass
            n_mat += 1
        except Exception as ex2:
            log.append("   material %s: %s" % (clave, str(ex2)[:60]))

    # ---- cota vertical encadenando niveles, DENTRO del recorte de la vista
    n_cot = 0
    try:
        niveles = sorted([l for l in DB.FilteredElementCollector(d).OfClass(DB.Level)],
                         key=lambda l: l.Elevation)
        refs = DB.ReferenceArray()
        zs = []
        for l in niveles:
            z = l.Elevation * M
            if -0.5 <= z <= 6.5:
                refs.Append(DB.Reference(l))
                zs.append(z)
        if refs.Size >= 2:
            hx = hmin - 1.4
            ln = DB.Line.CreateBound(pt(hx, min(zs)), pt(hx, max(zs)))
            d.Create.NewDimension(vista, ln, refs, dtipo)
            n_cot = refs.Size - 1
    except Exception as ex2:
        log.append("   cota vertical: %s" % str(ex2)[:70])
    return n_esp, n_mat, n_cot
