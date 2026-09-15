# -*- coding: utf-8 -*-
"""Simbolos sanitarios del estudio como componentes de detalle (IronPython, en Revit).

Los simbolos son los de la leyenda del MOPC (R-008 Art. 127 y Anexo 1 h): caja
de inspeccion (C.I.), trampa de grasa (T.G.), columna de ventilacion (C.V.),
bajante de descarga (B.D.), desague de piso (DP), calentador electrico (C.E.),
valvula de paso (VP), columna de agua fria (C.A.F.), bajante pluvial (B.P.) y
salida de agua fria y caliente. Son simbolos de dibujo, no equipos del modelo: se
hacen con la plantilla «Metric Detail Item», que es 2D y va en la vista, asi no
tocan cantidades ni el 3D. La sigla se escribe al lado como texto, como en el juego.

    import is_familias
    rutas = is_familias.crear(app, DB, carpeta)
    simbolos = is_familias.cargar(doc, DB, rutas)   # dentro de una transaccion
"""
import math
import os

FT = 1.0 / 0.3048
PLANTILLA = r"C:\ProgramData\Autodesk\RVT %s\Family Templates\English\Metric Detail Item.rft"

# nombre -> tamano del simbolo en metros (a escala real: se ve igual a 1:50 que en obra).
# Dibujo segun la leyenda del MOPC (R-008 Anexo 1 h): B.D. circulo negro, C.V. y
# C.A.F. circulo, B.P. circulo mayor, C.E. circulo rayado, C.I. caja, T.G. caja con
# los dos triangulos negros, VP circulo con dos cuartos negros, salida «o—».
FAMILIAS = {
    "IS Registro": 0.60,          # C.I.: 0.50 x 0.50 interior minimo (Art. 134 e) + paredes
    "IS Trampa de grasa": 1.00,   # T.G.: 1.00 x 0.80 interior minimo (Art. 135 a)
    "IS Ventilacion": 0.05,
    "IS Bajante AR": 0.07,
    "IS Desague de piso": 0.06,
    "IS Calentador": 0.22,
    "IS Valvula": 0.07,
    "IS Columna AF": 0.07,
    "IS Bajante pluvial": 0.10,
    "IS Salida": 0.035,
}


def _xyz(DB, x, y):
    return DB.XYZ(x * FT, y * FT, 0)


def _linea(DB, fd, v, x0, y0, x1, y1):
    fd.FamilyCreate.NewDetailCurve(v, DB.Line.CreateBound(_xyz(DB, x0, y0), _xyz(DB, x1, y1)))


def _circulo(DB, fd, v, cx, cy, r):
    c = _xyz(DB, cx, cy)
    for a0 in (0.0, math.pi):
        fd.FamilyCreate.NewDetailCurve(v, DB.Arc.Create(c, r * FT, a0, a0 + math.pi, DB.XYZ.BasisX, DB.XYZ.BasisY))


def _rect(DB, fd, v, w, h):
    for x0, y0, x1, y1 in ((-w / 2, -h / 2, w / 2, -h / 2), (w / 2, -h / 2, w / 2, h / 2),
                           (w / 2, h / 2, -w / 2, h / 2), (-w / 2, h / 2, -w / 2, -h / 2)):
        _linea(DB, fd, v, x0, y0, x1, y1)


def _relleno(DB, fd, v, r, desde=-math.pi, hasta=math.pi, n=14):
    """Rellena de negro (cuerdas horizontales muy juntas) la parte del circulo de
    radio r cuyo angulo cae entre desde y hasta."""
    for k in range(1, n):
        y = -r + 2 * r * k / float(n)
        x = math.sqrt(max(0.0, r * r - y * y))
        a, b = -x, x
        tramos = []
        if desde <= -math.pi and hasta >= math.pi:
            tramos = [(a, b)]
        else:
            # cuartos: se recorta la cuerda al lado del eje que toca
            xs = [a, 0.0, b]
            for u, w in ((xs[0], xs[1]), (xs[1], xs[2])):
                m = math.atan2(y, (u + w) / 2.0)
                if desde <= m <= hasta:
                    tramos.append((u, w))
        for u, w in tramos:
            if abs(w - u) > 1e-4:
                _linea(DB, fd, v, u, y, w, y)


def _dibujar(nombre, DB, fd, v, s):
    if nombre == "IS Registro":
        _rect(DB, fd, v, s, s)                       # la sigla «CI» va dentro como texto
    elif nombre == "IS Trampa de grasa":
        w, h = s, s * 0.8
        _rect(DB, fd, v, w, h)
        _linea(DB, fd, v, -w / 2, -h / 2, w / 2, h / 2)
        _linea(DB, fd, v, -w / 2, h / 2, w / 2, -h / 2)
        for k in range(1, 16):                       # triangulos izquierdo y derecho, negros
            y = -h / 2 + h * k / 16.0
            x = abs(y) * (w / h)
            _linea(DB, fd, v, -w / 2, y, -x, y)
            _linea(DB, fd, v, x, y, w / 2, y)
    elif nombre in ("IS Ventilacion", "IS Columna AF", "IS Desague de piso", "IS Bajante pluvial"):
        _circulo(DB, fd, v, 0, 0, s)
    elif nombre == "IS Bajante AR":
        _circulo(DB, fd, v, 0, 0, s)
        _relleno(DB, fd, v, s)
    elif nombre == "IS Calentador":
        _circulo(DB, fd, v, 0, 0, s)
        for k in range(-3, 4):                       # rayado a 45 grados
            c = k * s / 3.5
            # recta x - y = c cortada por el circulo
            d = abs(c) / math.sqrt(2.0)
            if d >= s:
                continue
            m = math.sqrt(s * s - d * d)
            px, py = c / 2.0, -c / 2.0
            ux, uy = 1 / math.sqrt(2.0), 1 / math.sqrt(2.0)
            _linea(DB, fd, v, px - ux * m, py - uy * m, px + ux * m, py + uy * m)
    elif nombre == "IS Valvula":
        _circulo(DB, fd, v, 0, 0, s)
        _linea(DB, fd, v, -s, 0, s, 0)
        _linea(DB, fd, v, 0, -s, 0, s)
        _relleno(DB, fd, v, s, 0.0, math.pi / 2)             # cuartos opuestos negros
        _relleno(DB, fd, v, s, -math.pi, -math.pi / 2)
    elif nombre == "IS Salida":
        _circulo(DB, fd, v, 0, 0, s)                 # el trazo «—» es la propia tuberia


def crear(app, DB, carpeta, version=None):
    """Crea (o reutiliza) las .rfa en `carpeta`. Devuelve {nombre: ruta}."""
    version = version or app.VersionNumber
    if not os.path.isdir(carpeta):
        os.makedirs(carpeta)
    rutas = {}
    for nombre, s in FAMILIAS.items():
        ruta = os.path.join(carpeta, nombre + ".rfa")
        rutas[nombre] = ruta
        if os.path.isfile(ruta):
            continue
        fd = app.NewFamilyDocument(PLANTILLA % version)
        vista = [x for x in DB.FilteredElementCollector(fd).OfClass(DB.ViewPlan) if not x.IsTemplate][0]
        t = DB.Transaction(fd, "simbolo")
        t.Start()
        try:
            _dibujar(nombre, DB, fd, vista, s)
            fd.FamilyManager.NewType(nombre.replace("IS ", ""))
            try:
                fd.OwnerFamily.get_Parameter(DB.BuiltInParameter.ALL_MODEL_DESCRIPTION).Set("Pascore IS " + VERSION)
            except Exception:
                pass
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


VERSION = "v3"     # cambia cuando cambia el dibujo de un simbolo: fuerza la recarga


def carpeta(app):
    return os.path.join(os.environ.get("APPDATA", ""), "Pascore", "familias", app.VersionNumber, "IS", VERSION)


def _sobrescribir(DB):
    class Sobrescribir(DB.IFamilyLoadOptions):
        def OnFamilyFound(self, familyInUse, overwriteParameterValues):
            overwriteParameterValues.Value = True
            return True

        def OnSharedFamilyFound(self, sharedFamily, familyInUse, source, overwriteParameterValues):
            source.Value = DB.FamilySource.Family
            overwriteParameterValues.Value = True
            return True
    return Sobrescribir()


def cargar(doc, DB, rutas):
    """Carga las familias (dentro de una transaccion). {nombre: FamilySymbol activo}.
    Si la familia ya esta en el proyecto pero de otra VERSION del dibujo, se recarga."""
    import clr
    simbolos = {}
    marca = "Pascore IS " + VERSION
    for nombre, ruta in rutas.items():
        fam = None
        for f in DB.FilteredElementCollector(doc).OfClass(DB.Family):
            if f.Name == nombre:
                fam = f
                break
        if fam is not None:
            p = fam.get_Parameter(DB.BuiltInParameter.ALL_MODEL_DESCRIPTION)
            actual = p.AsString() if p else None
            if actual != marca:
                ref = clr.Reference[DB.Family]()
                if doc.LoadFamily(ruta, _sobrescribir(DB), ref):
                    fam = ref.Value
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
