# -*- coding: utf-8 -*-
"""Simbolos sanitarios del estudio como componentes de detalle (IronPython, en Revit).

La leyenda de Casa Samuel y del edificio de 3 niveles dibuja en planta: registro
(RI), trampa de grasa (TG), columna de ventilacion (CV, punto), bajante de agua
residual (BD, circulo medio relleno), desague de piso (DP, cuadrado con cruz),
calentador (circulo con T), valvula de paso (dos triangulos), columna de agua fria
(CAF) y bajante pluvial (BP). Son simbolos de dibujo, no equipos del modelo: se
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

# nombre -> tamano del simbolo en metros (a escala real: se ve igual a 1:50 que en obra)
FAMILIAS = {
    "IS Registro": 0.60,
    "IS Trampa de grasa": 1.00,
    "IS Ventilacion": 0.08,
    "IS Bajante AR": 0.10,
    "IS Desague de piso": 0.15,
    "IS Calentador": 0.25,
    "IS Valvula": 0.12,
    "IS Columna AF": 0.07,
    "IS Bajante pluvial": 0.08,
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


def _dibujar(nombre, DB, fd, v, s):
    if nombre == "IS Registro":
        _rect(DB, fd, v, s, s)
        _rect(DB, fd, v, s * 0.72, s * 0.72)             # tapa
    elif nombre == "IS Trampa de grasa":
        _rect(DB, fd, v, s, s * 0.8)
        _rect(DB, fd, v, s * 0.8, s * 0.6)
        _linea(DB, fd, v, -s * 0.1, -s * 0.3, -s * 0.1, s * 0.3)   # tabique interior
    elif nombre == "IS Ventilacion":
        _circulo(DB, fd, v, 0, 0, s)
        for k in range(8):                               # "relleno" con radios
            a = k * math.pi / 4
            _linea(DB, fd, v, 0, 0, s * math.cos(a), s * math.sin(a))
    elif nombre == "IS Bajante AR":
        _circulo(DB, fd, v, 0, 0, s)
        for k in range(1, 6):                            # medio circulo rayado
            y = -s + s * k / 6.0
            x = math.sqrt(max(0.0, s * s - y * y))
            _linea(DB, fd, v, 0, y, x, y)
        _linea(DB, fd, v, 0, -s, 0, s)
    elif nombre == "IS Desague de piso":
        _rect(DB, fd, v, s, s)
        _circulo(DB, fd, v, 0, 0, s * 0.35)
        _linea(DB, fd, v, -s * 0.35, 0, s * 0.35, 0)
        _linea(DB, fd, v, 0, -s * 0.35, 0, s * 0.35)
    elif nombre == "IS Calentador":
        _circulo(DB, fd, v, 0, 0, s)
        _circulo(DB, fd, v, 0, 0, s * 0.8)
        _linea(DB, fd, v, -s * 0.35, s * 0.35, s * 0.35, s * 0.35)   # la T
        _linea(DB, fd, v, 0, s * 0.35, 0, -s * 0.4)
    elif nombre == "IS Valvula":
        _linea(DB, fd, v, -s, -s * 0.6, -s, s * 0.6)
        _linea(DB, fd, v, s, -s * 0.6, s, s * 0.6)
        _linea(DB, fd, v, -s, -s * 0.6, s, s * 0.6)
        _linea(DB, fd, v, -s, s * 0.6, s, -s * 0.6)
    elif nombre == "IS Columna AF":
        _circulo(DB, fd, v, 0, 0, s)
    elif nombre == "IS Bajante pluvial":
        _circulo(DB, fd, v, 0, 0, s)
        _linea(DB, fd, v, -s, 0, s, 0)
        _linea(DB, fd, v, 0, -s, 0, s)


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
    """Carga las familias (dentro de una transaccion). {nombre: FamilySymbol activo}."""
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
