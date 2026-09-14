# -*- coding: utf-8 -*-
"""Habitaciones automaticas (IronPython, dentro de Revit).

Muchos proyectos del estudio no usan habitaciones de Revit: el nombre del
espacio es un texto suelto ("SALA" + "21.62 M2" + "N.P.T+0.15"). Sin
habitaciones no hay 3D por habitacion, ni tablas de areas, ni acabados por
local. Aqui se crean en cada recinto cerrado del nivel (lo mismo que "Colocar
habitaciones automaticamente") y se nombran con el texto que el plano ya tiene
dentro de cada recinto.

    import habitaciones_auto as ha
    t = DB.Transaction(doc, "Pascore: habitaciones automaticas"); t.Start()
    ha.sin_avisos(t)
    hechas = ha.crear(doc, DB, nivel)      # [{"id", "nombre", "area_m2"}, ...]
    t.Commit()
"""
import re

PIE = 0.3048
M2 = 0.09290304
# Lineas que no son un nombre: areas ("21.62 M2", "m²"), cotas de piso
# ("N.P.T+0.15") y numeros sueltos.
NO_NOMBRE = re.compile(u"(\\d+([.,]\\d+)?\\s*m(2|\u00b2))|n\\.?\\s*p\\.?\\s*t", re.I | re.U)
MAX_NOMBRES = 3  # planta abierta: "RECIBIDOR / SALA / COMEDOR", no mas
LARGO_MAXIMO = 40  # un texto mas largo es una nota, no el nombre del espacio


def sin_avisos(transaccion):
    """Los avisos de habitaciones (recinto no cerrado, habitacion redundante) se
    descartan: si no, Revit abre un dialogo al confirmar y congela a quien llama."""
    import clr
    from Autodesk.Revit import DB as _DB

    class _SinAvisos(_DB.IFailuresPreprocessor):
        def PreprocessFailures(self, fa):
            for f in fa.GetFailureMessages():
                if f.GetSeverity() == _DB.FailureSeverity.Warning:
                    fa.DeleteWarning(f)
            return _DB.FailureProcessingResult.Continue

    op = transaccion.GetFailureHandlingOptions()
    op.SetFailuresPreprocessor(_SinAvisos())
    transaccion.SetFailureHandlingOptions(op)


def fase_de_vista(doc, DB, vista):
    try:
        f = doc.GetElement(vista.get_Parameter(DB.BuiltInParameter.VIEW_PHASE).AsElementId())
        if f is not None:
            return f
    except Exception:
        pass
    fases = list(doc.Phases)
    return fases[-1] if fases else None


def colocadas(doc, DB, nivel=None):
    out = []
    for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType():
        if r.Area > 0 and (nivel is None or r.LevelId == nivel.Id):
            out.append(r)
    return out


def _textos_del_nivel(doc, DB, nivel):
    vistas = set()
    for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if not v.IsTemplate and v.GenLevel is not None and v.GenLevel.Id == nivel.Id:
            vistas.add(v.Id.IntegerValue)
    out = []
    for t in DB.FilteredElementCollector(doc).OfClass(DB.TextNote):
        if t.OwnerViewId.IntegerValue in vistas and t.Text:
            out.append((t.Text, t.Coord))
    return out


def _nombre_de_texto(texto):
    for linea in texto.replace("\r", "\n").split("\n"):
        limpia = u" ".join(linea.split())
        # Un nombre tiene al menos dos letras: "1/2" o "+0.15" no lo son.
        letras = sum(1 for c in limpia if c.isalpha())
        if letras >= 2 and len(limpia) <= LARGO_MAXIMO and not NO_NOMBRE.search(limpia):
            return limpia
    return None


def _nombre(DB, habitacion, textos, z):
    nombre, _ = _nombre_y_rotulos(DB, habitacion, textos, z)
    return nombre


def _nombre_y_rotulos(DB, habitacion, textos, z):
    """El nombre de la habitacion y, para laminas, cada nombre con la posicion del
    texto del plano que lo lleva: en planta abierta, SALA, COMEDOR y RECIBIDOR van
    cada uno en su zona, no un solo rotulo en el centro del recinto."""
    loc = habitacion.Location
    centro = loc.Point if loc is not None else None
    candidatos = []
    for texto, p in textos:
        if not habitacion.IsPointInRoom(DB.XYZ(p.X, p.Y, z)):
            continue
        nombre = _nombre_de_texto(texto)
        if nombre is None:
            continue
        d = 0.0 if centro is None else (p.X - centro.X) ** 2 + (p.Y - centro.Y) ** 2
        candidatos.append((d, nombre))
    if not candidatos:
        return None, []
    # En planta abierta (sin muros entre sala, comedor y recibidor) Revit hace un
    # solo recinto con varios rotulos dentro: se juntan, del centro hacia fuera.
    candidatos.sort(key=lambda c: c[0])
    nombres = []
    for _, n in candidatos:
        if n.upper() not in [x.upper() for x in nombres]:
            nombres.append(n)
    rotulos = []
    vistos = set()
    for texto, p in textos:
        if not habitacion.IsPointInRoom(DB.XYZ(p.X, p.Y, z)):
            continue
        n = _nombre_de_texto(texto)
        if n is not None and n.upper() not in vistos:
            vistos.add(n.upper())
            rotulos.append((n, p.X, p.Y))
    return u" / ".join(nombres[:MAX_NOMBRES]), rotulos


def crear(doc, DB, nivel, fase=None, nombrar=True):
    """Crea habitaciones en los recintos cerrados del nivel y las nombra con los
    textos del plano. Dentro de una transaccion (usar sin_avisos). Pensado para
    niveles sin habitaciones: en uno que ya las tiene, Revit avisaria de
    habitaciones redundantes."""
    if fase is None:
        fases = list(doc.Phases)
        fase = fases[-1]
    ids = doc.Create.NewRooms2(nivel, fase)
    doc.Regenerate()
    textos = _textos_del_nivel(doc, DB, nivel) if nombrar else []
    z = nivel.ProjectElevation + 1.0
    hechas = []
    for i in ids:
        r = doc.GetElement(i)
        if r is None or r.Area <= 0:
            continue
        nombre, rotulos = _nombre_y_rotulos(DB, r, textos, z) if nombrar else (None, [])
        if nombre:
            r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).Set(nombre)
        hechas.append({"id": int(i.IntegerValue),
                       "nombre": r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString(),
                       "con_texto": bool(nombre),
                       # Posicion (pies) de cada nombre en el plano, para rotulos de lamina.
                       "rotulos": rotulos,
                       "area_m2": round(r.Area * M2, 2)})
    return hechas
