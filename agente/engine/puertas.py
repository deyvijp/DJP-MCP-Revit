# -*- coding: utf-8 -*-
"""Puertas que no barren nada (IronPython, dentro de Revit).

Regla del estudio: una puerta abre hacia dentro del espacio al que sirve y su
hoja no barre mobiliario, sanitarios ni encimeras. Al reconstruir una planta
(Proyecto1, 2026-09-12) el sofa de la sala y el lavamanos del bano de visitas
quedaron dentro del barrido: el mobiliario se coloco despues de las puertas y
nadie volvio a mirar.

    import puertas
    informe = puertas.revisar(doc, DB)              # [(id, nombre_puerta, [ids que barre])]
    hecho = puertas.corregir(doc, DB)               # dentro de una transaccion: gira las que chocan
"""
import math

PIE = 0.3048
CATEGORIAS_ESTORBO = ("OST_Furniture", "OST_Casework", "OST_PlumbingFixtures", "OST_SpecialityEquipment",
                      "OST_FurnitureSystems", "OST_ElectricalEquipment", "OST_MechanicalEquipment",
                      "OST_GenericModel")
PASO_M = 0.05      # muestreo del cuarto de circulo
HOLGURA_M = 0.02   # el mueble puede rozar el arco sin estorbar
# Espacios de paso: una puerta nunca abre hacia ellos si detras hay una estancia.
CIRCULACION = ("pasillo", "vestibulo", "vest\xedbulo", "hall", "antesala", "recibidor", "entrada",
               "distribuidor", "corredor", "lobby", "circulacion", "circulaci\xf3n", "galeria", "galer\xeda")


def _ancho_m(puerta, DB):
    for bip in (DB.BuiltInParameter.DOOR_WIDTH, DB.BuiltInParameter.FAMILY_WIDTH_PARAM):
        try:
            p = puerta.Symbol.get_Parameter(bip)
            if p and p.AsDouble() > 0:
                return p.AsDouble() * PIE
        except Exception:
            pass
    return 0.80


def barrido(puerta, DB):
    """Puntos (x, y) en metros del cuarto de circulo que describe la hoja."""
    loc = puerta.Location.Point
    w = _ancho_m(puerta, DB)
    mano = puerta.HandOrientation
    frente = puerta.FacingOrientation
    # La bisagra queda en el extremo contrario a la mano; la hoja gira desde la
    # linea del muro (direccion mano) hacia el frente.
    bx = loc.X * PIE - mano.X * w / 2.0
    by = loc.Y * PIE - mano.Y * w / 2.0
    puntos = []
    n = max(2, int(w / PASO_M))
    for i in range(n + 1):
        for j in range(n + 1):
            a = w * i / n
            b = w * j / n
            if a * a + b * b <= (w - HOLGURA_M) ** 2 and (a > 0.06 or b > 0.06):
                puntos.append((bx + mano.X * a + frente.X * b, by + mano.Y * a + frente.Y * b))
    return puntos


def _estorbos(doc, DB, nivel_id):
    cajas = []
    for nombre in CATEGORIAS_ESTORBO:
        bic = getattr(DB.BuiltInCategory, nombre, None)
        if bic is None:
            continue
        for e in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            try:
                if nivel_id is not None and e.LevelId != nivel_id:
                    continue
                b = e.get_BoundingBox(None)
                if b is None:
                    continue
                cajas.append((e.Id, b.Min.X * PIE, b.Min.Y * PIE, b.Max.X * PIE, b.Max.Y * PIE))
            except Exception:
                pass
    return cajas


def _choques(puntos, cajas):
    ids = []
    for eid, x0, y0, x1, y1 in cajas:
        for (x, y) in puntos:
            if x0 <= x <= x1 and y0 <= y <= y1:
                ids.append(eid)
                break
    return ids


def _habitacion(doc, DB, puerta, hacia_delante):
    """Nombre en minusculas de la habitacion a 0.35 m delante (o detras) de la puerta, o None."""
    try:
        loc = puerta.Location.Point
        f = puerta.FacingOrientation
        d = 0.35 / PIE * (1 if hacia_delante else -1)
        r = doc.GetRoomAtPoint(DB.XYZ(loc.X + f.X * d, loc.Y + f.Y * d, loc.Z + 0.5 / PIE))
        if r is None:
            return None
        p = r.get_Parameter(DB.BuiltInParameter.ROOM_NAME)
        return (p.AsString() or "").strip().lower() if p else None
    except Exception:
        return None


def _es_circulacion(nombre):
    return bool(nombre) and any(c in nombre for c in CIRCULACION)


def abre_hacia_fuera(doc, DB, puerta):
    """True si abre hacia un espacio de paso teniendo una estancia detras."""
    delante = _habitacion(doc, DB, puerta, True)
    detras = _habitacion(doc, DB, puerta, False)
    return _es_circulacion(delante) and detras is not None and not _es_circulacion(detras)


def _nombre(puerta, DB):
    try:
        p = puerta.Symbol.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        marca = puerta.get_Parameter(DB.BuiltInParameter.ALL_MODEL_MARK)
        return "%s %s" % (marca.AsString() if marca and marca.AsString() else "", p.AsString() if p else "")
    except Exception:
        return str(puerta.Id.Value)


def revisar(doc, DB, nivel=None):
    """[(id_puerta, nombre, [ids de lo que barre], aviso)] de las que chocan o abren hacia un paso."""
    cajas = _estorbos(doc, DB, nivel.Id if nivel is not None else None)
    malas = []
    for pu in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Doors).WhereElementIsNotElementType():
        try:
            if nivel is not None and pu.LevelId != nivel.Id:
                continue
            if pu.Location is None or not hasattr(pu.Location, "Point"):
                continue
            ch = _choques(barrido(pu, DB), cajas)
            fuera = abre_hacia_fuera(doc, DB, pu)
            if ch or fuera:
                malas.append((int(pu.Id.Value), _nombre(pu, DB).strip(), [int(c.Value) for c in ch],
                              "abre hacia %s" % _habitacion(doc, DB, pu, True) if fuera else ""))
        except Exception:
            pass
    return malas


def corregir(doc, DB, nivel=None):
    """Para cada puerta que barre algo prueba: mano, frente, mano+frente. Se queda con la
    primera que no barre nada (prefiere no cambiar el sentido de apertura). Devuelve
    [(id, nombre, 'mano'|'frente'|'mano+frente'|'sin solucion')]. Llamar dentro de una transaccion."""
    cajas = _estorbos(doc, DB, nivel.Id if nivel is not None else None)
    hecho = []
    for pu in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Doors).WhereElementIsNotElementType():
        try:
            if nivel is not None and pu.LevelId != nivel.Id:
                continue
            if pu.Location is None or not hasattr(pu.Location, "Point"):
                continue
            choca = _choques(barrido(pu, DB), cajas)
            if not choca and not abre_hacia_fuera(doc, DB, pu):
                continue
            nombre = _nombre(pu, DB).strip()
            # Se prueban las cuatro orientaciones y se elige la primera limpia:
            # sin barrer nada y abriendo hacia dentro. Cambiar solo la bisagra
            # (mano) va primero porque conserva el sentido que dibujo el autor.
            opciones = (("mano", (True, False)), ("frente", (False, True)), ("mano+frente", (True, True)))
            resuelto = None
            for etiqueta, (mano, frente) in opciones:
                if mano:
                    pu.flipHand()
                if frente:
                    pu.flipFacing()
                doc.Regenerate()
                if not _choques(barrido(pu, DB), cajas) and not abre_hacia_fuera(doc, DB, pu):
                    resuelto = etiqueta
                    break
                if mano:
                    pu.flipHand()
                if frente:
                    pu.flipFacing()
                doc.Regenerate()
            if resuelto is None:
                # Sin combinacion limpia: se deja como estaba y se dice que estorba
                # en la orientacion correcta (hacia dentro), que es la que hay que
                # despejar moviendo el mueble.
                if abre_hacia_fuera(doc, DB, pu):
                    pu.flipFacing()
                    doc.Regenerate()
                    dentro = _choques(barrido(pu, DB), cajas)
                    pu.flipFacing()
                    doc.Regenerate()
                else:
                    dentro = choca
                nombres = []
                for c in dentro:
                    e = doc.GetElement(c)
                    cat = e.Category.Name if e is not None and e.Category else "elemento"
                    nombres.append("%s %d" % (cat, int(c.Value)))
                resuelto = "sin solucion girando: abriendo hacia dentro barre %s; hay que mover eso o cambiar la puerta de sitio" % (
                    ", ".join(nombres) or "algo")
            hecho.append((int(pu.Id.Value), nombre, resuelto))
        except Exception as ex:
            hecho.append((int(pu.Id.Value), "?", "error %s" % type(ex).__name__))
    return hecho
