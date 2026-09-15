# -*- coding: utf-8 -*-
"""Diez opciones v3. Bloque de noche probado (D1 + bano suite + closet al este, D2 + closet en el centro,
D3 + closet al noroeste, bano general en el centro) y variaciones de la zona de dia, la entrada y la cocina.
Reglas: 3 dormitorios con closet propio, 1 bano suite + 1 general (min 1.6 x 2.2), lavadero pegado a cocina,
entrada a vestibulo/sala, un comedor, flujo continuo, puertas en esquina de muro real.
python3 specs_v3.py -> comprueba geometria y escribe specs.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
S, D, H, C, V, X = "social", "privado", "humedo", "circ", "serv", "ext"

# ---- bloque de noche comun (x >= 4.6 en la banda norte, x >= 9.0 en la banda sur)
def night(d3_west=True):
    """Bloque de noche v3d. Reparto de la banda norte: D3 3.5 | bano general 1.6 | D2 2.7 | D1 3.6 (3.0 libres + closet 0.6).
    Closets en muros interiores (D3 este, D2 sur, D1 oeste). Suite bajo D1 con puerta directa. Puertas separadas >= 0.6."""
    rooms = [
        ["Pasillo", C, 2.4, 3.6, 8.4, 4.6],
        ["Baño 2", H, 4.1, 4.6, 5.7, 8],
        ["Dormitorio 2", D, 5.7, 5.25, 8.4, 8], ["Clóset D2", D, 5.7, 4.6, 7.6, 5.25], ["Dormitorio 2", D, 7.6, 4.6, 8.4, 5.25],
        ["Dormitorio 1", D, 8.4, 4.35, 12, 8], ["Dormitorio 1", D, 8.4, 3.6, 9.9, 4.35], ["Clóset D1", D, 9.9, 3.6, 12, 4.35],
        ["Baño suite", H, 9.0, 1.6, 12, 3.6],
    ]
    doors = [[4.85, 4.6, 5.55, 4.6],      # bano general desde el pasillo; bisagra este: la hoja descansa en el muro x=5.7 (continuo)
             [7.65, 4.6, 8.35, 4.6],      # D2 (0.7) franja este; bisagra este: la hoja descansa en el muro x=8.4 (D1, continuo)
             [8.4, 3.65, 8.4, 4.45],      # D1 desde el pasillo; bisagra en la esquina sur (muro de la cocina), hoja contra ese muro
             [9.15, 3.6, 9.85, 3.6]]      # suite desde D1 por la franja sur (0.75 m de la puerta de D1)
    closet_open = [[5.85, 5.25, 7.45, 5.25], [10.05, 4.35, 11.85, 4.35]]
    if d3_west:
        # D3: closet en el muro del pasillo (sur), franja de puerta al este del closet, cama contra el muro este (ciego, 2.8 m)
        # D3: closet en el muro del pasillo (el lado corto para el usuario; muro interior), 3.0 x 0.65, con la puerta en la esquina
        # este del mismo muro: la hoja (0.8) descansa COMPLETA en el muro del bano (x=4.1, continuo) y no toca el testero del closet (x=3.0).
        # La cama va al muro este (lado largo, ciego); las fachadas oeste y norte quedan para ventanas.
        rooms += [["Dormitorio 3", D, 0, 5.25, 4.1, 8], ["Dormitorio 3", D, 3.0, 4.6, 4.1, 5.25], ["Clóset D3", D, 0, 4.6, 3.0, 5.25]]
        doors += [[3.15, 4.6, 3.95, 4.6]]
        closet_open.append([0.15, 5.25, 2.85, 5.25])
    return rooms, doors, closet_open

def opt(id, file, name, entry, day_rooms, day_doors, day_open, extra=None, columns=None):
    r, d, co = night()
    extra = extra or {}
    if extra.get("suite_override"):
        r = [q for q in r if q[0] != "Baño suite"]
        d = [q for q in d if q != [9.15, 3.6, 9.85, 3.6]]
        if "d1_suite_door" in extra: d = d + [extra["d1_suite_door"]]
    if "suite_y0" in extra:
        r = [([q[0], q[1], q[2], extra["suite_y0"], q[4], q[5]] if q[0] == "Baño suite" else q) for q in r]
    o = dict(id=id, file=file, name=name, entry=entry, rooms=day_rooms + r, doors=day_doors + d, open=day_open + co)
    if columns: o["columns"] = columns
    return o

OPTS = [
 # 01 base: vestibulo central, cocina cerrada desde el vestibulo, lavadero al sur del suite
 opt(1, "Op01_Vestibulo_Central", "Vestíbulo central", [5.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Vestíbulo", C, 4.6, 0, 6.0, 3.6], ["Cocina", H, 6.0, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[6.0, 2.5, 6.0, 3.4], [9.0, 0.85, 9.0, 1.55]], [[4.6, 0, 4.6, 3.6], [4.6, 3.6, 6.0, 3.6]]),
 # 02 sala abierta: entrada a la sala, cocina abierta, medio bano de visitas, suite con vestidor
 opt(2, "Op02_Sala_Abierta", "Sala abierta con despensa", [2.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Cocina", H, 4.6, 0, 7.4, 3.6], ["Cocina", H, 7.4, 0, 9.0, 1.6], ["Despensa", V, 7.4, 1.6, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[7.4, 1.75, 7.4, 2.45], [9.0, 0.85, 9.0, 1.55]],
     [[4.6, 2.2, 4.6, 3.6], [2.4, 3.6, 2.4, 4.6], [7.4, 0, 7.4, 1.6]]),      # vano sala-cocina de 1.4 al norte: muro ciego x=4.6 (2.2 m) para la TV y esquina real (4.6,0) para la L con fuego en fachada sur
 # 03 bandas: dia al sur, noche al norte (bloque de noche propio)
 dict(id=3, file="Op03_Bandas", name="Bandas: día al sur, noche al norte", entry=[1.0, 0],
      rooms=[["Sala", S, 0, 0, 4.4, 3.5], ["Comedor", S, 4.4, 0, 7.2, 3.5], ["Cocina", H, 7.2, 0, 10.2, 3.5], ["Lavadero", V, 10.2, 0, 12, 2.0], ["Despensa", V, 10.2, 2.0, 12, 3.5],
             ["Pasillo", C, 3.2, 3.5, 9.2, 4.5],
             ["Dormitorio 1", D, 0, 4.2, 3.2, 8], ["Dormitorio 1", D, 2.35, 3.5, 3.2, 4.2], ["Clóset D1", D, 0, 3.5, 2.35, 4.2],
             ["Baño suite", H, 3.2, 4.5, 4.8, 8], ["Baño 2", H, 4.8, 4.5, 6.4, 8],
             ["Dormitorio 2", D, 6.4, 5.15, 9.2, 8], ["Dormitorio 2", D, 6.4, 4.5, 7.2, 5.15], ["Clóset D2", D, 7.2, 4.5, 9.2, 5.15],
             ["Dormitorio 3", D, 9.2, 4.2, 12, 8], ["Dormitorio 3", D, 9.2, 3.5, 10.05, 4.2], ["Clóset D3", D, 10.05, 3.5, 12, 4.2]],
      doors=[[3.2, 3.5, 3.2, 4.2], [3.2, 7.1, 3.2, 7.8], [4.95, 4.5, 5.65, 4.5], [6.45, 4.5, 7.15, 4.5], [9.2, 3.5, 9.2, 4.2], [10.2, 0.7, 10.2, 1.4], [10.2, 2.4, 10.2, 3.1], [7.2, 2.5, 7.2, 3.4]],
      open=[[4.4, 0, 4.4, 1.3], [3.2, 3.5, 4.4, 3.5], [4.4, 3.5, 7.2, 3.5], [0.15, 4.2, 2.2, 4.2], [7.35, 5.15, 9.05, 5.15], [10.2, 4.2, 11.85, 4.2]]),
 # 04 tres modulos: reticula 4 m, cocina abierta al recibidor, lavadero al norte de la cocina
 opt(4, "Op04_Tres_Modulos", "Tres módulos de 4 m", [4.7, 0],
     [["Sala", S, 0, 0, 4.6, 3.6], ["Sala", S, 0, 3.6, 2.4, 4.6], ["Recibidor", C, 4.6, 0, 6.0, 3.6], ["Cocina", H, 6.0, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[9.0, 0.85, 9.0, 1.55]], [[4.6, 0, 4.6, 3.6], [4.6, 3.6, 6.0, 3.6], [6.0, 1.4, 6.0, 3.6]], columns=[[0, 4.6, 9.0, 12], [0, 3.6, 8]]),   # cocina abierta al recibidor por vano de 2.2; muro x=6 y0-1.4 da esquina real a la L con fuego en fachada
 # 05 galeria: porche delante de la sala, comedor en la cocina
 opt(5, "Op05_Galeria", "Galería de entrada", [5.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Galería", X, 4.6, 0, 9.0, 1.4], ["Vestíbulo", C, 4.6, 1.4, 6.0, 3.6], ["Cocina", H, 6.0, 1.4, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[4.75, 1.4, 5.55, 1.4], [6.0, 2.6, 6.0, 3.5], [9.0, 0.85, 9.0, 1.55]], [[4.6, 1.4, 4.6, 3.6], [4.6, 3.6, 6.0, 3.6], [2.4, 3.6, 2.4, 4.6]]),
 # 06 villa: entrada lateral por la sala, cocina desde la sala, despensa
 opt(6, "Op06_Villa_Lateral", "Villa con entrada lateral", [0, 1.0],      # entrada en la esquina sur del muro oeste: deja libre el brazo NO para el comedor
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Cocina", H, 4.6, 0, 7.6, 3.6], ["Cocina", H, 7.6, 0, 9.0, 1.6], ["Despensa", V, 7.6, 1.6, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[4.6, 2.5, 4.6, 3.4], [7.6, 2.6, 7.6, 3.3], [9.0, 0.85, 9.0, 1.55]], [[2.4, 3.6, 2.4, 4.6], [7.6, 0, 7.6, 1.6]]),
 # 07 home office: estudio junto a la entrada, closet de blancos, cocina desde el pasillo
 opt(7, "Op07_Home_Office", "Home office", [2.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Estudio", D, 4.6, 0, 6.3, 2.8], ["Clóset", D, 4.6, 2.8, 6.3, 3.6], ["Cocina", H, 6.3, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 2.0]],
     [[4.6, 0.5, 4.6, 1.4], [6.6, 3.6, 7.4, 3.6], [9.0, 1.25, 9.0, 1.95]], [[2.4, 3.6, 2.4, 4.6], [4.75, 3.6, 6.15, 3.6]], extra={"suite_y0": 2.0}),   # closet de blancos con frente corredero (vano) al pasillo: una hoja batiente de 0.8 no cabe en 0.8 de fondo
 # 08 comedor propio: se entra por la sala (esquina oeste), comedor al fondo por vano de 1.4, cocina desde el comedor
 opt(8, "Op08_Comedor_Propio", "Comedor propio", [1.0, 0],
     [["Sala", S, 0, 0, 3.8, 3.6], ["Sala", S, 0, 3.6, 2.4, 4.6], ["Comedor", S, 3.8, 0, 6.4, 3.6], ["Cocina", H, 6.4, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 2.0]],
     [[6.4, 2.5, 6.4, 3.4], [9.0, 1.25, 9.0, 1.95]], [[3.8, 0, 3.8, 1.4], [2.4, 3.6, 2.4, 4.6]], extra={"suite_y0": 2.0}),
 # 09 cocina abierta: sala-comedor-cocina en un solo espacio, sin vestibulo
 opt(9, "Op09_Cocina_Abierta", "Cocina abierta a la sala", [2.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Cocina abierta", H, 4.6, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 1.6]],
     [[9.0, 0.85, 9.0, 1.55]], [[4.6, 2.2, 4.6, 3.6], [2.4, 3.6, 2.4, 4.6]]),   # cocina abierta por vano/barra de 1.4 al norte; muro ciego para TV y esquina real para la L
 # 10 recibidor con medio bano de visitas
 opt(10, "Op10_Bano_Visitas", "Recibidor con baño de visitas", [5.3, 0],
     [["Sala-Comedor", S, 0, 0, 4.6, 3.6], ["Sala-Comedor", S, 0, 3.6, 2.4, 4.6], ["Vestíbulo", C, 4.6, 0, 6.2, 1.7], ["Medio baño", H, 4.6, 1.7, 6.2, 3.6], ["Cocina", H, 6.2, 0, 9.0, 3.6], ["Lavadero", V, 9.0, 0, 12, 2.0]],
     [[4.75, 3.6, 5.45, 3.6], [6.35, 3.6, 7.25, 3.6], [9.0, 1.25, 9.0, 1.95]], [[4.6, 0, 4.6, 1.7], [2.4, 3.6, 2.4, 4.6]], extra={"suite_y0": 2.0}),
     # op10: recibidor cerrado (solo abre a la sala); medio bano y cocina cuelgan del pasillo con puertas separadas 0.9; sin puerta recibidor-cocina
     # el muro sur de la cocina queda libre (2.6 m) para la L con el fuego en fachada; lavadero a 2.0 para que la puerta no corte esa banda
]
# ---- 11: edificio de dos unidades por nivel (lecciones de APARTAMENTO FACHADA N2, corregido). Envolvente 10.9 x 13.9.
# Escalera exterior llega a un pasillo comun corto en el centro de la fachada sur; un patio de luz entre las unidades ventila los pasillos.
# Cada unidad (4.8 x 13.9): balcon - sala-comedor - cocina en L con fuego en fachada - bano lineal con ventana - D2 - D1 con closet de 0.75.
def unit(u, mirror):
    """Unidad de 4.8 de ancho junto al vestibulo comun (y < 2.6) y 5.45 por encima (medianera en x = 5.45). Sin patio central."""
    def X(x): return round(10.9 - x, 3) if mirror else x
    def R(n, z, x0, y0, x1, y1): return [n + " " + u, z, min(X(x0), X(x1)), y0, max(X(x0), X(x1)), y1]
    def Dr(x1, y1, x2, y2): return [min(X(x1), X(x2)), y1, max(X(x1), X(x2)), y2] if abs(y1 - y2) < 1e-9 else [X(x1), y1, X(x2), y2]
    rooms = [R("Balcón", X_, 0, 0, 4.8, 1.2),
             R("Sala-Comedor", S, 0, 1.2, 4.8, 4.4), R("Sala-Comedor", S, 4.8, 2.6, 5.45, 4.4),
             R("Cocina", H, 0, 4.4, 3.0, 6.8), R("Lavadero", V, 3.0, 4.4, 4.25, 6.8), R("Pasillo", C, 4.25, 4.4, 5.45, 11.3),
             R("Baño", H, 0, 6.8, 4.25, 8.4),
             R("Dormitorio 2", D, 0, 8.4, 3.55, 11.3), R("Dormitorio 2", D, 3.55, 8.4, 4.25, 9.5), R("Clóset D2", D, 3.55, 9.5, 4.25, 11.3),
             R("Dormitorio 1", D, 0, 11.3, 4.7, 14.3), R("Dormitorio 1", D, 4.7, 11.3, 5.45, 12.25), R("Clóset D1", D, 4.7, 12.25, 5.45, 14.3)]
    doors = [Dr(4.8, 1.35, 4.8, 2.25),        # entrada desde el vestibulo comun, bisagra en el muro del balcon
             Dr(3.0, 5.6, 3.0, 6.3),          # lavadero desde la cocina
             Dr(4.25, 6.95, 4.25, 7.65),      # bano desde el pasillo
             Dr(4.25, 8.55, 4.25, 9.35),      # dormitorio 2
             Dr(4.5, 11.3, 5.3, 11.3)]        # dormitorio 1, bisagra en la medianera
    # sala: corredera al balcon y vano de cocina en el lado oeste (comedor ahi, junto a la cocina y al balcon); sofa en el muro del balcon
    # (tramo ciego 1.6-4.8) con la TV enfrente en el muro de la cocina/lavadero (tramo ciego 1.4-4.25); la entrada queda junto al sofa
    opens = [Dr(4.25, 4.4, 5.45, 4.4), Dr(0.2, 4.4, 1.4, 4.4), Dr(0.4, 1.2, 1.6, 1.2), Dr(3.55, 9.65, 3.55, 11.15), Dr(4.7, 12.4, 4.7, 14.15)]
    return rooms, doors, opens
X_ = X
rA, dA, oA = unit("A", False); rB, dB, oB = unit("B", True)
OPTS.append(dict(id=11, file="Op11_Dos_Unidades", name="Dos unidades por nivel", entry=[5.45, 0], size=[10.9, 14.3], origin=[0, -19.0], units=["A", "B"],
                 rooms=rA + rB + [["Pasillo común", C, 4.8, 0, 6.1, 2.6]],
                 doors=dA + dB, open=oA + oB))

# ---- 12/13: Casa Cerromar (Puerto Plata), solar 350 m2 de 19.25 de frente. Coordenadas locales: x a lo largo de la calle (retiro 1.5 a cada lado ->
# envolvente 16.25), y = fondo desde la linea de calle (retiro trasero 1.0 -> 17.5). Nivel 1 (id 12) y nivel 2 (id 13) en el mismo origen.
# Zona "void" = vacio (aire) en el nivel 2 sobre jardin/terraza: sin muro perimetral ni suelo.
XV = "void"
OPTS.append(dict(id=12, file="Op12_Casa_Cerromar_N1", name="Casa Cerromar · Nivel 1", entry=[6.1, 0], size=[16.25, 17.5], origin=[0, -40.0], level="lvl1", view=76253, multinivel=True,
    rooms=[["Marquesina", X, 0, 0, 5.5, 5.5], ["Jardín", X, 5.5, 0, 16.25, 4.0],
           ["Deck", X, 12.0, 4.0, 14.75, 7.0], ["Deck", X, 14.75, 5.5, 16.25, 7.0], ["Cuarto de bombas", V, 14.75, 4.0, 16.25, 5.5],
           ["Piscina", X, 13.0, 7.0, 16.25, 13.5], ["Deck", X, 12.0, 7.0, 13.0, 13.5], ["Deck", X, 12.0, 13.5, 16.25, 17.5],
           ["Terraza", X, 0, 14.5, 12.0, 17.5],
           ["Lavadero", V, 0, 5.5, 1.8, 8.0], ["Despensa", V, 0, 8.0, 1.8, 10.0], ["Cocina", H, 1.8, 5.5, 5.5, 10.0],
           ["Comedor", S, 0, 10.0, 5.5, 14.5],
           ["Vestíbulo", C, 5.5, 4.0, 8.0, 7.5], ["Escalera", C, 5.5, 7.5, 8.0, 11.2],
           ["Pasillo", C, 5.5, 11.2, 6.4, 14.5], ["Baño", H, 6.4, 11.2, 8.0, 14.5],
           ["Sala", S, 8.0, 4.0, 12.0, 10.0], ["Family Room", S, 8.0, 10.0, 12.0, 14.5]],
    doors=[[5.65, 4.0, 6.55, 4.0],          # entrada desde el jardin, bajo el borde de la marquesina
           [5.5, 5.65, 5.5, 6.55],          # cocina desde el vestibulo
           [1.8, 7.15, 1.8, 7.85],          # lavadero desde la cocina (deja libre la esquina NO para la L: fuego en la fachada)
           [1.8, 9.15, 1.8, 9.85],          # despensa desde la cocina
           [6.4, 11.35, 6.4, 12.05],        # bano desde el pasillo (junto a la escalera)
           [14.75, 4.15, 14.75, 4.85]],     # cuarto de bombas desde el deck
    open=[[8.0, 4.15, 8.0, 5.65], [5.5, 7.5, 8.0, 7.5], [5.5, 11.2, 6.4, 11.2], [5.5, 11.2, 5.5, 14.5], [5.5, 10.0, 5.5, 11.2], [8.5, 10.0, 11.5, 10.0], [2.5, 10.0, 4.5, 10.0],
          [1.0, 14.5, 3.5, 14.5], [9.0, 14.5, 11.0, 14.5], [12.0, 11.5, 12.0, 13.0]]))
OPTS.append(dict(id=13, file="Op13_Casa_Cerromar_N2", name="Casa Cerromar · Nivel 2", entry=[2.75, 0], size=[12.0, 16.0], origin=[0, -40.0], level="lvl2", view=1690, multinivel=True,
    # Desembarco de la escalera (en U: mismo extremo que el pie) en el ESTAR FAMILIAR, que envuelve el hueco y reparte a todo: sin pasillos.
    # Banos siempre en fachada. Principal al frente con la terraza; D3 al fondo; D2 al este.
    rooms=[["Terraza", X, 0, 0, 5.5, 5.5], ["Vacío", XV, 5.5, 0, 12.0, 4.0], ["Balcón", X, 8.0, 14.5, 12.0, 16.0], ["Vacío", XV, 0, 14.5, 8.0, 16.0],
           ["Dormitorio 1", D, 0, 5.5, 5.5, 8.9],
           ["Baño suite", H, 0, 8.9, 3.2, 11.2], ["Vestidor 1", D, 3.2, 8.9, 5.5, 11.2],
           ["Baño 3", H, 0, 11.2, 1.6, 14.5], ["Dormitorio 3", D, 1.6, 11.2, 4.8, 14.5], ["Dormitorio 3", D, 4.8, 11.2, 5.5, 12.5], ["Clóset D3", D, 4.8, 12.5, 5.5, 14.5],
           ["Escalera", C, 5.5, 7.5, 8.0, 11.2],
           ["Estar familiar", S, 5.5, 4.0, 8.0, 7.5], ["Estar familiar", S, 8.0, 4.0, 9.0, 11.2], ["Estar familiar", S, 5.5, 11.2, 12.0, 14.5],
           ["Dormitorio 2", D, 9.0, 4.0, 12.0, 8.2], ["Vestidor 2", D, 9.0, 8.2, 10.4, 11.2], ["Baño 2", H, 10.4, 8.2, 12.0, 11.2]],
    doors=[[5.5, 5.65, 5.5, 6.45],          # D1 desde el estar (desembarco)
           [9.0, 4.15, 9.0, 4.95],          # D2 desde el estar, rincon sur (la hoja no cabria en el rincon norte junto al frente del vestidor)
           [10.9, 8.2, 11.6, 8.2],          # bano 2 desde D2 (fachada este)
           [0.15, 8.9, 0.85, 8.9],          # bano suite desde D1 (fachada oeste)
           [4.65, 8.9, 5.35, 8.9],          # vestidor 1 desde D1, en el extremo: el muro frente a la cama (TV) queda liso
           [1.6, 11.35, 1.6, 12.05],        # bano 3 desde D3, extremo sur: deja libre la fachada norte para el cabecero
           [5.5, 11.35, 5.5, 12.05]],       # D3 desde el estar, por el rincon sur (misma esquina que el bano 3)
    open=[[5.5, 7.5, 8.0, 7.5], [5.5, 11.2, 8.0, 11.2], [9.0, 14.5, 11.0, 14.5], [5.5, 4.2, 5.5, 5.3], [4.8, 12.65, 4.8, 14.35], [9.6, 8.2, 10.4, 8.2]]))   # vestidor 2: frente corredero (una hoja batiente chocaria con la puerta de D2 en el rincon)

# op10: el vestibulo no toca el pasillo (medio bano entre medio) -> el pasillo se abre a la cocina? No: se abre a la sala por x=4.6 y3.6-4.6
OPTS[9]["open"] = [[4.6, 0, 4.6, 1.7], [2.4, 3.6, 2.4, 4.6]] + [o for o in OPTS[9]["open"] if o[1] >= 4.2]   # conservar frentes de closet


def check():
    bad = []
    for o in OPTS:
        rs = o["rooms"]; tot = 0; W_, H_ = o.get("size", [12, 8])
        for i, a in enumerate(rs):
            if not (0 <= a[2] < a[4] <= W_ + 1e-9 and 0 <= a[3] < a[5] <= H_ + 1e-9): bad.append("fuera op%d %s" % (o["id"], a[0]))
            tot += (a[4] - a[2]) * (a[5] - a[3])
            for b in rs[i + 1:]:
                if a[2] < b[4] - 1e-9 and b[2] < a[4] - 1e-9 and a[3] < b[5] - 1e-9 and b[3] < a[5] - 1e-9: bad.append("solape op%d %s/%s" % (o["id"], a[0], b[0]))
        if abs(tot - W_ * H_) > 0.05:
            holes = []
            for ix in range(int(W_ * 10)):
                for iy in range(int(H_ * 10)):
                    x, y = ix / 10.0 + 0.05, iy / 10.0 + 0.05
                    if not any(r[2] <= x <= r[4] and r[3] <= y <= r[5] for r in rs): holes.append((round(x, 2), round(y, 2)))
            hx = sorted(set(h[0] for h in holes)); hy = sorted(set(h[1] for h in holes))
            bad.append("cobertura op%d = %.2f | huecos x %s..%s y %s..%s (%d celdas)" % (o["id"], tot, hx[:1], hx[-1:], hy[:1], hy[-1:], len(holes)))
    return bad


if __name__ == "__main__":
    bad = check()
    if bad: print("\n".join(bad)); sys.exit(1)
    json.dump(OPTS, open(os.path.join(HERE, "specs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("specs.json escrito: %d opciones (v3)" % len(OPTS))
