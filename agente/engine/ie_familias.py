# -*- coding: utf-8 -*-
"""Familias de simbolos electricos del estudio (IronPython, dentro de Revit).

Los planos IE del estudio (convenciones-electricas.md) usan una leyenda fija:
luz de techo (circulo con cuatro rayitas), abanico con luz (aspas), luz de pared,
tomacorriente doble 120 V (circulo con dos rayas), toma 240 V (tres rayas),
interruptor (rayita hacia el muro; la letra S va como texto), panel (rectangulo
con medio triangulo relleno). Aqui se crean como familias de Revit de las
categorias correctas (Luminarias, Aparatos electricos, Equipos electricos) a
partir de las plantillas inglesas, que existen con el mismo nombre en 2024,
2025 y 2026; asi cada version de Revit fabrica sus propias .rfa la primera vez
y no hay que distribuir archivos por ano.

    import ie_familias
    rutas = ie_familias.crear(app, DB, carpeta)      # {nombre: ruta .rfa}
    simbolos = ie_familias.cargar(doc, DB, rutas)   # {nombre: FamilySymbol}
"""
import math
import os

FT = 1.0 / 0.3048
PLANTILLAS = r"C:\ProgramData\Autodesk\RVT %s\Family Templates\English"

# nombre -> (plantilla, tamano del simbolo en m)
FAMILIAS = {
    "IE Luz de techo": ("Metric Lighting Fixture.rft", 0.15),
    "IE Abanico con luz": ("Metric Lighting Fixture.rft", 0.40),
    "IE Luz de pared": ("Metric Lighting Fixture.rft", 0.12),
    "IE Tomacorriente 120V": ("Metric Electrical Fixture.rft", 0.13),
    "IE Tomacorriente 240V": ("Metric Electrical Fixture.rft", 0.13),
    "IE Interruptor": ("Metric Electrical Fixture.rft", 0.18),
    "IE Panel": ("Metric Electrical Equipment.rft", 0.30),
    "IE Evaporadora": ("Metric Electrical Equipment.rft", 0.55),
    "IE Condensadora": ("Metric Electrical Equipment.rft", 0.45),
}
PARAMETROS = ("Circuito", "Panel", "Prefijo")   # texto por ejemplar, para rotular y contar


def _xyz(DB, x, y, z=0.0):
    return DB.XYZ(x * FT, y * FT, z * FT)


def _linea(DB, fd, sp, x0, y0, x1, y1):
    fd.FamilyCreate.NewSymbolicCurve(DB.Line.CreateBound(_xyz(DB, x0, y0), _xyz(DB, x1, y1)), sp)


def _circulo(DB, fd, sp, cx, cy, r):
    # dos arcos de 180 grados: Revit no admite un arco cerrado como curva simbolica
    c = _xyz(DB, cx, cy)
    for a0 in (0.0, math.pi):
        arco = DB.Arc.Create(c, r * FT, a0, a0 + math.pi, DB.XYZ.BasisX, DB.XYZ.BasisY)
        fd.FamilyCreate.NewSymbolicCurve(arco, sp)


def _dibujar(nombre, DB, fd, sp, s):
    """El simbolo de la leyenda del estudio, centrado en el origen, en metros."""
    if nombre == "IE Luz de techo":
        _circulo(DB, fd, sp, 0, 0, s)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            _linea(DB, fd, sp, dx * s, dy * s, dx * s * 1.8, dy * s * 1.8)
    elif nombre == "IE Abanico con luz":
        _circulo(DB, fd, sp, 0, 0, s * 0.18)
        for k in range(5):
            a = math.pi / 2 + k * 2 * math.pi / 5
            # aspa: dos lineas que se abren desde el cubo hasta la punta redondeada
            for lado in (-1, 1):
                b = a + lado * 0.16
                _linea(DB, fd, sp, s * 0.18 * math.cos(b), s * 0.18 * math.sin(b),
                       s * math.cos(a + lado * 0.07), s * math.sin(a + lado * 0.07))
            _linea(DB, fd, sp, s * math.cos(a - 0.07), s * math.sin(a - 0.07), s * math.cos(a + 0.07), s * math.sin(a + 0.07))
    elif nombre == "IE Luz de pared":
        _circulo(DB, fd, sp, 0, 0, s)
        _linea(DB, fd, sp, 0, -s, 0, -s * 2.2)          # raya hacia el muro (el muro queda en -Y)
        _linea(DB, fd, sp, -s * 1.4, s * 1.6, s * 1.4, s * 1.6)   # visera
    elif nombre == "IE Tomacorriente 120V":
        _circulo(DB, fd, sp, 0, 0, s)
        for dy in (-s * 0.35, s * 0.35):
            _linea(DB, fd, sp, -s * 1.7, dy, s * 1.7, dy)
    elif nombre == "IE Tomacorriente 240V":
        _circulo(DB, fd, sp, 0, 0, s)
        for dy in (-s * 0.5, 0.0, s * 0.5):
            _linea(DB, fd, sp, -s * 1.7, dy, s * 1.7, dy)
    elif nombre == "IE Interruptor":
        _linea(DB, fd, sp, 0, 0, 0, -s)                 # rayita perpendicular al muro (muro en -Y)
        _linea(DB, fd, sp, -s * 0.25, -s * 0.55, s * 0.25, -s * 0.45)
    elif nombre == "IE Evaporadora":
        # unidad interior: rectangulo alargado con las lamas
        w, h = s, s * 0.30
        for x0, y0, x1, y1 in ((-w / 2, -h / 2, w / 2, -h / 2), (w / 2, -h / 2, w / 2, h / 2),
                               (w / 2, h / 2, -w / 2, h / 2), (-w / 2, h / 2, -w / 2, -h / 2)):
            _linea(DB, fd, sp, x0, y0, x1, y1)
        for k in range(1, 5):
            x = -w / 2 + w * k / 5.0
            _linea(DB, fd, sp, x, -h / 2 + h * 0.2, x, h / 2 - h * 0.2)
    elif nombre == "IE Condensadora":
        # unidad exterior: rectangulo con la helice
        w, h = s, s * 0.65
        for x0, y0, x1, y1 in ((-w / 2, -h / 2, w / 2, -h / 2), (w / 2, -h / 2, w / 2, h / 2),
                               (w / 2, h / 2, -w / 2, h / 2), (-w / 2, h / 2, -w / 2, -h / 2)):
            _linea(DB, fd, sp, x0, y0, x1, y1)
        _circulo(DB, fd, sp, 0, 0, h * 0.32)
        for k in range(3):
            a = k * 2 * math.pi / 3
            _linea(DB, fd, sp, 0, 0, h * 0.32 * math.cos(a), h * 0.32 * math.sin(a))
    elif nombre == "IE Panel":
        w, h = s, s * 0.4
        _linea(DB, fd, sp, -w / 2, -h / 2, w / 2, -h / 2); _linea(DB, fd, sp, w / 2, -h / 2, w / 2, h / 2)
        _linea(DB, fd, sp, w / 2, h / 2, -w / 2, h / 2); _linea(DB, fd, sp, -w / 2, h / 2, -w / 2, -h / 2)
        _linea(DB, fd, sp, -w / 2, -h / 2, w / 2, h / 2)
        for k in range(1, 6):   # medio triangulo "relleno" con rayado
            t = k / 6.0
            _linea(DB, fd, sp, -w / 2 + w * t, -h / 2, -w / 2 + w * t, -h / 2 + h * t)


def _parametros(DB, fd):
    fm = fd.FamilyManager
    for nombre in PARAMETROS:
        try:
            fm.AddParameter(nombre, DB.GroupTypeId.IdentityData, DB.SpecTypeId.String.Text, True)
        except Exception:
            pass


def crear(app, DB, carpeta, version=None, solo=None):
    """Crea (o reutiliza) las .rfa en `carpeta`. Devuelve {nombre: ruta}."""
    version = version or app.VersionNumber
    plantillas = PLANTILLAS % version
    if not os.path.isdir(carpeta):
        os.makedirs(carpeta)
    rutas = {}
    for nombre, (plantilla, s) in FAMILIAS.items():
        if solo and nombre not in solo:
            continue
        ruta = os.path.join(carpeta, nombre + ".rfa")
        rutas[nombre] = ruta
        if os.path.isfile(ruta):
            continue
        fd = app.NewFamilyDocument(os.path.join(plantillas, plantilla))
        t = DB.Transaction(fd, "simbolo")
        t.Start()
        try:
            sp = DB.SketchPlane.Create(fd, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
            _dibujar(nombre, DB, fd, sp, s)
            _parametros(DB, fd)
            fd.FamilyManager.NewType(nombre.replace("IE ", ""))
            t.Commit()
        except Exception:
            t.RollBack()
            fd.Close(False)
            raise
        so = DB.SaveAsOptions()
        so.OverwriteExistingFile = True
        fd.SaveAs(ruta, so)
        fd.Close(False)
    return rutas


def cargar(doc, DB, rutas):
    """Carga las familias en el proyecto (dentro de una transaccion) y devuelve {nombre: FamilySymbol activo}."""
    import clr
    simbolos = {}
    for nombre, ruta in rutas.items():
        fam = None
        for f in DB.FilteredElementCollector(doc).OfClass(DB.Family):
            if f.Name == nombre:
                fam = f
                break
        if fam is None:
            ref = clr.Reference[DB.Family]()
            if not doc.LoadFamily(ruta, ref):
                raise Exception("no se pudo cargar " + ruta)
            fam = ref.Value
        for sid in fam.GetFamilySymbolIds():
            s = doc.GetElement(sid)
            if not s.IsActive:
                s.Activate()
            simbolos[nombre] = s
            break
    return simbolos
