# -*- coding: utf-8 -*-
"""Parametros normativos dominicanos para proyecto y dibujo de edificaciones.

Valores tomados de los reglamentos oficiales del MOPC que estan en /opt/revit/NORMAS,
leidos directamente del documento (no de memoria ni de fuentes secundarias):

  R-005  Reglamento para dibujos de planos en proyectos de edificaciones
         - Tabla 2.1 formatos DIN serie A y margenes
         - 3.3 y 3.4 tamano y contenido obligatorio de la tarjeta (cajetin)
         - Tabla 4.1 escalas admitidas por tipo de dibujo
         - Tabla 5.1 clases y grosores de linea por escala
         - 7.2 el acotamiento se hace en plantas, elevaciones y secciones, y en plantas
           debe quedar libre la superficie central de los espacios
  R-016  Espacios minimos en la vivienda urbana (tablas 3.3 a 3.11)
  R-031  Reglamento de circulacion vertical: escaleras, rampas y pasamanos
  R-007  Proyectar sin barreras arquitectonicas (secciones 3 a 6 y anexo de viviendas)
  R-002  Estacionamiento vehicular en edificaciones (2.2.1 viviendas, figura 1.2)
"""

# ---------------------------------------------------------------- R-005 formatos (mm)
FORMATOS = {"A4": (210, 297, 5), "A3": (297, 420, 10), "A2": (420, 594, 10),
            "A1": (594, 841, 10), "A0": (841, 1189, 10)}

# ---------------------------------------------------------------- R-005 tabla 4.1
# escalas admitidas por tipo de dibujo (denominador)
ESCALAS = {
    "arquitectonico": (1, 5, 10, 20, 50, 100, 200),
    "urbanistico": (200, 500, 1000, 2000, 5000, 10000, 25000, 50000),
    "topografico": (50, 100, 200, 500, 1000, 2000, 5000, 10000, 25000, 50000),
    "obras_civiles": (5, 10, 20, 50, 100, 200, 500, 1000, 2000),
    "electromecanicas_sanitarias": (1, 5, 10, 20, 50, 100, 200, 500, 1000, 2000),
}

# ---------------------------------------------------------------- R-005 tabla 5.1 (mm)
# grosor de linea por clase y escala de dibujo
GROSORES = {
    #                        1:1   1:5-1:10  1:50  1:100  1:200
    "llena_gruesa":         (1.4,  1.0,      0.7,  0.5,   0.35),   # superficies cortadas
    "llena_intermedia":     (0.7,  0.5,      0.35, 0.25,  0.18),   # aristas vistas
    "llena_fina":           (0.5,  0.35,     0.25, 0.18,  0.18),   # cotas, reticula, rotulos
    "trazos_intermedia":    (0.7,  0.5,      0.35, 0.25,  0.18),   # partes ocultas
    "trazos_puntos_gruesa": (1.4,  1.0,      0.7,  0.5,   0.35),   # planos de corte
    "trazos_puntos_media":  (0.7,  0.5,      0.35, 0.25,  0.18),   # ejes
}

# ---------------------------------------------------------------- R-005 3.3 y 3.4
CAJETIN_MAX_MM = ((165, 185), (120, 275))     # sellos encima / sellos a la izquierda
CAJETIN_CONTENIDO = (
    "nombre del proyecto y direccion donde va a ser construido",
    "nombre y firma del cliente (propietario), en todos los planos",
    "nombre, firma, colegiatura, direccion y telefono del responsable del proyecto",
    "nombre, firma y colegiatura de cada proyectista en los planos de su area "
    "(arquitectura, estructural, electromecanica)",
    "escalas utilizadas: la principal en letra grande y las secundarias en letra menor, "
    "repetidas junto al dibujo donde se emplean",
)

# ---------------------------------------------------------------- R-016 espacios minimos
# (lado_minimo_m, area_critica_m2, area_satisfactoria_m2) para el caso corriente de vivienda
ESPACIOS_MIN = {
    "SALA":            (2.40, 5.76, 6.48),      # tabla 3.3, hasta 3 personas
    "COMEDOR":         (2.40, 5.76, 6.48),      # tabla 3.4
    "COCINA":          (1.80, 3.78, 4.32),      # tabla 3.6, paralela hasta 4 personas
    "COCINA LINEAL":   (2.70, 4.05, 4.86),
    "COCINA EN L":     (2.10, 4.41, 5.04),
    "SALA-COMEDOR":    (2.10, 6.93, 7.92),      # tabla 3.8, 1-2 personas
    "DORMITORIO":      (1.80, 5.94, 6.76),      # tabla 3.10, sencillo sin closet
    "DORMITORIO DOBLE": (2.40, 7.92, 9.10),
    "DORMITORIO PRINCIPAL": (2.40, 8.64, 9.54),  # matrimonial sin closet
    "CLOSET":          (0.60, 0.42, 0.52),      # tabla 3.11, alto 1.80 (nunca < 1.50)
    "PATIO DE SERVICIO": (1.10, 2.31, 3.15),    # tabla 3.7
    "LAVADO":          (1.10, 2.31, 3.15),
}
ALTURA_LIBRE = (2.40, 2.60)                     # critica / satisfactoria
# R-016 tabla 3.11 nota b: el NPT del closet respecto al del dormitorio
CLOSET_DESNIVEL = (0.05, 0.30)

# ---------------------------------------------------------------- R-031 circulacion vertical
ESCALERA = {
    "huella_min": 0.27, "huella_max": 0.31,          # art. 48, escaleras rectas
    "contrahuella_min": 0.16, "contrahuella_max": 0.18,
    "altura_libre_min": 2.10,                        # art. 50
    "contrahuellas_max_sin_descanso_residencial": 14,  # art. 36
    "contrahuellas_max_sin_descanso_otros": 17,
    "pasamanos_altura_max": 0.90,                    # art. 21, holgura +0.05
    "descanso_profundidad": "igual al ancho libre del tramo",   # art. 34
}
RAMPA = {
    "pendiente_max_pct": 8.0,                        # art. 57
    "relacion_L_H": 12.5,
    "altura_libre_min": 2.10,                        # art. 61
    "descanso_min_m": 1.50,                          # art. 58 y 59
    "pasamanos_doble": (0.90, 0.75),                 # art. 22
}


def escala_valida(denominador, tipo="arquitectonico"):
    return denominador in ESCALAS.get(tipo, ())


def escala_sugerida(denominador, tipo="arquitectonico"):
    """La escala admitida mas proxima que no reduzca el dibujo mas de lo necesario."""
    ad = ESCALAS.get(tipo, ())
    if denominador in ad:
        return denominador
    may = [x for x in ad if x >= denominador]
    return min(may) if may else max(ad)


def revisar_espacio(nombre, area, lado=None):
    """Devuelve None si cumple, o el texto de la incidencia segun R-016."""
    if not nombre or area is None or area <= 0:
        return None
    n = nombre.strip().upper()
    clave = None
    for k in ESPACIOS_MIN:
        if n == k or n.startswith(k):
            clave = k
            break
    if clave is None:
        return None
    lado_min, crit, sat = ESPACIOS_MIN[clave]
    if area < crit - 0.01:
        return u"'%s' con %.2f m2: por debajo del minimo critico de R-016 (%.2f m2)" % (nombre, area, crit)
    if area < sat - 0.01:
        return u"'%s' con %.2f m2: cumple el critico pero no el satisfactorio de R-016 (%.2f m2)" % (nombre, area, sat)
    return None


def revisar_escalera(huella, contrahuella, contrahuellas_tramo, residencial=True):
    inc = []
    if not (ESCALERA["huella_min"] - 0.001 <= huella <= ESCALERA["huella_max"] + 0.001):
        inc.append(u"huella %.3f m fuera de 0.27-0.31 (R-031 art. 48)" % huella)
    if not (ESCALERA["contrahuella_min"] - 0.001 <= contrahuella <= ESCALERA["contrahuella_max"] + 0.001):
        inc.append(u"contrahuella %.3f m fuera de 0.16-0.18 (R-031 art. 48)" % contrahuella)
    tope = ESCALERA["contrahuellas_max_sin_descanso_residencial" if residencial
                    else "contrahuellas_max_sin_descanso_otros"]
    for n in (contrahuellas_tramo or []):
        if n > tope:
            inc.append(u"tramo de %d contrahuellas sin descanso; el maximo es %d (R-031 art. 36)" % (n, tope))
    return inc


# ---------------------------------------------------------------- R-007 sin barreras
ACCESIBILIDAD = {
    "puerta_ancho_libre_min": 0.85,          # 4.1.1.1, cualquier puerta del edificio
    "quicio_max": 0.02,                      # 4.1.1.4
    "manilla_altura": (0.90, 1.20),          # 4.1.2.5
    "pasillo_min": 1.10,                     # 4.2.1
    "pasillo_dos_sillas": 1.80,
    "pasillo_vivienda_min": 0.90,            # anexo 1.1.2
    "vuelo_max_bajo_2_10": 0.05,             # 4.2.3
    "giro_90": (1.50, 1.80),                 # 3.1
    "giro_180": (1.80, 1.90),
    "rampa_pendiente_max_pct": 8.0,          # 4.3.2 edificios
    "rampa_pendiente_max_vivienda_pct": 12.5,
    "rampa_ancho_edificio": 1.30,            # 4.3.3
    "rampa_ancho_vivienda": (0.85, 0.95),
    "rampa_descanso": (1.50, 2.00),          # 4.3.4, cada 9.00 m
    "rampa_tramo_max": 9.00,
    "rampa_vivienda_longitud_max": 3.00,     # anexo 1.1.3
    "escalera_ancho_min": 0.90,              # 4.4.1
    "escalera_huella": 0.32,                 # 4.4.2 (mas exigente que R-031)
    "escalera_contrahuella": 0.14,
    "pasamanos_altura": 0.90,                # 4.5.2
    "pasamanos_prolongacion": 0.45,          # 4.4.3
    "pasamanos_separacion_muro_min": 0.05,   # 4.5.3
    "baranda_central_desde": 1.80,           # 4.5.4
    "aviso_tactil_antes": 1.20,              # 4.4.4
    "ascensor_boton_max": 1.50,              # 4.6.5, recomendado 1.20
    "inodoro_altura": (0.46, 0.60),          # 5.8.4
    "barra_apoyo_separacion": (0.10, 0.15),  # 5.8.5
    "ducha_manguera_min": 1.85,              # 5.8.7
    "vestidor_min": (1.50, 1.80),            # 5.9
    "interruptor_altura": (0.90, 1.20),
    "acera_ancho_min": 1.20,                 # 6.1.1
    "acera_pendiente_transversal_max_pct": 1.0,
}

# ---------------------------------------------------------------- R-002 / R-007 4.7 estacionamiento
ESTACIONAMIENTO = {
    "plaza": (2.50, 5.00),                   # R-002 figura 1.2
    "pasillo_doble_linea": 6.00,
    "vivienda_unifamiliar": 1.0,             # R-002 2.2.1 a
    "apartamento": 1.0,                      # 2.2.1 b
    "apartamento_1_habitacion": 0.80,
    "visitantes_desde_unidades": 20,         # +1 por cada 10 unidades si pasa de 20
    "visitantes_cada": 10,
    "cul_de_sac_desde_m": 50.0,              # calle cerrada de mas de 50 m
    # R-007 4.7: plazas reservadas
    "reservada_ancho_abierto": 3.30,
    "reservada_ancho_garaje": 3.50,
}


def plazas_requeridas(unifamiliares=0, apartamentos=0, apartamentos_1h=0):
    """Plazas segun R-002 2.2.1, incluidas las de visitantes."""
    unid = unifamiliares + apartamentos + apartamentos_1h
    n = unifamiliares + apartamentos + 0.80 * apartamentos_1h
    if unid > ESTACIONAMIENTO["visitantes_desde_unidades"]:
        n += -(-unid // ESTACIONAMIENTO["visitantes_cada"])
    return int(-(-n // 1))


def plazas_reservadas(total):
    """Plazas para personas con limitacion segun R-007 tabla 4.1."""
    if total <= 0:
        return 0
    if total < 100:
        return int(-(-total // 50))
    return 2 + int(-(-(total - 100) // 100))


def revisar_accesibilidad(ancho_puerta=None, ancho_pasillo=None, pendiente_rampa_pct=None,
                          vivienda=False):
    """Incidencias segun R-007. Devuelve lista de textos."""
    A = ACCESIBILIDAD
    inc = []
    if ancho_puerta is not None and ancho_puerta < A["puerta_ancho_libre_min"] - 0.001:
        inc.append(u"puerta de %.2f m: el minimo libre es 0.85 m (R-007 4.1.1.1)" % ancho_puerta)
    if ancho_pasillo is not None:
        m = A["pasillo_vivienda_min"] if vivienda else A["pasillo_min"]
        if ancho_pasillo < m - 0.001:
            inc.append(u"pasillo de %.2f m: el minimo es %.2f m (R-007 4.2.1)" % (ancho_pasillo, m))
    if pendiente_rampa_pct is not None:
        m = A["rampa_pendiente_max_vivienda_pct"] if vivienda else A["rampa_pendiente_max_pct"]
        if pendiente_rampa_pct > m + 0.01:
            inc.append(u"rampa al %.1f %%: el maximo es %.1f %% (R-007 4.3.2)" % (pendiente_rampa_pct, m))
    return inc


# ---------------------------------------------------------------- verosimilitud de areas
# Tope razonable de superficie por tipo de espacio, en m2. No es normativo: sirve para
# detectar una MEDICION MALA. Cuando un espacio no cierra como habitacion, Revit devuelve
# el area de toda la zona abierta y aparecen medios banos de 61 m2. Un plano con una cota
# falsa es peor que un plano sin la cota: si se pasa del tope, el area se retira.
TOPE_AREA = {
    "1/2 BANO": 6.0, "1/2 BAÑO": 6.0, "MEDIO BANO": 6.0, "MEDIO BAÑO": 6.0,
    "R.B.": 6.0, "CLOSET": 8.0, "VEST.": 12.0, "VESTIDOR": 12.0,
    "BANO": 20.0, "BAÑO": 20.0, "COCINA": 30.0, "COCINA CALIENTE": 30.0,
    "LAVADO": 20.0, "PATIO DE SERVICIO": 25.0, "BAR": 15.0, "DESPENSA": 10.0,
}


def area_verosimil(nombre, area):
    """False si el area medida no puede corresponder a ese espacio."""
    if not nombre or area is None or area <= 0:
        return True
    n = nombre.strip().upper()
    for k, tope in TOPE_AREA.items():
        if n == k or n.startswith(k):
            return area <= tope
    return True
