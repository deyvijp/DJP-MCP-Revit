# -*- coding: utf-8 -*-
"""Reglas de la instalacion sanitaria de una vivienda (Python puro).

Dos fuentes, y se cita cual:
  R-008 del MOPC (Reglamento para el diseno y la construccion de instalaciones
  sanitarias en edificaciones, 2010) para los minimos obligatorios, y el juego de
  referencia del estudio (conocimiento paises/do/instalaciones-sanitarias.md y
  convenciones-sanitarias-edificio.md) para diametros, siglas y forma de dibujar.
Lo que no fija ninguno de los dos va marcado CRITERIO DEL ESTUDIO.

Aqui no hay Revit: entra la lista de aparatos ya volcada (familia, posicion,
habitacion) y sale que lleva cada uno y como se agrupa. Se prueba con unittest.
"""
import math
import re

# Abreviaturas del MOPC (R-008 Art. 127 y Anexo 1 h «Leyenda»); la lavadora no esta
# en esa leyenda y se toma de las plantas del mismo anexo («La»).
SIGLA = {"inodoro": "I", "lavamanos": "Lm", "ducha": "DU", "banera": "BA", "fregadero": "Fr",
         "lavadora": "La", "lavadero": "Lv", "desague_piso": "DP", "vertedero": "Vo"}
NOMBRE = {"inodoro": "INODORO DE TANQUE", "lavamanos": "LAVAMANO", "ducha": "DUCHA", "banera": "BA\xd1ERA",
          "fregadero": "FREGADERO", "lavadora": "LAVADORA", "lavadero": "LAVADERO",
          "desague_piso": "DESAG\xdcE DE PISO", "vertedero": "VERTEDERO"}

# Diametros del cuadro «Informacion de aparatos sanitarios» del estudio, en pulgadas.
# El R-008 exige Ø4" para inodoros y Ø2" para el resto de aparatos (Art. 129 y
# Tabla 17); la alimentacion de 1/2" es la nota 3 del juego y el Art. 3 del R-008.
APARATOS = {
    "inodoro":    {"af": '1/2"', "ac": None,   "ar": '4"', "trampa": "INT."},
    "lavamanos":  {"af": '1/2"', "ac": '1/2"', "ar": '2"', "trampa": '1 1/2"'},
    "ducha":      {"af": '1/2"', "ac": '1/2"', "ar": '2"', "trampa": '2"'},
    "banera":     {"af": '1/2"', "ac": '1/2"', "ar": '2"', "trampa": '2"'},
    "fregadero":  {"af": '1/2"', "ac": '1/2"', "ar": '2"', "trampa": '1 1/2"'},
    "lavadora":   {"af": '1/2"', "ac": '1/2"', "ar": '2"', "trampa": '2"'},
    "lavadero":   {"af": '1/2"', "ac": None,   "ar": '2"', "trampa": '1 1/2"'},
    "desague_piso": {"af": None, "ac": None,   "ar": '2"', "trampa": "INT."},
}

# Como se reconoce cada aparato por el nombre de su familia en el modelo
# El orden importa: «Fregadero de cocina - 2 lavabos normales» lleva la palabra
# lavabo, y «Fregadero de bano» es un lavamanos. Primero lo especifico.
CLAVES = (
    ("inodoro", ("toilet", "inodoro", "wc", "water closet", "sanitario")),
    ("fregadero", ("fregadero de cocina", "kitchen sink", "fregadero - cocina")),
    ("lavadora", ("washer", "lavadora", "washing")),
    ("lavadero", ("lavadero", "laundry sink", "utility sink")),
    ("banera", ("banera", "bathtub", "tub")),
    ("ducha", ("shower", "ducha", "duscho")),
    ("lavamanos", ("lavamanos", "lavabo", "basin", "sink - wall", "fregadero de bano")),
)

# Red: material y diametro de cada tramo (notas 1, 2, 4 y 5 del juego de Casa Samuel)
RED = {
    "af": {"material": "PVC sch 40", "derivacion": '1/2"', "ramal": '3/4"', "columna": '1"',
           "llenado": '1"', "nota": "R-008: alimentacion de aparatos en 1/2\" (Art. 3)"},
    "ac": {"material": "CPVC", "derivacion": '1/2"', "ramal": '3/4"', "columna": '3/4"'},
    "ar": {"material": "PVC SDR-41", "aparato": '2"', "inodoro": '4"', "colector": '4"',
           "pendiente": 2.0, "nota": "R-008: pendiente minima 2 % o 0.60 m/s; colectora SDR-41"},
    "v":  {"material": "PVC SDR-41", "columna": '3"', "sobre_techo_m": 0.35,
           "nota": "R-008: ventilacion Ø3\" y 35 cm sobre el techo (Art. 130 e, Tabla 19)"},
    "bp": {"material": "PVC SDR-41", "bajante": '3"', "pendiente_techo": 1.0,
           "nota": "R-008 Art. 119: pluvial Ø3\" minimo"},
    "gas": {"material": "poliflex 15 mm en PEAD 20 mm", "derivacion": '1/2"'},
}

# Registros y trampa de grasa (R-008 Art. 133-135)
REGISTRO = {"lado_m": 0.60, "cada_m": 15.0, "interior_min_m": 0.50,
            "nota": "Art. 133: en cada cambio de direccion, cada 15 m y antes de la acometida"}
TRAMPA = {"largo_m": 1.00, "ancho_m": 0.80, "hondo_m": 1.00, "max_del_fregadero_m": 5.00,
          "nota": "Art. 135: minimo 1.00 x 0.80 x 1.00 m y a no mas de 5 m del fregadero"}

# Cisterna (R-008 Art. 54-59) — el volumen sale de la dotacion, no del ojo
DOTACION_L_HAB_DIA = 300.0      # Tabla 2: viviendas 250-300 l/hab/dia (se usa el alto)
HAB_POR_DORMITORIO = 2.0        # CRITERIO DEL ESTUDIO
DIAS_CISTERNA = 2.0             # Art. 55: al menos 2 dias del consumo medio
LITROS_POR_GALON = 3.785


def _plano(nombre):
    n = (nombre or "").lower()
    for a, b in (("\xe1", "a"), ("\xe9", "e"), ("\xed", "i"), ("\xf3", "o"), ("\xfa", "u"), ("\xf1", "n")):
        n = n.replace(a, b)
    return n


# Piezas que llevan la palabra del aparato pero no son aparatos: la mampara de la
# ducha («Shower-screens ... Slider-door-shower») contaba como una segunda ducha.
NO_SON = ("screen", "mampara", "door", "puerta", "grab bar", "barra", "accesorio")


def clase_de(familia):
    """Que aparato es, por el nombre de la familia del modelo. None si no lo es."""
    n = _plano(familia)
    if any(k in n for k in NO_SON):
        return None
    for clase, claves in CLAVES:
        if any(k in n for k in claves):
            return clase
    return None


def ficha(clase):
    """Lo que lleva ese aparato: agua fria, caliente, desague y trampa."""
    return dict(APARATOS.get(clase, APARATOS["desague_piso"]), clase=clase, sigla=SIGLA.get(clase, ""))


def aparatos(instancias):
    """[{"familia", "x", "y", "habitacion", "nivel"}] -> la misma lista con clase,
    sigla y diametros. Los que no son aparatos sanitarios se descartan."""
    fuera = []
    for i in instancias:
        clase = clase_de(i.get("familia", ""))
        if clase is None:
            continue
        f = ficha(clase)
        d = dict(i)
        d.update(f)
        fuera.append(d)
    return fuera


def desagues_de_piso(habitaciones):
    """Un desague de piso por bano y por lavado (CRITERIO DEL ESTUDIO: el juego de
    referencia dibuja DP en banos, lavado y cuarto de bomba)."""
    fuera = []
    for h in habitaciones:
        n = _plano(h["nombre"])
        if any(k in n for k in ("bano", "w.c", "lavado", "bomba")):
            x0, y0, x1, y1 = h["caja"]
            f = ficha("desague_piso")
            f.update({"x": (x0 + x1) / 2.0, "y": (y0 + y1) / 2.0, "habitacion": h["nombre"],
                      "nivel": h.get("nivel"), "familia": "desague de piso"})
            fuera.append(f)
    return fuera


def ventilaciones(aparatos_lista):
    """Columna de ventilacion por nucleo humedo: una por habitacion con inodoro.

    R-008 Art. 130 e: toda columna sube hasta 35 cm sobre el techo; Tabla 19:
    Ø3\" para 1-3 aparatos en edificios de 1 a 4 niveles.
    """
    por_hab = {}
    for a in aparatos_lista:
        if a.get("clase") == "inodoro":
            por_hab.setdefault((a.get("nivel"), a.get("habitacion")), []).append(a)
    fuera = []
    for (nivel, hab), lista in sorted(por_hab.items(), key=lambda kv: str(kv[0])):
        x = sum(a["x"] for a in lista) / len(lista)
        y = sum(a["y"] for a in lista) / len(lista)
        fuera.append({"tipo": "ventilacion", "sigla": "CV", "diametro": RED["v"]["columna"],
                      "x": x, "y": y, "habitacion": hab, "nivel": nivel,
                      "altura_sobre_techo_m": RED["v"]["sobre_techo_m"]})
    return fuera


def volumen_cisterna(habitaciones):
    """Volumen minimo de la cisterna por la dotacion (R-008 Tabla 2 y Art. 55)."""
    dormitorios = len([h for h in habitaciones if re.search(r"(^|[^a-z])(dormitorio|habitacion|recamara)", _plano(h["nombre"]))])
    personas = max(2.0, dormitorios * HAB_POR_DORMITORIO)
    litros = personas * DOTACION_L_HAB_DIA * DIAS_CISTERNA
    return {"dormitorios": dormitorios, "personas": personas, "litros": round(litros),
            "galones": int(round(litros / LITROS_POR_GALON / 100.0) * 100),
            "nota": "R-008 Art. 55: volumen >= 2 dias del consumo medio; dotacion 300 l/hab/dia (Tabla 2)"}


def trampa_de_grasa(aparatos_lista):
    """Donde va la trampa: pegada al fregadero mas cercano a la salida, con sus
    medidas minimas (Art. 135). Devuelve None si la casa no tiene fregadero."""
    fregaderos = [a for a in aparatos_lista if a.get("clase") == "fregadero"]
    if not fregaderos:
        return None
    f = fregaderos[0]
    d = dict(TRAMPA)
    d.update({"sigla": "TG", "x": f["x"], "y": f["y"], "habitacion": f.get("habitacion"),
              "nivel": f.get("nivel"), "desde": "fregadero"})
    return d


def resumen(aparatos_lista, habitaciones):
    """Lo que hace falta para la lamina: cuentas por aparato y por diametro."""
    cuenta = {}
    for a in aparatos_lista:
        cuenta[a["clase"]] = cuenta.get(a["clase"], 0) + 1
    unidades_ar = {}
    for a in aparatos_lista:
        unidades_ar[a["ar"]] = unidades_ar.get(a["ar"], 0) + 1
    return {"aparatos": cuenta, "desagues_por_diametro": unidades_ar,
            "ventilaciones": len(ventilaciones(aparatos_lista)),
            "cisterna": volumen_cisterna(habitaciones)}


def diametro_af(n_aparatos):
    """Diametro de un tramo de agua fria por los aparatos que alimenta: 1/2" la
    derivacion de 1 o 2 (R-008 Art. 3 y nota 3 del juego), 3/4" de 3 en adelante
    (nota 3 del juego) y 1" desde 10 (CRITERIO DEL ESTUDIO: la columna del juego es 1")."""
    if n_aparatos >= 10:
        return RED["af"]["columna"]
    if n_aparatos >= 3:
        return RED["af"]["ramal"]
    return RED["af"]["derivacion"]


# R-008 Tablas 15 y 16, columna de 100 mm/h: la nota de la Tabla 15 manda usar la
# precipitacion de 4 pulgadas por hora. Area de techo proyectada en m2.
LLUVIA_MM_H = 100
BAJANTE_PLUVIAL_M2 = (('3"', 204), ('4"', 427), ('6"', 1254), ('8"', 2694))
COLECTOR_PLUVIAL_M2 = {
    1.0: (('3"', 76), ('4"', 167), ('6"', 497), ('8"', 1068)),
    2.0: (('3"', 108), ('4"', 246), ('5"', 438), ('6"', 701), ('8"', 1514)),
    4.0: (('3"', 153), ('4"', 349), ('5"', 621), ('6"', 994), ('8"', 2137)),
}


def bajante_pluvial(area_m2):
    """Diametro del bajante pluvial para esa area de techo (Tabla 15, min. 3" Art. 119)."""
    for d, tope in BAJANTE_PLUVIAL_M2:
        if area_m2 <= tope:
            return d
    return None


def colector_pluvial(area_m2, pendiente=2.0):
    """Diametro del colector pluvial horizontal (Tabla 16, min. 3" Art. 119)."""
    for d, tope in COLECTOR_PLUVIAL_M2[pendiente]:
        if area_m2 <= tope:
            return d
    return None


def bajantes_de_techo(caja, area_m2, retiro=0.15):
    """Bajantes pluviales en las cuatro esquinas del techo, como el ejemplo del
    R-008 (Anexo 1 g), cada uno con su cuarto del area y su diametro (Tabla 15)."""
    x0, y0, x1, y1 = caja
    n = 4
    parte = area_m2 / n
    d = bajante_pluvial(parte)
    return [{"x": x, "y": y, "area_m2": parte, "diametro": d}
            for x, y in ((x0 + retiro, y0 + retiro), (x1 - retiro, y0 + retiro),
                         (x1 - retiro, y1 - retiro), (x0 + retiro, y1 - retiro))]
