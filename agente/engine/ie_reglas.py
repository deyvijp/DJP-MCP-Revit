# -*- coding: utf-8 -*-
"""Reglas para colocar la instalacion electrica de una vivienda (Python puro).

Vienen de dos sitios y se cita cual: el R-003 del MOPC (Parte I) para los minimos
obligatorios y el juego de referencia del estudio (convenciones-electricas.md)
para la forma de dibujar. Los valores que no fija ninguno de los dos se marcan
como CRITERIO DEL ESTUDIO.

Entrada: habitaciones y puertas ya en metros (dump de Revit). Salida: listas de
salidas por habitacion con posicion, tipo, altura y circuito. Sin Revit aqui,
para poder probarlo con unittest.
"""
import math
import re

# Alturas de montaje de la leyenda del estudio (convenciones-electricas.md, seccion 2)
ALTURA = {
    "luz_techo": None,          # en el techo: altura de la habitacion
    "abanico": None,
    "luz_pared": 1.90,          # CRITERIO DEL ESTUDIO (la leyenda no da altura al aplique)
    "interruptor": 1.20,
    "toma": 0.30,
    "toma_meseta": 1.05,
    "toma_gfci": 1.05,
    "toma_nevera": 0.30,
    "toma_wp": 0.30,
    "toma_lavadora": 0.30,
    "toma_240": 0.30,
    "extractor": 1.60,
    "aa": 2.50,
    "panel": 1.70,              # convenciones: 1.70/1.75 (dudoso en la lamina); se toma 1.70
}

# Como se llama cada cosa en las plantas (nombres del estudio, en minusculas y sin acentos)
CIRCULACION = ("pasillo", "vestibulo", "hall", "antesala", "recibidor", "entrada", "distribuidor",
               "corredor", "lobby", "galeria", "escalera")
DORMITORIO = ("dormitorio", "habitacion", "recamara", "cuarto", "alcoba")
SALA = ("sala", "estar", "family", "living")
COMEDOR = ("comedor",)
COCINA = ("cocina",)
BANO = ("bano", "w.c", "wc", "aseo", "sanitario")
CLOSET = ("closet", "vestidor", "walk", "despensa", "deposito", "almacen")
LAVADO = ("lavado", "lavanderia", "laundry")
PASO_LUZ = 3.5      # CRITERIO DEL ESTUDIO: separacion maxima entre luces de techo
EXTERIOR = ("terraza", "balcon", "galeria exterior", "patio", "marquesina", "porche", "jardin")


def _plano(nombre):
    n = (nombre or "").lower()
    for a, b in (("\xe1", "a"), ("\xe9", "e"), ("\xed", "i"), ("\xf3", "o"), ("\xfa", "u"), ("\xf1", "n")):
        n = n.replace(a, b)
    return n


def tipo_de(nombre):
    """Tipo de espacio por palabra completa al inicio de palabra: "Antesala" es
    circulacion, no sala (fallo visto en Casa 4).

    En los nombres compuestos del estudio («RECIBIDOR / SALA / COMEDOR», «COCINA
    CALIENTE / LAVADO») manda la estancia de estar, no la primera palabra: ese
    salon de 72 m2 salia como circulacion y se quedaba sin abanico.
    """
    n = _plano(nombre)
    orden = ((BANO, "bano"), (COCINA, "cocina"), (LAVADO, "lavado"), (CLOSET, "closet"),
             (CIRCULACION, "circulacion"), (DORMITORIO, "dormitorio"), (SALA, "sala"),
             (COMEDOR, "comedor"), (EXTERIOR, "exterior"))
    encontrados = [e for grupo, e in orden if any(re.search(r"(^|[^a-z])" + re.escape(p), n) for p in grupo)]
    for preferido in ("sala", "dormitorio", "cocina", "comedor"):
        if preferido in encontrados:
            return preferido
    return encontrados[0] if encontrados else "otro"


# --------------------------------------------------------------------------
# Luminarias
# --------------------------------------------------------------------------

def luminarias(hab):
    """Salidas de luz de una habitacion: lista de dict(tipo, x, y).

    R-003 2.11: al menos una salida de alumbrado con interruptor en cada salon
    habitable, pasillo, escalera y garaje. El estudio pone abanico con luz en
    dormitorios y sala, apliques en banos, y reparte luces de techo en los
    espacios largos (convenciones-electricas.md 3.4).
    """
    t = tipo_de(hab["nombre"])
    x0, y0, x1, y1 = hab["caja"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    w, h = x1 - x0, y1 - y0
    largo, corto = max(w, h), min(w, h)
    salidas = []
    if t in ("dormitorio", "sala"):
        salidas.append({"tipo": "abanico", "x": cx, "y": cy})
        if hab["area_m2"] > 25:      # sala grande: abanico al centro y luces de techo alrededor
            for i in range(int(math.ceil(w / (PASO_LUZ * 1.3)))):
                for j in range(int(math.ceil(h / (PASO_LUZ * 1.3)))):
                    lx, ly = x0 + w * (i + 0.5) / max(1, int(math.ceil(w / (PASO_LUZ * 1.3)))), y0 + h * (j + 0.5) / max(1, int(math.ceil(h / (PASO_LUZ * 1.3))))
                    if math.hypot(lx - cx, ly - cy) > 1.5:
                        salidas.append({"tipo": "luz_techo", "x": lx, "y": ly})
    elif t == "bano":
        salidas.append({"tipo": "luz_techo", "x": cx, "y": cy})
        salidas.append({"tipo": "luz_pared", "x": cx, "y": cy, "sobre_lavabo": True})
    elif t == "exterior":
        salidas.append({"tipo": "luz_techo", "x": cx, "y": cy, "wp": True})
    else:
        # CRITERIO DEL ESTUDIO: una luz cada ~3.5 m. En planta abierta (los dos lados
        # largos) una rejilla, no una fila: el salon-comedor de 72 m2 de Plantation
        # salia con una sola hilera de luces.
        nx = int(math.ceil(w / PASO_LUZ)) if w > PASO_LUZ else 1
        ny = int(math.ceil(h / PASO_LUZ)) if h > PASO_LUZ else 1
        if t not in ("circulacion",) and hab["area_m2"] <= 14 and largo / max(corto, 0.1) <= 2.2:
            nx = ny = 1
        for i in range(nx):
            for j in range(ny):
                salidas.append({"tipo": "luz_techo", "x": x0 + w * (i + 0.5) / nx, "y": y0 + h * (j + 0.5) / ny})
    return salidas


# --------------------------------------------------------------------------
# Interruptores
# --------------------------------------------------------------------------

def puerta_principal(hab, puertas):
    """La puerta por la que se entra: la que viene de una circulacion; si no, la primera."""
    mias = [p for p in puertas if p.get("a") == hab["nombre"] or p.get("de") == hab["nombre"]]
    if not mias:
        return None
    for p in mias:
        otra = p["de"] if p.get("a") == hab["nombre"] else p.get("a")
        if otra and tipo_de(otra) == "circulacion":
            return p
    for p in mias:
        if p.get("a") == hab["nombre"]:
            return p
    return mias[0]


def interruptor(hab, puerta, separacion=0.20, fondo=0.12):
    """Posicion del interruptor: dentro de la habitacion, del lado del pomo, a
    `separacion` del marco y pegado al muro (convencion universal; el estudio lo
    dibuja asi en todas las plantas). Devuelve dict(x, y, giro) o None.

    La puerta trae `x, y` (eje del muro), `ancho`, `frente` (hacia donde abre =
    hacia la habitacion a la que sirve) y `mano` (del eje hacia el lado del pomo).
    """
    if not puerta:
        return None
    fx, fy = puerta["frente"]
    mx, my = puerta["mano"]
    # FacingOrientation no apunta siempre a ToRoom (comprobado en Casa 4): se mira
    # geometricamente de que lado del muro queda nuestra habitacion
    x0, y0, x1, y1 = hab["caja"]
    px, py = puerta["x"] + fx * 0.30, puerta["y"] + fy * 0.30
    hacia_dentro = 1.0 if (x0 - 0.05 <= px <= x1 + 0.05 and y0 - 0.05 <= py <= y1 + 0.05) else -1.0
    if tipo_de(hab["nombre"]) == "exterior":
        hacia_dentro = -hacia_dentro      # la luz de fuera se enciende desde dentro
    d = puerta["ancho"] / 2.0 + separacion
    x = puerta["x"] + mx * d + fx * hacia_dentro * fondo
    y = puerta["y"] + my * d + fy * hacia_dentro * fondo
    # el simbolo lleva su rayita hacia -Y en la familia: girarlo para que apunte al muro
    giro = math.atan2(-fy * hacia_dentro, -fx * hacia_dentro) + math.pi / 2
    return {"x": x, "y": y, "giro": giro, "puerta": puerta.get("id")}


MAX_SALIDAS = 9            # R-003: 150 VA por salida (4.1.3) y ramal de 15 A al 80 % (2.8) = 1440 VA
SALIDAS_POR_CIRCUITO = 8   # CRITERIO DEL ESTUDIO; el R-003 da 150 VA por salida y el ramal
                           # de 15 A al 80 % admite 1440 VA -> 9 salidas como maximo


def lugar_del_panel(habitaciones, puertas):
    """Donde va el panel: lavado, si no cocina, si no la circulacion mas grande
    (CRITERIO DEL ESTUDIO: en el juego de referencia los paneles van en la zona
    de servicio / entrada de cada apartamento). Pegado al lado de la caja mas
    alejado de las puertas de ese espacio. Devuelve dict(x, y, giro, habitacion)."""
    for tipo in ("lavado", "cocina", "circulacion"):
        cand = [h for h in habitaciones if tipo_de(h["nombre"]) == tipo]
        if cand:
            hab = max(cand, key=lambda h: h["area_m2"])
            break
    else:
        hab = max(habitaciones, key=lambda h: h["area_m2"])
    x0, y0, x1, y1 = hab["caja"]
    lados = [((x0 + 0.12, (y0 + y1) / 2), -math.pi / 2), ((x1 - 0.12, (y0 + y1) / 2), math.pi / 2),
             (((x0 + x1) / 2, y0 + 0.12), 0.0), (((x0 + x1) / 2, y1 - 0.12), math.pi)]
    mias = [p for p in puertas if hab["nombre"] in (p.get("a"), p.get("de"))]
    def lejania(l):
        (x, y), _ = l
        return min([math.hypot(x - p["x"], y - p["y"]) for p in mias] or [0])
    (x, y), giro = max(lados, key=lejania)
    return {"x": x, "y": y, "giro": giro, "habitacion": hab["nombre"]}


def _centro(h):
    x0, y0, x1, y1 = h["caja"]
    return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)


def _hueco(a, b):
    """Distancia entre las cajas de dos habitaciones (0 si se tocan): mide vecindad real."""
    ax0, ay0, ax1, ay1 = a["caja"]; bx0, by0, bx1, by1 = b["caja"]
    dx = max(0.0, max(ax0, bx0) - min(ax1, bx1)); dy = max(0.0, max(ay0, by0) - min(ay1, by1))
    return math.hypot(dx, dy)


def circuitos(habitaciones, cuantas, panel_xy):
    """Reparte las habitaciones en circuitos de alumbrado compactos: se siembra
    con la habitacion mas lejana del panel que quede libre y se le suman las
    vecinas mas proximas (por hueco entre cajas) hasta SALIDAS_POR_CIRCUITO
    salidas, sin partir una habitacion. Asi cada circuito es una zona de la casa
    y los sobrantes quedan junto al panel. Numeros impares (120 V), como el estudio."""
    px, py = panel_xy
    libres = [h for h in habitaciones if cuantas.get(h["nombre"], 0) > 0]
    grupos = []
    while libres:
        semilla = max(libres, key=lambda r: math.hypot(_centro(r)[0] - px, _centro(r)[1] - py))
        grupo = [semilla]; libres.remove(semilla); carga = cuantas[semilla["nombre"]]
        while libres:
            h = min(libres, key=lambda r: (min(_hueco(r, g) for g in grupo),
                                           math.hypot(_centro(r)[0] - _centro(semilla)[0], _centro(r)[1] - _centro(semilla)[1])))
            if carga + cuantas[h["nombre"]] > SALIDAS_POR_CIRCUITO or min(_hueco(h, g) for g in grupo) > 0.6:
                break
            grupo.append(h); libres.remove(h); carga += cuantas[h["nombre"]]
        grupos.append(grupo)
    # fundir los circuitos pequenos (menos de la mitad) con el vecino que los
    # admita sin pasar del maximo del R-003 (9 salidas a 150 VA en 15 A al 80 %)
    cambio = True
    while cambio:
        cambio = False
        grupos.sort(key=lambda g: sum(cuantas[h["nombre"]] for h in g))
        for g in grupos:
            carga = sum(cuantas[h["nombre"]] for h in g)
            if carga >= SALIDAS_POR_CIRCUITO / 2:
                continue
            otros = [o for o in grupos if o is not g and carga + sum(cuantas[h["nombre"]] for h in o) <= MAX_SALIDAS]
            if not otros:
                continue
            destino = min(otros, key=lambda o: min(_hueco(a, b) for a in g for b in o))
            destino.extend(g); grupos.remove(g); cambio = True
            break
    # numerar desde el panel hacia fuera: el circuito mas cercano es el 01
    grupos.sort(key=lambda g: min(math.hypot(_centro(h)[0] - px, _centro(h)[1] - py) for h in g))
    asignado = {}
    for k, g in enumerate(grupos):
        for h in g:
            asignado[h["nombre"]] = 1 + 2 * k
    for h in habitaciones:
        asignado.setdefault(h["nombre"], 1)
    return asignado


def lista(habitaciones, puertas, nivel=None, desde=1, lugar=None):
    """Todas las luminarias e interruptores de un nivel, con circuito, mas el panel.

    `desde`: primer numero impar de circuito (para encadenar los niveles: el 2do
    nivel sigue la numeracion del 1ro, no vuelve a empezar en 1).
    """
    habs = [h for h in habitaciones if not nivel or h.get("nivel") == nivel]
    panel = lugar or lugar_del_panel(habs, puertas)
    luces_por = dict((h["nombre"], luminarias(h)) for h in habs)
    circ = circuitos(habs, dict((n, len(l)) for n, l in luces_por.items()), (panel["x"], panel["y"]))
    if desde != 1:
        orden = sorted(set(circ.values()))
        mapa = dict((c, desde + 2 * i) for i, c in enumerate(orden))
        circ = dict((n, mapa[c]) for n, c in circ.items())
    salidas = [dict(panel, tipo="panel", altura=ALTURA["panel"], circuito=0)]
    for hab in habs:
        luces = luces_por[hab["nombre"]]
        c = circ[hab["nombre"]]
        for s in luces:
            s.update({"habitacion": hab["nombre"], "circuito": c, "altura": hab.get("alto_m") if s["tipo"] in ("luz_techo", "abanico") else ALTURA[s["tipo"]]})
            salidas.append(s)
        i = interruptor(hab, puerta_principal(hab, puertas))
        if i:
            # S sencillo enciende todas las luces del espacio; S2 (doble) solo donde hay
            # dos encendidos distintos: techo y aplique del bano (leyenda del estudio)
            i.update({"tipo": "interruptor", "habitacion": hab["nombre"], "circuito": c, "altura": ALTURA["interruptor"],
                      "vias": 2 if any(s["tipo"] == "luz_pared" for s in luces) else 1})
            salidas.append(i)
    return salidas


def arbol(puntos, raiz=None):
    """Arbol de expansion minima (Prim) sobre puntos (x, y): lista de pares (i, j).
    Es el cableado mas corto que une todas las salidas de un circuito."""
    n = len(puntos)
    if n < 2:
        return []
    dentro = {raiz if raiz is not None else 0}
    aristas = []
    while len(dentro) < n:
        mejor = None
        for i in dentro:
            for j in range(n):
                if j in dentro:
                    continue
                d = math.hypot(puntos[i][0] - puntos[j][0], puntos[i][1] - puntos[j][1])
                if mejor is None or d < mejor[0]:
                    mejor = (d, i, j)
        aristas.append((mejor[1], mejor[2]))
        dentro.add(mejor[2])
    return aristas


# --------------------------------------------------------------------------
# Tomacorrientes (R-003 2.10.1, 2.4.1, 4.2 y leyenda del estudio)
# --------------------------------------------------------------------------

PASO_TOMA = 3.0        # separacion entre tomas: el R-003 recomienda que ningun punto
                       # de pared quede a mas de 2.50 m de una (2.10.2, opcional en vivienda)
SEP_MURO = 0.06        # el simbolo se separa del muro para que se vea
MIN_SEGMENTO = 0.90    # paños mas cortos que esto no llevan toma
MIN_SEGMENTO_CORTO = 0.45  # en banos y espacios pequeños se admiten paños mas cortos
HABITABLES = ("dormitorio", "sala", "comedor", "cocina")


def _dentro(poly, x, y):
    if not poly:
        return True
    n = len(poly)
    d = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            d = not d
        j = i
    return d


def _huecos_de_puertas(seg, puertas, margen=0.15):
    """Intervalos (t0, t1) del segmento ocupados por puertas, en metros desde su inicio."""
    (ax, ay), (bx, by) = seg
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return []
    ux, uy = dx / L, dy / L
    fuera = []
    for p in puertas:
        px, py = p["x"] - ax, p["y"] - ay
        t = px * ux + py * uy                      # proyeccion sobre el segmento
        d = abs(-px * uy + py * ux)                # distancia perpendicular
        if d > 0.35 or t < -1.0 or t > L + 1.0:
            continue
        ancho = p.get("ancho") or 0.8
        fuera.append((t - ancho / 2.0 - margen, t + ancho / 2.0 + margen))
    return sorted(fuera)


def _tramos_libres(L, huecos, minimo=MIN_SEGMENTO):
    libres = []
    t = 0.0
    for h0, h1 in huecos:
        if h0 > t:
            libres.append((t, min(h0, L)))
        t = max(t, h1)
    if t < L:
        libres.append((t, L))
    return [(a, b) for a, b in libres if b - a >= minimo]


def tomacorrientes(hab, poly, puertas):
    """Tomas de una habitacion repartidas por sus paredes, sin caer en las puertas.

    R-003 2.10.1: al menos dos tomacorrientes en cocina, comedor, dormitorio y sala.
    R-003 2.4.1: las de bano y exterior son del tipo con tierra.
    El estudio ademas pone SM (sobre meseta) y GFCI a 1.05, NEV para la nevera,
    LS para lavadora/secadora y WP a la intemperie (leyenda, convenciones-electricas.md).
    """
    t = tipo_de(hab["nombre"])
    if t in ("closet",):
        return []
    x0, y0, x1, y1 = hab["caja"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if not poly or len(poly) < 3:
        poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    salidas = []
    minimo = MIN_SEGMENTO_CORTO if (t == "bano" or hab["area_m2"] < 6.0) else MIN_SEGMENTO
    segmentos = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L >= minimo:
            segmentos.append(((a, b), L))
    if not segmentos:                       # habitacion diminuta: se usa su caja
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            segmentos.append(((a, b), math.hypot(b[0] - a[0], b[1] - a[1])))
    segmentos.sort(key=lambda s: -s[1])
    for (a, b), L in segmentos:
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        if not _dentro(poly, (a[0] + b[0]) / 2 + nx * 0.25, (a[1] + b[1]) / 2 + ny * 0.25):
            nx, ny = -nx, -ny                      # la normal mira hacia dentro
        for t0, t1 in _tramos_libres(L, _huecos_de_puertas((a, b), puertas), minimo):
            largo = t1 - t0
            n = max(1, int(round(largo / PASO_TOMA)))
            for k in range(n):
                s = t0 + largo * (k + 0.5) / n
                salidas.append({"tipo": "toma", "x": a[0] + ux * s + nx * SEP_MURO,
                                "y": a[1] + uy * s + ny * SEP_MURO,
                                "giro": math.atan2(ny, nx) - math.pi / 2, "prefijo": ""})
    if t in HABITABLES and len(salidas) < 2:       # el minimo del R-003
        (a, b), L = segmentos[0]
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        if not _dentro(poly, (a[0] + b[0]) / 2 + nx * 0.25, (a[1] + b[1]) / 2 + ny * 0.25):
            nx, ny = -nx, -ny
        for f in (0.3, 0.7):
            salidas.append({"tipo": "toma", "x": a[0] + ux * L * f + nx * SEP_MURO,
                            "y": a[1] + uy * L * f + ny * SEP_MURO,
                            "giro": math.atan2(ny, nx) - math.pi / 2, "prefijo": ""})
        salidas = salidas[-2:] if len(salidas) > 2 else salidas
    # especiales por tipo de espacio
    if t == "bano":
        if not salidas:                            # paños muy cortos: una toma a media pared
            (a, b), L = segmentos[0]
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = -uy, ux
            if not _dentro(poly, (a[0] + b[0]) / 2 + nx * 0.25, (a[1] + b[1]) / 2 + ny * 0.25):
                nx, ny = -nx, -ny
            salidas = [{"tipo": "toma", "x": a[0] + ux * L * 0.5 + nx * SEP_MURO,
                        "y": a[1] + uy * L * 0.5 + ny * SEP_MURO,
                        "giro": math.atan2(ny, nx) - math.pi / 2, "prefijo": ""}]
        for s in salidas[:1]:
            s.update({"tipo": "toma_gfci", "prefijo": "GFCI", "altura": ALTURA["toma_gfci"]})
        salidas = salidas[:1]                      # en el bano, una sola toma con tierra
    elif t == "exterior":
        for s in salidas:
            s.update({"tipo": "toma_wp", "prefijo": "WP", "altura": ALTURA["toma_wp"]})
        salidas = salidas[:1]
    elif t == "lavado":
        for s in salidas[:1]:
            s.update({"tipo": "toma_lavadora", "prefijo": "LS", "altura": ALTURA["toma_lavadora"]})
    elif t == "cocina":
        # las dos primeras de la pared mas larga pasan a ser de meseta (1.05) y una GFCI
        for i, s in enumerate(salidas[:3]):
            s.update({"tipo": "toma_meseta" if i else "toma_gfci",
                      "prefijo": "SM" if i else "GFCI", "altura": ALTURA["toma_meseta"]})
    for s in salidas:
        s.setdefault("altura", ALTURA["toma"])
        s.setdefault("prefijo", "")
        s["habitacion"] = hab["nombre"]
    return salidas


CLASES_240 = ("estufa", "calentador", "secadora")
CLASES_120_PROPIO = ("nevera", "lavadora")


def equipos_240(habitaciones, aparatos):
    """Salidas de 240 V (R-003 2.5.1: estufa y horno en circuitos separados con
    conductor >= 1.25 x la carga; el estudio los dibuja como toma de tres rayas en
    circuitos PARES). `aparatos` = [{"clase": "estufa"|"calentador"|"secadora",
    "x", "y", "habitacion"}] sacados del modelo."""
    salidas = []
    for a in aparatos:
        if a["clase"] not in CLASES_240:
            continue
        salidas.append({"tipo": "toma_240", "x": a["x"], "y": a["y"], "giro": a.get("giro", 0.0),
                        "habitacion": a.get("habitacion", ""), "altura": ALTURA["toma_240"],
                        "prefijo": {"estufa": "EST", "calentador": "C.A", "secadora": "SEC"}.get(a["clase"], ""),
                        "clase": a["clase"], "asumido": a.get("asumido", False)})
    return salidas


def equipos_120(aparatos):
    """Nevera y lavadora: toma de 120 V en circuito propio (R-003 4.2.1 y 4.2.2)."""
    salidas = []
    for a in aparatos:
        if a["clase"] not in CLASES_120_PROPIO:
            continue
        salidas.append({"tipo": "toma_nevera" if a["clase"] == "nevera" else "toma_lavadora",
                        "x": a["x"], "y": a["y"], "giro": a.get("giro", 0.0),
                        "habitacion": a.get("habitacion", ""), "altura": ALTURA["toma"],
                        "prefijo": "NEV" if a["clase"] == "nevera" else "LS", "clase": a["clase"]})
    return salidas


def circuitos_tomas(habitaciones, cuantas, panel_xy, desde=1):
    """Como los de alumbrado pero empezando en el impar `desde` (los de 120 V van en
    impares; los pares quedan para 240 V, convenciones-electricas.md 3.2)."""
    base = circuitos(habitaciones, cuantas, panel_xy)
    if not base:
        return base
    orden = sorted(set(base.values()))
    mapa = dict((c, desde + 2 * i) for i, c in enumerate(orden))
    return dict((n, mapa[c]) for n, c in base.items())


def lista_tomas(habitaciones, polys, puertas, panel, desde=1, nivel=None, equipos=None, par_desde=2):
    """Tomas de todo un nivel con su circuito. `polys` = {nombre: poligono}."""
    habs = [h for h in habitaciones if not nivel or h.get("nivel") == nivel]
    por_hab = dict((h["nombre"], tomacorrientes(h, polys.get(h["nombre"]), puertas)) for h in habs)
    dedicados = ("toma_lavadora", "toma_nevera")
    normales = dict((n, len([s for s in l if s["tipo"] not in dedicados])) for n, l in por_hab.items())
    circ = circuitos_tomas(habs, normales, (panel["x"], panel["y"]), desde)
    fuera = max([c for c in circ.values()] or [desde]) + 2
    salidas = []
    for h in habs:
        for s in por_hab[h["nombre"]]:
            if s["tipo"] in dedicados:             # R-003 4.2.2: lavadora en circuito propio
                s["circuito"] = fuera
                fuera += 2
            else:
                s["circuito"] = circ[h["nombre"]]
            salidas.append(s)
    for s in equipos_120(equipos or []):            # nevera y lavadora, cada una su circuito
        s["circuito"] = fuera
        fuera += 2
        salidas.append(s)
    par = par_desde                                # los de 240 V van en pares (convenciones 3.2)
    for s in equipos_240(habs, equipos or []):
        s["circuito"] = par
        par += 2
        salidas.append(s)
    return salidas


# --------------------------------------------------------------------------
# Aire acondicionado (planta de A/A del juego de referencia)
# --------------------------------------------------------------------------

CON_AIRE = ("dormitorio", "sala")      # CRITERIO DEL ESTUDIO: el juego pone A/A en dormitorios y sala
BTU_M2 = 600.0                         # CRITERIO DEL ESTUDIO (el R-003 no dimensiona equipos)
CAPACIDADES = (9000, 12000, 18000, 24000, 36000)


def capacidad_btu(area_m2):
    """Capacidad comercial mas cercana por encima de area x 600 BTU/m2."""
    pedido = area_m2 * BTU_M2
    for c in CAPACIDADES:
        if c >= pedido:
            return c
    return CAPACIDADES[-1]


def aires(habitaciones, nivel=None):
    """Un equipo por habitacion con aire: evaporadora dentro, condensadora fuera y
    su salida de 240 V a 2.50 m (leyenda: «SALIDA PARA UNIDAD A/A EXTERIOR
    CAPACIDAD INDICADA», 2.5 m). La posicion final (que pared es exterior) la
    decide ie_planta con la geometria; aqui van el centro y la capacidad."""
    fuera = []
    for h in habitaciones:
        if nivel and h.get("nivel") != nivel:
            continue
        if tipo_de(h["nombre"]) not in CON_AIRE:
            continue
        x0, y0, x1, y1 = h["caja"]
        fuera.append({"habitacion": h["nombre"], "area_m2": h["area_m2"],
                      "cx": (x0 + x1) / 2.0, "cy": (y0 + y1) / 2.0,
                      "btu": capacidad_btu(h["area_m2"])})
    return fuera
