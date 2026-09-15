# -*- coding: utf-8 -*-
"""Cubicacion de PLANTA CASA 32 ITALIANO en el formato del cliente (ejemplo-presupuesto.pdf).

Genera built/presupuesto_spec_casa_32_italiano.json con:
  - encabezado (provincia, municipio, sector, titulo, fecha)
  - capitulos I..IX con partidas (cod, desc, cant, ud, precio_ref)
  - objetivo de costo directo (7,000,000) e indirectos (3 % + 2 % + 2 %)
  - memoria: criterios y magnitudes medidas en el modelo (todo lo que no es medido se declara)

Todas las magnitudes salen de built/cantidades_casa_32_italiano.json (volcado con cantidades.py
dentro de Revit) y de la lectura directa de ejes de muros del modelo (ver MEDIDAS abajo).
La estructura NO esta modelada: se cubica un PREDISENO (columnas 0.30x0.30, zapatas 1.20x1.20x0.30,
vigas de amarre 0.25x0.40, vigas 0.25x0.40, losas macizas 0.15, f'c 210, fy 4200) sobre la reticula
deducida de los ejes de muros. Se rotula como predisenio sujeto al calculo del ingeniero.
Uso: python3 cubicar_casa_32_italiano.py   (luego presupuesto_pdf.py casa_32_italiano <carpeta>)
"""
import json, os, io, math
HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = "casa_32_italiano"
q = json.load(io.open(os.path.join(HERE, "built", "cantidades_%s.json" % SLUG), encoding="utf-8"))

# ---------------------------------------------------------------- medidas leidas del modelo (m)
MEDIDAS = {}
def med(k, v, nota): MEDIDAS[k] = (round(v, 2), nota); return v

# Solar y exteriores (losas de sitio a -0.20 y huella)
solar_x, solar_y = 17.2, 20.1                     # caja de la losa de solar 94.5-111.7 x 148.1-168.2
area_solar = med("area_solar", solar_x * solar_y, "Losa de solar modelada 17.20 x 20.10 m (x 94.5-111.7, y 148.1-168.2)")
per_solar = med("perimetro_solar", 2 * (solar_x + solar_y), "Perimetro del solar")
long_cerca = med("long_cerca", 20.0 + 17.8 + 14.9, "Muros bajos modelados en linderos O (20.0), E (17.8) y N (14.9); frente sin cerca")
huella = med("area_huella", 143.67, "Losa de piso de la casa a cota 0.00 (Suelo generico 400 mm 4, 143.67 m2)")
piso_bomba = med("area_piso_bomba", 4.62, "Losa del cuarto de bomba a cota 0.00")
losa_entrepiso = med("area_losa_entrepiso", 165.47, "Losa Nivel 2 a +3.50 (165.47 m2, incluye balcon y terraza N2)")
losa_techo = med("area_losa_techo", 151.14 + 31.02 + 3.84, "Losa de techo +6.95 (151.14) + techo cajon de escalera +9.45 (31.02) + techo cuarto de bomba (3.84)")
pav_ext = med("area_pisos_exteriores", 324.6 - 143.67, "Losa de solar a -0.20 (324.6) menos huella de la casa: marquesina, galeria, terraza, deck de piscina y aceras interiores")
area_construida = med("area_construida", huella + losa_entrepiso, "Huella N1 + losa N2 (techada)")

# Reticula de predisenio (deducida de ejes de muros; ver SKILL secciones-estructura)
ejes_x = [96.0, 101.8, 105.0, 109.5]              # A, B, C, D
ejes_y = [150.5, 155.3, 161.1]                    # 1, 2, 3   (eje 4 = 163.4 solo en B, C, D: terraza N2)
n_col_full = len(ejes_x) * len(ejes_y)            # 12 columnas hasta techo
n_col_terraza = 3                                 # eje 4 (163.4) en B, C, D hasta N2
n_col = med("n_columnas", n_col_full + n_col_terraza, "Reticula A-D (96.0, 101.8, 105.0, 109.5) x 1-3 (150.5, 155.3, 161.1) + eje 4 (163.4) en B, C, D")
h_col = med("long_columnas", 4 * 9.45 + 8 * 7.0 + 3 * 3.5, "4 columnas del cajon de escalera a +9.45, 8 a +7.00, 3 de la terraza N2 a +3.50")
h_ped = med("long_pedestales", n_col * 1.0, "Arranque de columna de -1.30 (fondo zapata) a -0.30 (viga de amarre), 1.00 m por columna")
vol_col = (h_col + h_ped) * 0.30 * 0.30
n_zap = n_col
vol_zap = med("vol_zapatas", n_zap * 1.2 * 1.2 * 0.30, "%d zapatas aisladas 1.20 x 1.20 x 0.30" % n_zap)
# vigas de amarre: lineas de ejes dentro de la huella + cimiento corrido bajo muros fuera de eje
va_ejes = 3 * 13.5 + 7.7 + 10.6 + 3 * 12.9         # y=150.5/155.3/161.1 (13.5 c/u), y=163.4 (7.7), x=96 (10.6), x=101.8/105/109.5 (12.9)
va_sec = 28.7                                      # muros de bloque N1 (h>=2.4) fuera de ejes: 81.6 m totales - 52.9 m sobre ejes
long_va = med("long_vigas_amarre", va_ejes + va_sec, "Ejes 97.5 m + cimiento corrido bajo muros fuera de eje 28.7 m")
# vigas de entrepiso / techo
vig_n2 = 3 * 13.5 + 7.7 + 10.6 + 3 * 12.9         # 97.5
vig_techo = 3 * 13.5 + 4 * 10.6                   # 82.9
vig_cajon = 2 * (4.5 + 5.9)                        # 20.8
long_vigas = med("long_vigas", vig_n2 + vig_techo + vig_cajon, "Entrepiso 97.5 m + techo 82.9 m + techo cajon de escalera 20.8 m (0.25 x 0.40)")
vol_vigas = long_vigas * 0.25 * 0.40
vol_va = long_va * 0.25 * 0.40

# acero (cuantias tipicas de predisenio)
acero_zap = med("acero_zapatas", n_zap * 17.5, "Parrilla no.4 @ 0.15 ambos sentidos: 17.5 kg por zapata")
acero_col = (h_col + h_ped) * 10.3                 # 4 no.5 + estribos no.3 @ 0.15
acero_vig = (long_vigas + long_va) * 10.3
acero_losa = (losa_entrepiso + losa_techo) * 20.0  # no.4 @ 0.20 doble parrilla
acero_estr = med("acero_estructural", acero_col + acero_vig + acero_losa, "Columnas y vigas 10.3 kg/m (4 no.5 + estribos no.3 @ 0.15); losas 20 kg/m2 (no.4 @ 0.20 doble parrilla)")
encofrado = med("encofrado", (losa_entrepiso + losa_techo) + long_vigas * 1.05 + (h_col + h_ped) * 1.2, "Fondo de losas + 1.05 m2/m de viga + 1.20 m2/m de columna")

# movimiento de tierra
exc_zap = med("excavacion_zapatas", n_zap * 1.8 * 1.8 * 1.2, "%d x (1.20+0.60)^2 x 1.20 de profundidad (terreno -0.10 a fondo -1.30)" % n_zap)
exc_va = med("excavacion_vigas", long_va * 0.65 * 0.60, "Zanja 0.65 x 0.60 por metro de viga de amarre")
horm_enterrado = vol_zap + n_col * 0.09 * 1.0 + long_va * 0.25 * 0.40
relleno = med("relleno", (exc_zap + exc_va - horm_enterrado) + (huella + piso_bomba) * 0.30, "Reposicion de zanjas (excavacion - hormigon enterrado) + 0.30 m bajo losa de piso")
descapote = med("descapote", area_solar * 0.10, "0.10 m de capa vegetal en todo el solar")
bote = med("bote", (horm_enterrado + descapote) * 1.30, "Material desplazado por hormigon enterrado + descapote, con 30 % de esponjamiento")
compactacion = med("compactacion", huella + piso_bomba + pav_ext, "Bajo losa de piso y bajo pavimentos exteriores")

# mamposteria (areas netas de muros de 0.20 del modelo, por altura)
muros_casa = med("area_muros_bloque", 238.5 + 11.0 + 290.2 + 6.3 + 60.6, "N1 muros h 3.2-3.7 (238.5) + cuarto de bomba (11.0) + N2 (290.2) + antepechos N2 (6.3) + cajon y pretiles techo (60.6); areas netas de Revit")
panete_ext = med("panete_exterior", 2 * (13.5 + 11.1) * 3.5 * 2 + 55.0, "Perimetro 49.2 m x 3.5 m x 2 niveles + cajon de escalera y pretiles (55)")
panete_int = med("panete_interior", 2 * muros_casa - panete_ext, "Dos caras de los muros menos la cara exterior")
plafones = med("panete_plafones", losa_entrepiso + losa_techo - 31.02 - 3.84 + 31.02, "Cara inferior de losas de entrepiso y techo (incluye plafon del cajon)")
dinteles = med("dinteles", 17.7 + 13.9 + 8.5, "Suma de anchos: puertas 17.7 m + ventanas 13.9 m + escaparates 8.5 m")
cerca_area = med("area_cerca", long_cerca * 2.0, "Cerca de bloque h 2.00 m en los tres linderos modelados")

# terminaciones
pisos_int = med("area_pisos_interiores", huella + losa_entrepiso, "Piso N1 (143.67) + piso N2 (165.47)")
banos = [("Bano principal N2", 3.46, 2.00), ("Bano dormitorio 1 N2", 2.40, 1.80), ("Bano dormitorio 2 N2", 3.90, 1.80),
         ("W.C. principal N2", 2.60, 2.34), ("W.C. dormitorio 2 N2", 1.80, 1.60), ("Bano de servicio N1", 2.20, 1.80)]
rev_banos = med("revestimiento_banos", sum(2 * (a + b) * 2.10 for _, a, b in banos), "Perimetro x 2.10 m de 4 banos + 2 W.C. (dimensiones acotadas en planta)")
rev_cocina = med("revestimiento_cocina", (3.15 + 1.10 + 2.80) * 0.60, "Salpicadero 0.60 m sobre 7.05 m de encimera en L y frente de nevera")
pintura = med("pintura", panete_int + panete_ext + plafones, "Muros interiores + exteriores + plafones, 2 manos")
fino_techo = med("fino_techo", losa_techo, "Fino e impermeabilizacion sobre losas de techo")
puertas = q["puertas"]
p_principal = [p for p in puertas if p["familia"].startswith("Door-TruStile") and p["ancho_m"] >= 0.95]
p_corr = [p for p in puertas if "Corredera" in p["familia"]]
p_int = [p for p in puertas if p not in p_principal and p not in p_corr]
area_corr = med("area_correderas", sum(p["ancho_m"] * p["alto_m"] for p in p_corr), "3 correderas 1.70 x 2.10 + 1 de 1.30 x 2.00")
area_vent = med("area_ventanas", sum(v["ancho_m"] * v["alto_m"] for v in q["ventanas"]), "9 ventanas: 6 de 1.50 x 1.20, 1.00 x 1.00, 0.80 x 0.80, 3.10 x 1.40")
area_escap = med("area_escaparates", 3 * 1.39 * 2.32 + 3 * 1.39 * 0.57 + 2 * 1.13 * 2.32 + 2 * 1.13 * 0.88 + 1.4 * (0.59 + 0.77 + 2.35 + 0.73 + 1.55), "15 paneles de muro cortina (escaparates) medidos por caja")
barandas = med("barandas", 2 * 3.5 + 5.84 + 7.7 + 2.9, "Escalera 2 tramos (7.0) + balcon (5.84) + terraza N2 (10.6)")
gab_bajos = med("gabinetes_bajos", 3.15 + 1.10 + 2.80 + 2.05, "Encimera en L (3.15 + 1.10) + frente 2.80 + isla 2.05")
gab_altos = med("gabinetes_altos", 3 * 0.45 + 2 * 0.39 + 0.49 + 0.49, "Modulos superiores Miele medidos por caja")
tope = med("tope_granito", gab_bajos, "Tope sobre gabinetes bajos e isla")
inodoros = med("inodoros", 5, "ADA_Tank_Toilet: 1 en N1, 4 en N2")
lavamanos = med("lavamanos", 5, "De pie N1, de pie N2, moderno-estante N2, vanity doble N2 (2)")
duchas = med("duchas", 2, "Cubetas de ducha en banos de dormitorios N2")
baneras = med("baneras", 1, "Banera en bano principal")
fregaderos = med("fregaderos", 2, "Fregadero de cocina 2 cubetas + fregadero doble de lavado")
juegos_acc = med("accesorios_bano", 6, "4 banos + 2 W.C.")
escaleras = med("escaleras", 2, "2 tramos de 20 peldanos 0.175/0.28: N1-N2 y N2-techo")

# piscina
pool_l, pool_w, pool_h = 5.60, 2.50, 1.50
pool_fondo = med("piscina_fondo", pool_l * pool_w, "Vaso 5.60 x 2.50 (losa a -1.50)")
pool_muros = med("piscina_muros", 28.3, "Muros del vaso h 1.67 medidos en el modelo (4 tramos)")
pool_exc = med("piscina_excavacion", (pool_l + 0.6) * (pool_w + 0.6) * (pool_h + 0.2), "Vaso + 0.30 m de sobreancho, 1.70 m de profundidad")
pool_horm = med("piscina_hormigon", pool_fondo * 0.20 + pool_muros * 0.20, "Fondo 0.20 + muros 0.20")
pool_acero = med("piscina_acero", pool_horm * 90.0, "90 kg/m3")
pool_rev = med("piscina_revestimiento", pool_fondo + pool_muros, "Fondo + muros interiores")
pool_borde = med("piscina_borde", 2 * (pool_l + pool_w), "Coronacion perimetral")

# ---------------------------------------------------------------- partidas (precio_ref = referencia RD$ 2026, sin indirectos)
def it(cod, desc, cant, ud, precio): return {"cod": cod, "desc": desc, "cant": round(cant, 2), "ud": ud, "precio_ref": precio}
CAP = []
CAP.append(("I", "PRELIMINARES", [
    it("1.01", "Replanteo topográfico (ejes + niveles)", 1, "PA", 45000),
    it("1.02", "Limpieza, desbroce y bote", area_solar, "M2", 125),
    it("1.03", "Nivelación del solar", area_solar, "M2", 95),
    it("1.04", "Cerramiento provisional de obra", per_solar, "ML", 2500),
    it("1.05", "Caseta de obra", 1, "PA", 95000),
    it("1.06", "Descapote (0.10 m)", descapote, "M3", 450),
    it("1.07", "Instalaciones provisionales (agua/luz)", 1, "PA", 65000)]))
CAP.append(("II", "MOVIMIENTO DE TIERRA", [
    it("2.01", "Excavación de zapatas", exc_zap, "M3", 750),
    it("2.02", "Excavación para vigas de amarre", exc_va, "M3", 700),
    it("2.03", "Relleno compactado (zanjas y bajo losa de piso)", relleno, "M3", 850),
    it("2.04", "Compactación mecánica", compactacion, "M2", 95),
    it("2.05", "Bote de material sobrante", bote, "M3", 850)]))
CAP.append(("III", "CIMENTACIÓN", [
    it("3.01", "Hormigón en zapatas aisladas Z1–Z%d, 1.20x1.20x0.30, f'c 210 (incl. solado y encofrado)" % n_zap, vol_zap, "M3", 10500),
    it("3.02", "Acero de refuerzo en zapatas (no.4 @ 0.15)", acero_zap, "KG", 98),
    it("3.03", "Vigas de amarre 0.25x0.40 (hormigón + acero + encofrado)", long_va, "ML", 2300),
    it("3.04", "Losa de piso e=0.10 con malla electrosoldada", huella + piso_bomba, "M2", 1600),
    it("3.05", "Pedestales / arranque de columnas 0.30x0.30", n_col, "UND", 1200)]))
CAP.append(("IV", "ESTRUCTURA", [
    it("4.01", "Columnas de hormigón armado 0.30x0.30 (%.1f m totales)" % h_col, n_col, "UND", 6500),
    it("4.02", "Vigas estructurales 0.25x0.40 (hormigón)", long_vigas, "ML", 900),
    it("4.03", "Losa de entrepiso maciza e=0.15 (hormigón)", losa_entrepiso, "M2", 1550),
    it("4.04", "Losa de techo maciza e=0.15 (hormigón)", losa_techo, "M2", 1600),
    it("4.05", "Escalera de hormigón armado (tramo de 20 peldaños)", escaleras, "UND", 65000),
    it("4.06", "Acero estructural en columnas, vigas y losas", acero_estr, "KG", 95),
    it("4.07", "Encofrado de losas, vigas y columnas", encofrado, "M2", 560)]))
CAP.append(("V", "ALBAÑILERÍA", [
    it("5.01", "Muros de block 6\" y 8\" (incl. acero y relleno de huecos)", muros_casa, "M2", 1250),
    it("5.02", "Dinteles y encadenados sobre vanos", dinteles, "ML", 1650),
    it("5.03", "Pañete interior", panete_int, "M2", 380),
    it("5.04", "Pañete exterior", panete_ext, "M2", 420),
    it("5.05", "Pañete en plafones (bajo losas)", plafones, "M2", 420),
    it("5.06", "Cerca perimetral de block h=2.00 m (linderos O, E y N)", cerca_area, "M2", 1250),
    it("5.07", "Cimiento corrido y columnas de cerca", long_cerca, "ML", 3200)]))
CAP.append(("VI", "TERMINACIONES", [
    it("6.01", "Pisos de porcelanato 0.60x0.60 (interiores N1 y N2)", pisos_int, "M2", 1850),
    it("6.02", "Pisos exteriores antideslizantes (marquesina, galería, terraza, deck)", pav_ext, "M2", 1450),
    it("6.03", "Revestimiento de baños h=2.10 (4 baños + 2 W.C.)", rev_banos, "M2", 1250),
    it("6.04", "Revestimiento de cocina (salpicadero)", rev_cocina, "M2", 1150),
    it("6.05", "Fino de techo e impermeabilización", fino_techo, "M2", 650),
    it("6.06", "Pintura interior y exterior (2 manos sobre sellador)", pintura, "M2", 210),
    it("6.07", "Puerta principal 1.00x2.40", len(p_principal), "UND", 65000),
    it("6.08", "Puertas interiores de madera (0.80–0.90)", len(p_int), "UND", 15000),
    it("6.09", "Baranda metálica (escalera, balcón y terraza)", barandas, "ML", 7800),
    it("6.10", "Ventanas de aluminio + vidrio", area_vent, "M2", 7500),
    it("6.11", "Puertas corredizas de aluminio + vidrio (terraza/balcón)", area_corr, "M2", 8500),
    it("6.12", "Escaparates / fachada de vidrio (muro cortina)", area_escap, "M2", 9500),
    it("6.13", "Gabinetes de cocina bajos e isla", gab_bajos, "ML", 18000),
    it("6.14", "Gabinetes de cocina altos", gab_altos, "ML", 12000),
    it("6.15", "Tope de granito en cocina e isla", tope, "ML", 9500),
    it("6.16", "Fregaderos + grifería (cocina y lavado)", fregaderos, "UND", 12500),
    it("6.17", "Inodoros", inodoros, "UND", 12000),
    it("6.18", "Lavamanos (incl. vanity doble)", lavamanos, "UND", 6800),
    it("6.19", "Duchas + mezcladoras", duchas, "UND", 8500),
    it("6.20", "Bañera + mezcladora", baneras, "UND", 45000),
    it("6.21", "Accesorios de baño (juego)", juegos_acc, "UND", 4500)]))
CAP.append(("VII", "INSTALACIONES ELÉCTRICAS", [
    it("7.01", "Canalización PVC", 1, "PA", 18000),
    it("7.02", "Cableado eléctrico", 1, "PA", 85000),
    it("7.03", "Panel eléctrico", 1, "UND", 85000),
    it("7.04", "Tomacorrientes e interruptores", 1, "PA", 165000),
    it("7.05", "Luminarias", 1, "PA", 75000)]))
CAP.append(("VIII", "INSTALACIONES SANITARIAS", [
    it("8.01", "Red de agua potable", 1, "PA", 10000),
    it("8.02", "Red sanitaria", 1, "PA", 150000),
    it("8.03", "Instalación de aparatos sanitarios", 1, "PA", 50000),
    it("8.04", "Grifería y accesorios", 1, "PA", 60000),
    it("8.05", "Cisterna, bomba y conexiones", 1, "PA", 195000)]))
CAP.append(("IX", "PISCINA Y CUARTO DE BOMBA", [
    it("9.01", "Excavación del vaso", pool_exc, "M3", 750),
    it("9.02", "Hormigón armado del vaso (fondo y muros 0.20, impermeable)", pool_horm, "M3", 11500),
    it("9.03", "Acero de refuerzo del vaso", pool_acero, "KG", 95),
    it("9.04", "Impermeabilización y revestimiento interior", pool_rev, "M2", 2850),
    it("9.05", "Coronación / borde perimetral", pool_borde, "ML", 2200),
    it("9.06", "Equipo de filtración, bomba, tuberías y accesorios", 1, "PA", 185000)]))

spec = {
    "slug": SLUG,
    "encabezado": {"provincia": "PUERTO PLATA", "municipio": "SAN FELIPE", "sector": "CERROMAR",
                    "titulo": "PRESUPUESTO VIVIENDA UNIFAMILIAR 2 NIVELES", "fecha": __import__("datetime").date.today().strftime("%d/%m/%Y"),
                    "proyecto": "CASA MODELO"},
    "objetivo_directo": 7000000.00,
    "unidades": 5,                        # 5 casas iguales: el PDF anade una barra final con el total x 5
    "mostrar_ajuste": False, "mostrar_fuentes": False, "mostrar_notas": False, "mostrar_memoria": False,   # el cliente solo quiere tabla + memoria de cantidades               # el cliente no quiere ver el factor de ajuste en el PDF (queda solo en built/presupuesto_<slug>.json)
    "ajuste_en": "1.07",                      # partida alzada que absorbe el residuo de redondeo
    "indirectos": [("10.01", "DIRECCIÓN TÉCNICA Y RESP. ADMINISTRATIVA", 3.0), ("10.02", "PERSONAL FIJO EN OBRA", 2.0), ("10.03", "IMPREVISTOS", 2.0)],
    "capitulos": [{"num": n, "nombre": nm, "partidas": ps} for n, nm, ps in CAP],
    "medidas": {k: {"valor": v[0], "nota": v[1]} for k, v in MEDIDAS.items()},
    "resumen": {"area_solar": round(area_solar, 2), "huella": huella, "losa_n2": losa_entrepiso, "area_construida": round(area_construida, 2),
                 "techo": round(losa_techo, 2), "pav_ext": round(pav_ext, 2), "columnas": n_col, "zapatas": n_zap},
    "fuentes": [
        "Cemento gris 94 lb: RD$ 535/funda (controlobra.ai, 2026); block 6\": RD$ 38/ud; arena RD$ 1,973/m3 y grava RD$ 1,700/m3 puestos en obra (controlobra.ai, ago. 2026); varilla G60: RD$ 3,300/qq (controlobra.ai, 2026).",
        "Mano de obra: salario minimo de construccion +20 % (Res. ago. 2026): maestro RD$ 2,942-3,530/dia, ayudante RD$ 1,260-1,512/dia (Infobae/Hoy, 25-08-2026).",
    ],
    "notas": [
        "Cantidades medidas sobre el modelo Revit 'PLANTA CASA 32 ITALIANO' (muros, losas, puertas, ventanas, escaparates, aparatos, escaleras, piscina).",
        "La estructura no está modelada: capítulos III y IV son un PREDISEÑO (columnas 0.30x0.30, zapatas aisladas 1.20x1.20x0.30 a -1.30, vigas de amarre y vigas 0.25x0.40, losas macizas e=0.15, f'c 210 kg/cm2, fy 4200) sobre una retícula de 15 columnas deducida de los ejes de muros. Debe validarse con el cálculo y los planos del ingeniero estructural.",
        "Precios unitarios en RD$ (2026), materiales + mano de obra + equipo, sin indirectos.",
        "Instalaciones eléctricas y sanitarias no están modeladas: se presupuestan por partidas alzadas de referencia.",
        "No incluye: closets y vestidor, verja y portón frontal, aires acondicionados, calentador, mobiliario, jardinería, acometidas ante EDENORTE/CORAAPPLATA ni permisos.",
    ],
}
out = os.path.join(HERE, "built", "presupuesto_spec_%s.json" % SLUG)
io.open(out, "w", encoding="utf-8").write(json.dumps(spec, ensure_ascii=False, indent=1))
tot = sum(p["cant"] * p["precio_ref"] for c in CAP for p in c[2])
print("spec ->", out); print("directo con precios de referencia: RD$ {:,.2f}  (objetivo 7,000,000 -> factor {:.3f})".format(tot, 7000000.0 / tot))
for n, nm, ps in CAP: print("  %-5s %-32s RD$ %14s" % (n, nm, "{:,.2f}".format(sum(p["cant"] * p["precio_ref"] for p in ps))))
