# -*- coding: utf-8 -*-
"""Cuadro de cargas y memoria de calculo segun el R-003 (Python puro).

El juego de referencia del estudio NO trae cuadro de cargas ni memoria de caida
de tension, y el R-003 los exige para legalizar (Art. 1.4: «detalles de paneles y
memorias sobre caida de voltaje y calculos de demanda maxima»). Aqui se calculan
con los valores del propio reglamento:

  Alumbrado general      30 W/m2 sobre el area construida sin terrazas abiertas
                         ni garaje (Tabla 4.2, fila «Viviendas que no sean Hoteles»)
  Factor de demanda      100 % los primeros 2 500 W y 35 % de 2 501 a 100 000 W
                         (Tabla 4.7, fila «Viviendas o Residencias»)
  Utensilios pequenos    1 500 W por cada circuito de 2 hilos de 20 A (4.3.6)
  Salida general         150 VA (4.1.3)
  Ramal                  carga <= 80 % de su capacidad (2.8); calibres de la Tabla 4.4
  Caida de tension       3 % alimentador + 3 % ramal, 5 % total (3.1.4)
  Acometida              >= 60 A 3 hilos con 6 o mas ramales; >= 100 A si la carga
                         calculada llega a 10 kW (5.5.2.1)

Lo que el R-003 no fija (la formula de caida, por ejemplo) se calcula con la
expresion clasica y se dice que es criterio del estudio.
"""

# Tabla 4.4: capacidad del ramal -> calibre de cobre
CALIBRE = ((15, "No. 14"), (20, "No. 12"), (30, "No. 10"), (40, "No. 8"), (50, "No. 6"))
VA_SALIDA = 150.0          # 4.1.3
W_UTENSILIOS = 1500.0      # 4.3.6
W_M2 = 30.0                # Tabla 4.2
V_RAMAL = 120.0
V_ACOMETIDA = 240.0
# resistividad del cobre a 75 C, ohm*mm2/m, y seccion por calibre AWG (mm2)
RHO_CU = 0.0214
SECCION = {"No. 14": 2.08, "No. 12": 3.31, "No. 10": 5.26, "No. 8": 8.37, "No. 6": 13.3}
# cargas tipicas de los equipos de 240 V (CRITERIO DEL ESTUDIO: el R-003 remite a
# la placa del aparato; se usan valores de catalogo corrientes en RD)
W_EQUIPO = {"estufa": 8000.0, "calentador": 4500.0, "secadora": 5000.0, "aa": 1800.0}


def calibre_para(amperios):
    for cap, cal in CALIBRE:
        if amperios <= cap * 0.8:          # 2.8: la carga no pasa del 80 % del ramal
            return cap, cal
    return CALIBRE[-1]


def demanda_alumbrado(watts):
    """Tabla 4.7: 100 % hasta 2 500 W, 35 % de 2 501 a 100 000 W, 25 % por encima."""
    if watts <= 2500:
        return watts
    if watts <= 100000:
        return 2500 + (watts - 2500) * 0.35
    return 2500 + 97500 * 0.35 + (watts - 100000) * 0.25


def circuitos(salidas, area_m2, utensilios=2):
    """Filas del cuadro de cargas a partir de las salidas dibujadas.

    `salidas` = [{"circuito": 1, "tipo": "luz_techo"|"toma"|..., "habitacion": ...}]
    Devuelve [{"circuito", "descripcion", "salidas", "carga_w", "amperios",
               "polos", "breaker", "calibre"}]
    """
    por_circ = {}
    for s in salidas:
        c = s.get("circuito")
        if not c:
            continue
        por_circ.setdefault(c, []).append(s)
    luces_totales = sum(1 for s in salidas if s.get("tipo") in ("luz_techo", "abanico", "luz_pared"))
    w_alumbrado = W_M2 * area_m2
    filas = []
    for c in sorted(por_circ):
        lista = por_circ[c]
        tipos = set(s.get("tipo") for s in lista)
        n = len(lista)
        if tipos & set(("luz_techo", "abanico", "luz_pared", "interruptor")):
            # el alumbrado general se reparte entre sus circuitos por numero de salidas
            luces = len([s for s in lista if s.get("tipo") != "interruptor"])
            carga = w_alumbrado * (luces / float(luces_totales or 1))
            desc = "Alumbrado"
            polos = 1
        elif tipos & set(("toma_240",)):
            clase = [s.get("clase") for s in lista if s.get("clase")]
            carga = sum(W_EQUIPO.get(k, 1800.0) for k in clase) or 1800.0
            desc = ", ".join(sorted(set(k.capitalize() for k in clase))) or "Equipo 240 V"
            polos = 2
        elif tipos & set(("toma_lavadora",)):
            carga = W_UTENSILIOS
            desc = "Lavadora / secadora (circuito propio, 4.2.2)"
            polos = 1
        elif tipos & set(("toma_meseta", "toma_gfci")) and any(s.get("habitacion", "").lower().startswith(("cocina",)) for s in lista):
            carga = W_UTENSILIOS
            desc = "Utensilios peque\xf1os cocina (4.3.6)"
            polos = 1
        else:
            carga = n * VA_SALIDA
            desc = "Tomacorrientes generales"
            polos = 1
        v = V_ACOMETIDA if polos == 2 else V_RAMAL
        amp = carga / v
        cap, cal = calibre_para(amp)
        filas.append({"circuito": c, "descripcion": desc, "salidas": n, "carga_w": round(carga),
                      "amperios": round(amp, 1), "polos": polos, "breaker": "%d/%d" % (cap, polos),
                      "calibre": cal, "voltaje": v})
    return filas


def demanda(filas, area_m2, utensilios=2):
    """Demanda maxima de la vivienda (4.3 y Tabla 4.7) y acometida que exige."""
    w_alumbrado = W_M2 * area_m2
    w_utensilios = W_UTENSILIOS * utensilios
    w_equipos = sum(f["carga_w"] for f in filas if f["polos"] == 2)
    w_tomas = sum(f["carga_w"] for f in filas if f["polos"] == 1 and f["descripcion"] == "Tomacorrientes generales")
    base = w_alumbrado + w_utensilios + w_tomas
    con_demanda = demanda_alumbrado(base) + w_equipos
    amp = con_demanda / V_ACOMETIDA
    acometida = 100 if con_demanda >= 10000 else 60
    return {"area_m2": round(area_m2, 1), "alumbrado_w": round(w_alumbrado), "utensilios_w": round(w_utensilios),
            "tomas_w": round(w_tomas), "equipos_240_w": round(w_equipos), "suma_w": round(base + w_equipos),
            "demanda_w": round(con_demanda), "amperios": round(amp, 1), "acometida_a": acometida,
            "nota": "Acometida %d A, 3 hilos (R-003 5.5.2.1: >= 100 A cuando la carga calculada llega a 10 kW)" % acometida}


def caida(largo_m, amperios, calibre, voltaje=120.0, hilos=2):
    """Caida de tension de un tramo. FORMULA CLASICA (el R-003 fija el limite,
    3 % ramal + 3 % alimentador y 5 % total, pero no da la formula: 3.1.4)."""
    s = SECCION.get(calibre, 3.31)
    dv = hilos * RHO_CU * largo_m * amperios / s
    return {"volt": round(dv, 2), "por_ciento": round(100.0 * dv / voltaje, 2),
            "cumple": (100.0 * dv / voltaje) <= 3.0}
