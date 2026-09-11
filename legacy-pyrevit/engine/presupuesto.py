#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Presupuesto de obra a partir de cantidades del modelo (built/cantidades_<slug>.json) y la lista de precios (precios_rd.json).
Uso: /usr/bin/python3 presupuesto.py <slug> [carpeta_salida] [--precios otro.json]
Salidas: Presupuesto_<slug>.md (tabla por capitulos + resumen con indirectos), Presupuesto_<slug>.csv (partidas) y Cantidades_<slug>.md (memoria de calculo de cantidades).
Reglas de medicion (documentadas en cada partida del JSON de precios) y criterios de clasificacion de elementos abajo (clasificar())."""
import sys, os, json, io, csv, datetime

HERE = os.path.dirname(os.path.abspath(__file__))

def clasificar(q):
    """Deriva magnitudes de obra desde el volcado de Revit. Devuelve dict de magnitudes y notas de calculo."""
    n = {}; notas = []
    suelos = q["suelos"]
    # losas de la casa: excluir el solar (area > 200 m2) y aceras (fuera de la huella se detecta por area grande y z <= 0)
    casa = [s for s in suelos if s["area_m2"] < 200]
    solar = [s for s in suelos if s["area_m2"] >= 200]
    entre = [s for s in casa if 2.4 <= s["z_sup"] <= 3.6 and s["area_m2"] > 20]
    techo = [s for s in casa if 5.4 <= s["z_sup"] <= 6.6 and s["area_m2"] > 20]
    # losa de piso = losas a cota 0 cuyo centro cae bajo la losa de techo (huella de la casa); las demas a cota 0 son aceras/accesos exteriores
    hc = max(techo, key=lambda s: s["area_m2"])["caja"] if techo else None
    def bajo_techo(s):
        if hc is None: return True
        cx, cy = (s["caja"][0] + s["caja"][2]) / 2.0, (s["caja"][1] + s["caja"][3]) / 2.0
        return hc[0] - 0.5 <= cx <= hc[2] + 0.5 and hc[1] - 0.5 <= cy <= hc[3] + 0.5
    cota0 = [s for s in casa if -0.5 < s["z_sup"] <= 0.05 and s["area_m2"] > 5]
    piso = [s for s in cota0 if bajo_techo(s)]
    ext0 = [s for s in cota0 if not bajo_techo(s)]
    n["area_aceras_modelo"] = round(sum(s["area_m2"] for s in ext0), 1)
    n["area_solar"] = round(max([s["area_m2"] for s in solar] + [0]), 1)
    n["area_losa_piso"] = round(sum(s["area_m2"] for s in piso), 1)
    n["area_losa_entrepiso"] = round(sum(s["area_m2"] for s in entre), 1)
    n["area_losa_techo"] = round(sum(s["area_m2"] for s in techo), 1)
    n["area_huella"] = n["area_losa_piso"]
    n["area_construida"] = round(n["area_losa_piso"] + n["area_losa_entrepiso"], 1)
    n["area_losa_entrepiso+techo"] = round(n["area_losa_entrepiso"] + n["area_losa_techo"], 1)
    notas.append("Losas de la casa (area < 200 m2): piso %d ud = %.1f m2; entrepiso %d ud = %.1f m2; techo %d ud = %.1f m2. Solar (losa mayor) = %.1f m2." % (len(piso), n["area_losa_piso"], len(entre), n["area_losa_entrepiso"], len(techo), n["area_losa_techo"], n["area_solar"]))
    # perimetro de techo aproximado por la caja de la losa de techo mayor
    if techo:
        t = max(techo, key=lambda s: s["area_m2"]); c = t["caja"]; n["perimetro_techo"] = round(2 * ((c[2] - c[0]) + (c[3] - c[1])), 1)
    else: n["perimetro_techo"] = 0.0
    # muros de bloque de la casa: espesor 0.15-0.25, altura > 2.0; cerca = muros de mas de 15 m o altura <= 2.1 con z bajo
    bloque = [w for w in q["muros"] if 0.14 <= w["espesor_m"] <= 0.26]
    cerca = [w for w in bloque if w["longitud_m"] > 15 or (w["altura_m"] <= 2.1 and w["longitud_m"] > 8)]
    casa_w = [w for w in bloque if w not in cerca]
    n["area_muros_bloque"] = round(sum(w["area_neta_m2"] for w in casa_w), 1)
    n["long_muros"] = round(sum(w["longitud_m"] for w in casa_w), 1)
    n["area_cerca"] = round(sum(w["area_neta_m2"] for w in cerca), 1)
    notas.append("Muros de bloque de la casa: %d tramos, %.1f m, %.1f m2 netos (descontados huecos). Cerca perimetral: %d tramos, %.1f m2 (no incluida en muros de la casa)." % (len(casa_w), n["long_muros"], n["area_muros_bloque"], len(cerca), n["area_cerca"]))
    # estructura
    z = q["estructura"]["zapatas"]; c = q["estructura"]["columnas"]; v = q["estructura"]["vigas"]
    n["vol_zapatas"] = round(sum(e["volumen_m3"] for e in z), 2)
    n["area_zapatas"] = round(sum(e["caja_m"][0] * e["caja_m"][1] for e in z), 1)
    n["vol_columnas"] = round(sum(e["volumen_m3"] for e in c), 2)
    n["vol_vigas"] = round(sum(e["volumen_m3"] for e in v), 2)
    n["long_vigas"] = round(sum(e.get("longitud_m", 0) for e in v), 1)
    n["n_zapatas"] = len(z); n["n_columnas"] = len(c); n["n_vigas"] = len(v)
    # excavacion: zapata + 0.30 de holgura por lado, profundidad hasta fondo (z0) desde terreno -0.10; zanja de vigas 0.65 x 0.60
    exc = sum((e["caja_m"][0] + 0.6) * (e["caja_m"][1] + 0.6) * max(0.0, -0.10 - e["z0"]) for e in z) + n["long_vigas"] * 0.65 * 0.60
    n["excavacion"] = round(exc, 1)
    n["relleno"] = round(n["area_losa_piso"] * 0.30, 1)
    n["bote"] = round(exc * 0.35, 1)
    notas.append("Excavacion: %d zapatas con 0.30 de holgura por lado hasta el fondo (%.2f) mas zanja de vigas de amarre %.1f m x 0.65 x 0.60 = %.1f m3. Relleno compactado bajo losa de piso 0.30 m = %.1f m3. Bote 35 %% de la excavacion." % (len(z), min([e["z0"] for e in z] + [0]), n["long_vigas"], exc, n["relleno"]))
    # carpinteria
    p = q["puertas"]; w = q["ventanas"]
    corr = [d for d in p if d["ancho_m"] >= 1.5 or "orred" in (d["familia"] + d["tipo"]).lower()]
    bat = [d for d in p if d not in corr]
    n["puertas_ancho>=0.95"] = len([d for d in bat if d["ancho_m"] >= 0.95]); n["puertas_ancho<0.95"] = len([d for d in bat if d["ancho_m"] < 0.95])
    n["area_correderas"] = round(sum(d["ancho_m"] * d["alto_m"] for d in corr), 1)
    n["area_ventanas"] = round(sum(d["ancho_m"] * d["alto_m"] for d in w), 1)
    n["n_ventanas"] = len(w)
    notas.append("Puertas: %d batientes (%d de >= 0.95 m, %d interiores) y %d correderas (%.1f m2). Ventanas: %d ud, %.1f m2." % (len(bat), n["puertas_ancho>=0.95"], n["puertas_ancho<0.95"], len(corr), n["area_correderas"], len(w), n["area_ventanas"]))
    # estancias: banos, balcones, escaleras
    names = [e["nombre"].upper() for e in q["estancias"]]
    uniq = []
    for e in q["estancias"]:
        k = (e["nombre"].upper(), e.get("nivel"))
        if k not in uniq: uniq.append(k)
    # banos: etiquetas distintas por posicion (dos banos con el mismo nombre en el mismo nivel cuentan como dos)
    pos = []
    for e in q["estancias"]:
        nm = e["nombre"].upper()
        if ("BANO" in nm or "BA?O" in nm) and "x" in e:
            if not any(abs(e["x"] - px) < 1.0 and abs(e["y"] - py) < 1.0 and e.get("nivel") == pl for px, py, pl in pos): pos.append((e["x"], e["y"], e.get("nivel")))
    banos = len(pos) if pos else len([k for k in uniq if "BANO" in k[0] or "BA?O" in k[0]])
    n["banos"] = max(1, banos)
    n["area_revestimiento_banos"] = round(n["banos"] * 14.0 + 6.0, 1)     # bano tipo 1.5x2.4 con h 2.10 ~ 14 m2 + salpicadero cocina 6 m2
    n["escaleras"] = q.get("escaleras", 0) or (1 if any("ESCALERA" in k[0] for k in uniq) else 0)
    balcones = len([k for k in uniq if "BALCON" in k[0]])
    n["barandas"] = round(n["escaleras"] * 6.0 + balcones * 4.0 + (2.0 if n["area_losa_techo"] else 0.0), 1)
    n["bajantes"] = 4 if n["area_losa_techo"] else 0
    n["area_pisos_interiores"] = round(n["area_construida"] - (n["area_losa_piso"] * 0.25), 1)   # 25 % de la huella se estima exterior (marquesina/terraza)
    n["area_pisos_exteriores"] = round(n["area_losa_piso"] * 0.25 + n.get("area_aceras_modelo", 0.0), 1)   # + aceras y acceso modelados
    notas.append("Estancias detectadas: %d nombres unicos; banos %d; balcones %d; escaleras %d. Pisos interiores = area construida - 25 %% de la huella (marquesina/terraza); pisos exteriores = ese 25 %% + aceras/accesos modelados (%.1f m2)." % (len(uniq), banos, balcones, n["escaleras"], n.get("area_aceras_modelo", 0.0)))
    return n, notas, uniq

def cantidad(regla, n):
    if regla.startswith("fijo:"): return float(regla.split(":")[1])
    if "_x:" in regla:
        base, f = regla.split("_x:"); f = f.split("+")[0]
        val = n.get(base, 0.0) * float(f)
        if "+plafones" in regla: val += n.get("area_losa_entrepiso+techo", 0.0)
        return val
    return float(n.get(regla, 0.0))

def fmt(v): return "{:,.2f}".format(v)

def main():
    slug = sys.argv[1]; out_dir = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else HERE
    precios = os.path.join(HERE, "precios_rd.json")
    if "--precios" in sys.argv: precios = sys.argv[sys.argv.index("--precios") + 1]
    q = json.load(io.open(os.path.join(HERE, "built", "cantidades_%s.json" % slug), encoding="utf-8"))
    P = json.load(io.open(precios, encoding="utf-8"))
    n, notas, uniq = clasificar(q)
    rows = []; total = 0.0
    for cap in P["capitulos"]:
        sub = 0.0
        for pt in cap["partidas"]:
            c = cantidad(pt["regla"], n)
            if c <= 0: continue
            imp = c * pt["precio"]; sub += imp
            rows.append((cap["codigo"], cap["nombre"], pt["cod"], pt["desc"], pt["ud"], c, pt["precio"], imp))
        total += sub
    ind = P["indirectos"]; L = []
    def add(k, pct, base): v = base * pct / 100.0; L.append((k, pct, v)); return v
    dt = add("Direccion tecnica", ind["direccion_tecnica_pct"], total)
    ga = add("Gastos administrativos", ind["gastos_administrativos_pct"], total)
    tr = add("Transporte", ind["transporte_pct"], total)
    sf = add("Seguros y fianzas", ind["seguros_y_fianzas_pct"], total)
    im = add("Imprevistos", ind["imprevistos_pct"], total)
    su = add("Supervision", ind["supervision_pct"], total)
    l6 = add("Ley 6-86 (Fondo de pensiones trabajadores de la construccion)", ind["ley_6_86_pct"], total)
    co = add("CODIA", ind["codia_pct"], total)
    itbis_base = total * ind["itbis_base_materiales_pct"] / 100.0 + dt
    it = itbis_base * ind["itbis_pct"] / 100.0; L.append(("ITBIS %s%% (sobre %s%% del costo directo + direccion tecnica)" % (ind["itbis_pct"], ind["itbis_base_materiales_pct"]), ind["itbis_pct"], it))
    gran = total + sum(v for _, _, v in L)
    mon = P["moneda"]; hoy = datetime.date.today().isoformat()
    if not os.path.exists(out_dir): os.makedirs(out_dir)
    # CSV
    with io.open(os.path.join(out_dir, "Presupuesto_%s.csv" % slug), "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f, delimiter=";"); wr.writerow(["Capitulo", "Codigo", "Partida", "Ud", "Cantidad", "Precio unitario", "Importe"])
        for r in rows: wr.writerow([r[1], r[2], r[3], r[4], "%.2f" % r[5], "%.2f" % r[6], "%.2f" % r[7]])
        wr.writerow([]); wr.writerow(["", "", "COSTO DIRECTO", "", "", "", "%.2f" % total])
        for k, pct, v in L: wr.writerow(["", "", k, "%", "%.2f" % pct, "", "%.2f" % v])
        wr.writerow(["", "", "TOTAL GENERAL", "", "", "", "%.2f" % gran])
    # MD
    md = [u"# PRESUPUESTO DE OBRA · %s" % q["proyecto"], u"", u"Fecha: %s · Moneda: %s · Base de precios: %s (referencia, actualizar con cotizaciones locales) · Cantidades tomadas del modelo Revit `%s`." % (hoy, mon, P["fecha_base"], q["proyecto"]), u"",
          u"Area construida: **%.1f m2** (huella %.1f + entrepiso %.1f) · Solar: %.1f m2 · Costo directo por m2: **%s %s/m2** · Total por m2: **%s %s/m2**" % (n["area_construida"], n["area_losa_piso"], n["area_losa_entrepiso"], n["area_solar"], mon, fmt(total / max(1, n["area_construida"])), mon, fmt(gran / max(1, n["area_construida"]))), u""]
    cur = None
    for r in rows:
        if r[0] != cur:
            cur = r[0]; md += [u"", u"## %s %s" % (r[0], r[1]), u"", u"| Cod. | Partida | Ud | Cantidad | P.U. (%s) | Importe (%s) |" % (mon, mon), u"|---|---|---|---:|---:|---:|"]
        md.append(u"| %s | %s | %s | %s | %s | %s |" % (r[2], r[3], r[4], fmt(r[5]), fmt(r[6]), fmt(r[7])))
    md += [u"", u"## RESUMEN", u"", u"| Concepto | %% | Importe (%s) |" % mon, u"|---|---:|---:|", u"| **COSTO DIRECTO** | | **%s** |" % fmt(total)]
    for k, pct, v in L: md.append(u"| %s | %.1f | %s |" % (k, pct, fmt(v)))
    md += [u"| **TOTAL GENERAL** | | **%s** |" % fmt(gran), u"", u"## NOTAS", u"", u"- Presupuesto de prediseno: precios unitarios de referencia (materiales + mano de obra + equipo, sin indirectos), a validar con cotizaciones en Puerto Plata y la estructura de costos del ingeniero.",
           u"- No incluye: terreno, permisos y tasas (Ayuntamiento, MOPC, MIMARENA), acometidas de EDENORTE/CORAAPPLATA, mobiliario, piscina ni paisajismo salvo lo indicado.", u"- Cantidades: ver `Cantidades_%s.md`." % slug]
    io.open(os.path.join(out_dir, "Presupuesto_%s.md" % slug), "w", encoding="utf-8").write(u"\n".join(md))
    # memoria de cantidades
    cm = [u"# MEMORIA DE CANTIDADES · %s" % q["proyecto"], u"", u"Fuente: `built/cantidades_%s.json` (volcado de Revit %s)." % (slug, hoy), u"", u"## Criterios", u""] + [u"- " + s for s in notas]
    cm += [u"", u"## Magnitudes", u"", u"| Magnitud | Valor |", u"|---|---:|"] + [u"| %s | %s |" % (k, fmt(v) if isinstance(v, float) else v) for k, v in sorted(n.items())]
    cm += [u"", u"## Estancias por nivel", u""]
    for lvl in sorted(set(k[1] for k in uniq)): cm.append(u"- **%s**: %s" % (lvl, u", ".join(sorted(k[0] for k in uniq if k[1] == lvl))))
    io.open(os.path.join(out_dir, "Cantidades_%s.md" % slug), "w", encoding="utf-8").write(u"\n".join(cm))
    print("presupuesto: costo directo %s %s, total %s %s, %.1f m2 construidos -> %s" % (mon, fmt(total), mon, fmt(gran), n["area_construida"], out_dir))
    json.dump({"magnitudes": n, "costo_directo": total, "indirectos": [(k, pct, v) for k, pct, v in L], "total": gran, "moneda": mon}, io.open(os.path.join(HERE, "built", "presupuesto_%s.json" % slug), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
