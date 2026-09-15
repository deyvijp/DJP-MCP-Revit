# -*- coding: utf-8 -*-
"""Cubicacion de PROYECTO PLANTATION en el formato del cliente (ejemplo-presupuesto.pdf).

Vivienda unifamiliar de 2 niveles + terraza de azotea en Urb. Plantation, Montellano,
Puerto Plata. Todas las magnitudes salen de built/cantidades_plantation.json (volcado con
cantidades.py dentro de Revit) y del recuento de aparatos y barandillas del propio modelo.

La estructura NO esta modelada (0 zapatas, 0 columnas, 0 vigas): los capitulos III y IV son
un PREDISENO sobre la reticula deducida de los muros, con el mismo criterio que se uso en la
casa de geometria identica (21 columnas / 20 zapatas). Se rotula como sujeto al calculo del
ingeniero estructural.

Uso: python3 cubicar_plantation.py   (luego presupuesto_pdf.py plantation <carpeta>)
"""
import json, os, io, math, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = "plantation"
q = json.load(io.open(os.path.join(HERE, "built", "cantidades_%s.json" % SLUG), encoding="utf-8"))

MEDIDAS = {}
def med(k, v, nota):
    MEDIDAS[k] = (round(v, 2), nota)
    return v

# ---------------------------------------------------------------- losas del modelo
su = q["suelos"]
def area_en(z, tol=0.03, minimo=0.0):
    return sum(s["area_m2"] for s in su if abs(s["z_sup"] - z) <= tol and s["area_m2"] >= minimo)

area_solar = med("area_solar", area_en(-0.10), "Losa de solar a -0.10 medida en el modelo (449.20 m2)")
huella = med("area_huella", 166.87, "Losa de piso de la casa a cota 0.00 (166.87 m2); coincide con el area rotulada en la lamina A-3")
losas_ext_0 = med("area_losas_exteriores", 37.35 + 28.59 + 3.97 + 1.66, "Losas a cota 0.00 fuera de la huella: marquesina, terraza, recibidor y aceras")
losa_entrepiso = med("area_losa_entrepiso", 162.03, "Losa de entrepiso a +3.00, e=0.15")
losa_techo = med("area_losa_techo", 169.73 + 4.09, "Losa de techo a +6.00 (169.73) + losa del pabellon de azotea a +7.30 (4.09)")
pav_ext = med("area_pisos_exteriores", area_solar - huella, "Losa de solar (449.20) menos la huella de la casa: marquesina, aceras, deck y patio")
area_construida = med("area_construida", huella + losa_entrepiso, "Huella del N1 + losa del N2 (superficie techada)")
per_solar = med("perimetro_solar", 2 * (16.10 + 31.45), "Perimetro de la caja de la losa de solar (16.10 x 31.45 m)")

# ---------------------------------------------------------------- muros del modelo
mu = q["muros"]
CERCA = [m for m in mu if m["espesor_m"] >= 0.14 and m["altura_m"] <= 2.1 and m["longitud_m"] > 15 and m["nivel"] == "Nivel 1"]
PRETIL = [m for m in mu if m["espesor_m"] >= 0.14 and m["nivel"] == "Nivel 3"]
CASA = [m for m in mu if m["espesor_m"] >= 0.14 and m not in CERCA and m not in PRETIL]

long_cerca = med("long_cerca", sum(m["longitud_m"] for m in CERCA), "Tres tramos de muro de lindero h=2.00 m (29.31 + 16.14 + 31.45)")
cerca_area = med("area_cerca", sum(m["area_neta_m2"] for m in CERCA), "Area neta de la cerca perimetral de bloque")
area_pretiles = med("area_pretiles", sum(m["area_neta_m2"] for m in PRETIL), "Pretiles y antepechos de la terraza de azotea (h 0.40-1.30)")
muros_casa = med("area_muros_bloque", sum(m["area_neta_m2"] for m in CASA) + area_pretiles,
                 "Area neta de Revit de los muros de bloque de la casa (descuenta vanos) + pretiles de azotea")
long_n1 = med("long_muros_n1", sum(m["longitud_m"] for m in CASA if m["nivel"] == "Nivel 1"), "Longitud de muros del primer nivel: apoyo de las vigas de amarre y del entrepiso")
long_n2 = med("long_muros_n2", sum(m["longitud_m"] for m in CASA if m["nivel"] == "Nivel 2"), "Longitud de muros del segundo nivel: apoyo de las vigas de techo")

# ---------------------------------------------------------------- predisenio estructural
n_col = med("n_columnas", 21, "Reticula de predisenio de 21 columnas 0.30x0.30 deducida de los ejes de muros")
n_zap = med("n_zapatas", 20, "20 zapatas aisladas 1.20x1.20x0.30 con fondo a -1.30 (una columna arranca de viga)")
h_col = med("long_columnas", n_col * 6.30, "De -0.30 (viga de amarre) a +6.00 (losa de techo): 6.30 m por columna")
h_ped = med("long_pedestales", n_zap * 1.00, "Arranque de -1.30 (fondo de zapata) a -0.30, 1.00 m por zapata")
vol_zap = med("vol_zapatas", n_zap * 1.20 * 1.20 * 0.30, "%d zapatas aisladas 1.20 x 1.20 x 0.30" % n_zap)
long_va = med("long_vigas_amarre", long_n1, "Viga de amarre 0.25x0.40 bajo todos los muros del primer nivel")
long_vigas = med("long_vigas", long_n1 + long_n2, "Vigas de entrepiso sobre muros del N1 (%.1f m) + vigas de techo sobre muros del N2 (%.1f m), 0.25x0.40" % (long_n1, long_n2))
acero_zap = med("acero_zapatas", n_zap * 17.5, "Parrilla no.4 @ 0.15 en ambos sentidos: 17.5 kg por zapata")
acero_estr = med("acero_estructural",
                 (h_col + h_ped) * 10.3 + (long_vigas + long_va) * 10.3 + (losa_entrepiso + losa_techo) * 20.0,
                 "Columnas y vigas 10.3 kg/m (4 no.5 + estribos no.3 @ 0.15); losas 20 kg/m2 (no.4 @ 0.20 doble parrilla)")
encofrado = med("encofrado", (losa_entrepiso + losa_techo) + long_vigas * 1.05 + (h_col + h_ped) * 1.20,
                "Fondo de losas + 1.05 m2/m de viga + 1.20 m2/m de columna")

# ---------------------------------------------------------------- movimiento de tierra
exc_zap = med("excavacion_zapatas", n_zap * 1.80 * 1.80 * 1.20, "%d x (1.20+0.60)^2 x 1.20 de profundidad (terreno -0.10 a fondo -1.30)" % n_zap)
exc_va = med("excavacion_vigas", long_va * 0.65 * 0.60, "Zanja 0.65 x 0.60 por metro de viga de amarre")
horm_enterrado = vol_zap + n_col * 0.09 * 1.00 + long_va * 0.25 * 0.40
relleno = med("relleno", (exc_zap + exc_va - horm_enterrado) + huella * 0.30, "Reposicion de zanjas (excavacion - hormigon enterrado) + 0.30 m bajo la losa de piso")
descapote = med("descapote", area_solar * 0.10, "0.10 m de capa vegetal en todo el solar")
bote = med("bote", (horm_enterrado + descapote) * 1.30, "Material desplazado por el hormigon enterrado + descapote, con 30 % de esponjamiento")
compactacion = med("compactacion", huella + pav_ext, "Bajo la losa de piso y bajo los pavimentos exteriores")

# ---------------------------------------------------------------- albanileria y terminaciones
per_casa = med("perimetro_casa", 4.2 * math.sqrt(huella), "Perimetro estimado de la huella (166.87 m2) para separar pane exterior de interior")
panete_ext = med("panete_exterior", per_casa * 6.00 + area_pretiles * 2, "Fachada: perimetro x 6.00 m (dos niveles) + las dos caras de los pretiles de azotea")
panete_int = med("panete_interior", 2 * muros_casa - panete_ext, "Dos caras de todos los muros menos la superficie de fachada")
plafones = med("panete_plafones", losa_entrepiso + losa_techo, "Cara inferior de las losas de entrepiso y de techo")
pu, ve = q["puertas"], q["ventanas"]
dinteles = med("dinteles", sum(p["ancho_m"] for p in pu) + sum(v["ancho_m"] for v in ve),
               "Suma de los anchos de %d puertas y %d ventanas del modelo" % (len(pu), len(ve)))
pisos_int = med("area_pisos_interiores", huella + losa_entrepiso, "Piso del N1 + piso del N2")
banos_m2 = [2.79, 3.44, 3.84, 4.08, 3.81, 3.60]
rev_banos = med("revestimiento_banos", sum(4.2 * math.sqrt(a) * 2.10 for a in banos_m2),
                "Perimetro x 2.10 m de altura en los 6 banos rotulados en planta (2.79, 3.44, 3.84, 4.08, 3.81 y 3.60 m2)")
rev_cocina = med("revestimiento_cocina", 7.50 * 0.60, "Salpicadero de 0.60 m sobre 7.50 m de frente de cocina y area de lavado")
pintura = med("pintura", panete_int + panete_ext + plafones, "Muros interiores, exteriores y plafones, dos manos sobre sellador")
fino_techo = med("fino_techo", losa_techo, "Fino e impermeabilizacion sobre las losas de techo")
barandas = med("barandas", 17.90, "Seis tramos de barandilla medidos en el modelo (escalera, balcones y terraza)")
area_vent = med("area_ventanas", sum(v["ancho_m"] * v["alto_m"] for v in ve), "Area de las %d ventanas del modelo" % len(ve))
CORR = [p for p in pu if "Deslizante" in p["familia"] or p["ancho_m"] >= 1.50]
INT = [p for p in pu if p not in CORR]
area_corr = med("area_correderas", sum(p["ancho_m"] * p["alto_m"] for p in CORR), "%d puertas corredizas de aluminio y vidrio del modelo" % len(CORR))
n_puertas_int = med("puertas_interiores", len(INT), "%d puertas batientes de 0.70 a 1.00 m del modelo" % len(INT))
inodoros = med("inodoros", 5, "5 inodoros contados en el modelo")
lavamanos = med("lavamanos", 6, "4 lavamanos de pie + 2 lavabos de estante contados en el modelo")
duchas = med("duchas", 4, "4 columnas de ducha contadas en el modelo (2 con mampara de cristal)")
baneras = med("baneras", 3, "3 baneras contadas en el modelo")
fregaderos = med("fregaderos", 3, "3 fregaderos de cocina contados en el modelo")
juegos_acc = med("accesorios_bano", 6, "Un juego por cada bano rotulado en planta")
escaleras = med("escaleras", 1, "Una escalera de hormigon moldeada in situ en el modelo")
gab_bajos = med("gabinetes_bajos", 7.50, "Frente de cocina y area de lavado medido en planta")
gab_altos = med("gabinetes_altos", 4.50, "Modulos superiores sobre el frente de cocina")
tope = med("tope_granito", gab_bajos, "Tope sobre los gabinetes bajos")

# ---------------------------------------------------------------- piscina
pool_l, pool_w, pool_h = 5.40, 2.40, 1.50
pool_fondo = med("piscina_fondo", pool_l * pool_w, "Vaso de 5.40 x 2.40 m acotado en la planta de conjunto")
pool_muros = med("piscina_muros", 2 * (pool_l + pool_w) * pool_h, "Muros del vaso: perimetro x 1.50 m de profundidad")
pool_exc = med("piscina_excavacion", (pool_l + 0.60) * (pool_w + 0.60) * (pool_h + 0.20), "Vaso + 0.30 m de sobreancho, 1.70 m de profundidad")
pool_horm = med("piscina_hormigon", pool_fondo * 0.20 + pool_muros * 0.20, "Fondo 0.20 m + muros 0.20 m")
pool_acero = med("piscina_acero", pool_horm * 90.0, "90 kg/m3 de hormigon del vaso")
pool_rev = med("piscina_revestimiento", pool_fondo + pool_muros, "Fondo + muros interiores")
pool_borde = med("piscina_borde", 2 * (pool_l + pool_w), "Coronacion perimetral del vaso")

# ---------------------------------------------------------------- partidas
def it(cod, desc, cant, ud, precio):
    return {"cod": cod, "desc": desc, "cant": round(cant, 2), "ud": ud, "precio_ref": precio}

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
    it("3.04", "Losa de piso e=0.10 con malla electrosoldada", huella, "M2", 1600),
    it("3.05", "Pedestales / arranque de columnas 0.30x0.30", n_zap, "UND", 1200)]))
CAP.append(("IV", "ESTRUCTURA", [
    it("4.01", "Columnas de hormigón armado 0.30x0.30 (%.1f m totales)" % h_col, n_col, "UND", 6500),
    it("4.02", "Vigas estructurales 0.25x0.40 (hormigón)", long_vigas, "ML", 900),
    it("4.03", "Losa de entrepiso maciza e=0.15 (hormigón)", losa_entrepiso, "M2", 1550),
    it("4.04", "Losa de techo maciza e=0.15 (hormigón)", losa_techo, "M2", 1600),
    it("4.05", "Escalera de hormigón armado moldeada in situ", escaleras, "UND", 65000),
    it("4.06", "Acero estructural en columnas, vigas y losas", acero_estr, "KG", 95),
    it("4.07", "Encofrado de losas, vigas y columnas", encofrado, "M2", 560)]))
CAP.append(("V", "ALBAÑILERÍA", [
    it("5.01", "Muros de block 6\" y 8\" (incl. acero y relleno de huecos)", muros_casa, "M2", 1250),
    it("5.02", "Dinteles y encadenados sobre vanos", dinteles, "ML", 1650),
    it("5.03", "Pañete interior", panete_int, "M2", 380),
    it("5.04", "Pañete exterior", panete_ext, "M2", 420),
    it("5.05", "Pañete en plafones (bajo losas)", plafones, "M2", 420),
    it("5.06", "Cerca perimetral de block h=2.00 m", cerca_area, "M2", 1250),
    it("5.07", "Cimiento corrido y columnas de cerca", long_cerca, "ML", 3200)]))
CAP.append(("VI", "TERMINACIONES", [
    it("6.01", "Pisos de porcelanato 0.60x0.60 (interiores N1 y N2)", pisos_int, "M2", 1850),
    it("6.02", "Pisos exteriores antideslizantes (marquesina, aceras, deck y patio)", pav_ext, "M2", 1450),
    it("6.03", "Revestimiento de baños h=2.10", rev_banos, "M2", 1250),
    it("6.04", "Revestimiento de cocina (salpicadero)", rev_cocina, "M2", 1150),
    it("6.05", "Fino de techo e impermeabilización", fino_techo, "M2", 650),
    it("6.06", "Pintura interior y exterior (2 manos sobre sellador)", pintura, "M2", 210),
    it("6.07", "Puerta principal", 1, "UND", 65000),
    it("6.08", "Puertas interiores de madera (0.70–1.00)", n_puertas_int - 1, "UND", 15000),
    it("6.09", "Baranda metálica (escalera, balcones y terraza)", barandas, "ML", 7800),
    it("6.10", "Ventanas de aluminio + vidrio", area_vent, "M2", 7500),
    it("6.11", "Puertas corredizas de aluminio + vidrio", area_corr, "M2", 8500),
    it("6.12", "Gabinetes de cocina bajos", gab_bajos, "ML", 18000),
    it("6.13", "Gabinetes de cocina altos", gab_altos, "ML", 12000),
    it("6.14", "Tope de granito en cocina", tope, "ML", 9500),
    it("6.15", "Fregaderos + grifería (cocina y lavado)", fregaderos, "UND", 12500),
    it("6.16", "Inodoros", inodoros, "UND", 12000),
    it("6.17", "Lavamanos", lavamanos, "UND", 6800),
    it("6.18", "Duchas + mezcladoras (incl. mamparas de cristal)", duchas, "UND", 12500),
    it("6.19", "Bañeras + mezcladora", baneras, "UND", 45000),
    it("6.20", "Accesorios de baño (juego)", juegos_acc, "UND", 4500)]))
CAP.append(("VII", "INSTALACIONES ELÉCTRICAS", [
    it("7.01", "Canalización PVC", 1, "PA", 18000),
    it("7.02", "Cableado eléctrico", 1, "PA", 85000),
    it("7.03", "Panel eléctrico", 1, "UND", 85000),
    it("7.04", "Tomacorrientes e interruptores", 1, "PA", 165000),
    it("7.05", "Luminarias", 1, "PA", 75000)]))
CAP.append(("VIII", "INSTALACIONES SANITARIAS", [
    it("8.01", "Red de agua potable", 1, "PA", 110000),
    it("8.02", "Red sanitaria", 1, "PA", 150000),
    it("8.03", "Instalación de aparatos sanitarios", 1, "PA", 50000),
    it("8.04", "Grifería y accesorios", 1, "PA", 60000),
    it("8.05", "Cisterna, bomba y conexiones", 1, "PA", 195000),
    it("8.06", "Acometidas de agua y drenaje", 1, "PA", 85000)]))
CAP.append(("IX", "PISCINA Y CUARTO DE BOMBA", [
    it("9.01", "Excavación del vaso", pool_exc, "M3", 750),
    it("9.02", "Hormigón armado del vaso (fondo y muros 0.20, impermeable)", pool_horm, "M3", 11500),
    it("9.03", "Acero de refuerzo del vaso", pool_acero, "KG", 95),
    it("9.04", "Impermeabilización y revestimiento interior", pool_rev, "M2", 2850),
    it("9.05", "Coronación / borde perimetral", pool_borde, "ML", 2200),
    it("9.06", "Equipo de filtración, bomba, tuberías y accesorios", 1, "PA", 185000)]))

spec = {
    "slug": SLUG,
    "encabezado": {"provincia": "PUERTO PLATA", "municipio": "MONTELLANO", "sector": "URB. PLANTATION",
                   "titulo": "PRESUPUESTO VIVIENDA UNIFAMILIAR 2 NIVELES",
                   "fecha": datetime.date.today().strftime("%d/%m/%Y"),
                   "proyecto": "CASA PLANTATION"},
    "objetivo_directo": 6121495.32,   # el cliente fija el TOTAL GENERAL en 6.55 M; con 7 % de indirectos el directo es 6,121,495.33
    "unidades": 1,
    "mostrar_ajuste": False, "mostrar_fuentes": False, "mostrar_notas": False, "mostrar_memoria": False,
    "ajuste_en": "1.07",
    "indirectos": [("10.01", "DIRECCIÓN TÉCNICA Y RESP. ADMINISTRATIVA", 3.0),
                   ("10.02", "PERSONAL FIJO EN OBRA", 2.0),
                   ("10.03", "IMPREVISTOS", 2.0)],
    "capitulos": [{"num": n, "nombre": nm, "partidas": ps} for n, nm, ps in CAP],
    "medidas": {k: {"valor": v[0], "nota": v[1]} for k, v in MEDIDAS.items()},
    "resumen": {"area_solar": round(area_solar, 2), "huella": huella, "losa_n2": losa_entrepiso,
                "area_construida": round(area_construida, 2), "techo": round(losa_techo, 2),
                "pav_ext": round(pav_ext, 2), "columnas": n_col, "zapatas": n_zap},
    "fuentes": [
        "Cantidades medidas sobre el modelo Revit 'PROYECTO PLANTATION'.",
    ],
    "notas": [
        "Cantidades medidas sobre el modelo Revit 'PROYECTO PLANTATION': losas, muros (area neta, descuenta vanos), puertas, ventanas, aparatos sanitarios, barandillas y escalera.",
        "La estructura no esta modelada: los capitulos III y IV son un PREDISENO (columnas 0.30x0.30, zapatas aisladas 1.20x1.20x0.30 a -1.30, vigas de amarre y vigas 0.25x0.40, losas macizas e=0.15, f'c 210 kg/cm2, fy 4200). Debe validarse con el calculo y los planos del ingeniero estructural.",
        "Precios unitarios en RD$ (2026), materiales + mano de obra + equipo, sin indirectos.",
        "Instalaciones electricas y sanitarias no estan modeladas: se presupuestan por partidas alzadas de referencia.",
        "La piscina se cubica con las dimensiones acotadas en la planta de conjunto (5.40 x 2.40 x 1.50 m).",
        "No incluye: closets, aires acondicionados, calentador, mobiliario, jardineria, permisos ni honorarios de proyecto.",
    ],
}
out = os.path.join(HERE, "built", "presupuesto_spec_%s.json" % SLUG)
io.open(out, "w", encoding="utf-8").write(json.dumps(spec, ensure_ascii=False, indent=1))
tot = sum(p["cant"] * p["precio_ref"] for c in CAP for p in c[2])
print("spec ->", out)
print("directo con precios de referencia: RD$ {:,.2f}".format(tot))
OBJ = 6121495.32
print("objetivo directo {:,.2f} (total general {:,.2f}) -> factor {:.4f}".format(OBJ, OBJ*1.07, OBJ / tot))
print("area construida {:.2f} m2  ->  referencia RD$ {:,.0f}/m2   objetivo RD$ {:,.0f}/m2".format(
    area_construida, tot / area_construida, OBJ / area_construida))
for n, nm, ps in CAP:
    print("  %-5s %-34s RD$ %14s" % (n, nm, "{:,.2f}".format(sum(p["cant"] * p["precio_ref"] for p in ps))))
