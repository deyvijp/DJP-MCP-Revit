#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Memoria descriptiva de un proyecto a partir del modelo (built/cantidades_<slug>.json), del prediseno estructural (estructura_<slug>.json si existe)
y de un archivo de datos del proyecto (built/datos_<slug>.json: propietario, ubicacion, solar, linderos, etc.; los que falten salen como [POR COMPLETAR]).
Uso: /usr/bin/python3 memoria.py <slug> [carpeta_salida]
Salida: Memoria_Descriptiva_<slug>.md (y .html para imprimir a PDF desde el navegador). Estructura segun la practica dominicana para tramitacion
(Ayuntamiento / MOPC): datos generales, ubicacion y solar, descripcion del proyecto, programa por nivel con areas, sistema constructivo y estructural,
terminaciones, instalaciones, normativa aplicable, cuadro de areas."""
import sys, os, json, io, datetime

HERE = os.path.dirname(os.path.abspath(__file__))

def load(p, default=None):
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default

def main():
    slug = sys.argv[1]; out_dir = sys.argv[2] if len(sys.argv) > 2 else HERE
    q = load(os.path.join(HERE, "built", "cantidades_%s.json" % slug))
    est = load(os.path.join(HERE, "estructura_%s.json" % slug.replace("casa_", "")), None) or load(os.path.join(HERE, "estructura_%s.json" % slug), {})
    pre = load(os.path.join(HERE, "built", "presupuesto_%s.json" % slug), {})
    datos = load(os.path.join(HERE, "built", "datos_%s.json" % slug), {})
    n = pre.get("magnitudes", {})
    def d(k, default=u"[POR COMPLETAR]"): return datos.get(k) or default
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    niveles = [l for l in q["niveles"] if -0.5 <= l["z"] <= 20]
    # estancias por nivel
    porniv = {}
    for e in q["estancias"]:
        nm = e["nombre"].strip(); nm = nm if len(nm.replace(".", "")) <= 3 else u" ".join(w.capitalize() for w in nm.split())
        porniv.setdefault(e.get("nivel", "?"), set()).add(nm)
    areas = [(u"Nivel 1 (planta baja)", n.get("area_losa_piso", 0)), (u"Nivel 2 (planta alta)", n.get("area_losa_entrepiso", 0)), (u"Azotea (losa de techo)", n.get("area_losa_techo", 0))]
    total_c = n.get("area_construida", 0); solar = d("area_solar_m2", n.get("area_solar", 0))
    try: ocup = 100.0 * n.get("area_losa_piso", 0) / float(solar)
    except Exception: ocup = 0.0
    z = q["estructura"]; nz = len(z["zapatas"]); nc = len(z["columnas"]); nv = len(z["vigas"])
    md = []
    A = md.append
    A(u"# MEMORIA DESCRIPTIVA"); A(u""); A(u"## %s" % d("nombre_proyecto", u"Vivienda unifamiliar de dos niveles")); A(u"")
    A(u"| | |"); A(u"|---|---|")
    A(u"| Propietario | %s |" % d("propietario")); A(u"| Cedula / RNC | %s |" % d("cedula")); A(u"| Ubicacion | %s |" % d("ubicacion", u"Urb. Plantation, Montellano, Puerto Plata, Rep. Dom."))
    A(u"| Solar / Parcela / D.C. | %s |" % d("parcela")); A(u"| Area del solar | %s m2 |" % (solar if solar else u"[POR COMPLETAR]")); A(u"| Uso | Residencial unifamiliar |")
    A(u"| Niveles | %d |" % len([k for k, v in [(u"N1", n.get("area_losa_piso", 0)), (u"N2", n.get("area_losa_entrepiso", 0))] if v > 0]))
    A(u"| Area de construccion | %.2f m2 |" % total_c); A(u"| Proyectista | %s |" % d("proyectista", u"Promotora Elian S.R.L. - Arq. Ricardo Javier")); A(u"| Diseno estructural | %s |" % d("estructural", u"Ing. Francisco Galvez (prediseno del modelo a validar)")); A(u"| Fecha | %s |" % hoy)
    A(u""); A(u"## 1. Objeto")
    A(u"La presente memoria describe el proyecto de **%s** a construirse en %s, con el fin de servir de soporte a la solicitud de licencia de construccion y a la ejecucion de la obra. El proyecto se desarrolla en modelo BIM (Revit 2025), del que se extraen las areas, cantidades y planos (plantas, elevaciones, secciones, planta de cimentacion y detalles)." % (d("nombre_proyecto", u"una vivienda unifamiliar de dos niveles"), d("ubicacion", u"Urb. Plantation, Montellano, Puerto Plata")))
    A(u""); A(u"## 2. Ubicacion y solar")
    A(u"El solar tiene un area de %s m2, con frente a %s. Linderos: al norte %s; al sur %s; al este %s; al oeste %s. Topografia %s. La vivienda se implanta respetando los retiros municipales: frontal %s m, lateral %s m y posterior %s m, con acceso vehicular por marquesina doble y acceso peatonal independiente." % (solar if solar else u"[POR COMPLETAR]", d("calle"), d("lindero_norte"), d("lindero_sur"), d("lindero_este"), d("lindero_oeste"), d("topografia", u"sensiblemente plana"), d("retiro_frontal", u"[ ]"), d("retiro_lateral", u"[ ]"), d("retiro_posterior", u"[ ]")))
    A(u""); A(u"## 3. Descripcion del proyecto")
    A(u"Vivienda unifamiliar de dos niveles con azotea, de arquitectura contemporanea de volumenes limpios, losas planas y pretiles. Ocupa una huella de %.2f m2 (%.0f %% del solar) y suma %.2f m2 de construccion." % (n.get("area_losa_piso", 0), ocup, total_c))
    for lvl in sorted(porniv):
        A(u""); A(u"**%s**: %s." % (lvl, u", ".join(sorted(porniv[lvl]))))
    A(u""); A(u"La organizacion separa la zona social y de servicio en planta baja (sala, comedor, cocina, area de lavado, medio bano, marquesina y terraza) de la zona intima en planta alta (dormitorios con sus banos y vestidores, estar familiar y balcon), comunicadas por una escalera de hormigon armado. Todos los banos se ubican en fachada para ventilacion e iluminacion natural.")
    A(u""); A(u"## 4. Sistema constructivo y estructural")
    if est:
        A(u"Sistema aporticado de hormigon armado con muros de bloque confinados. **Cimentacion**: %d zapatas aisladas de hormigon armado de 1.20 x 1.20 x 0.30 m (y combinadas de 1.20 x 2.50 m donde dos columnas se aproximan) con fondo a %.2f m bajo el nivel de piso terminado, sobre solado de limpieza de 0.05 m; %d vigas de amarre de 0.25 x 0.40 m bajo todos los muros de planta baja; **columnas** de 0.30 x 0.30 m (%d unidades) y losas macizas de hormigon armado de 0.15 m en entrepiso y techo; losa de piso de 0.10 m sobre relleno compactado en capas de 0.20 m. Hormigon f'c = 210 kg/cm2, acero fy = 4,200 kg/cm2. Capacidad portante del suelo asumida 1.5 kg/cm2, a confirmar con estudio de suelos; el dimensionado estructural es un prediseno del modelo que debera ser revisado y firmado por el ingeniero estructural responsable." % (nz, abs(est.get("niveles", {}).get("Cimentacion", -1.3)), nv, nc))
    else:
        A(u"Sistema aporticado de hormigon armado (%d zapatas, %d columnas, %d vigas de amarre en el modelo) con muros de bloque confinados y losas macizas de 0.15 m. Hormigon f'c = 210 kg/cm2, acero fy = 4,200 kg/cm2." % (nz, nc, nv))
    A(u"Muros de bloque de hormigon de 0.20 m (8\") con acero vertical y horizontal segun el Reglamento R-027 y relleno de huecos, dinteles y vigas de confinamiento en vanos; pretiles de bloque de 1.00 m en azotea.")
    A(u""); A(u"## 5. Terminaciones")
    A(u"Muros empanetados a dos caras, fraguachados y pintados con pintura acrilica sobre sellador; plafones empanetados y pintados; pisos interiores de porcelanato 0.60 x 0.60 con zocalo; pisos exteriores antideslizantes en marquesina, terraza y aceras; revestimiento ceramico hasta 2.10 m en banos y salpicadero de cocina; losa de techo con fino e impermeabilizacion. Carpinteria: puerta principal de madera preciosa o metal, puertas interiores de madera con cerraduras, ventanas y puertas corredizas de aluminio y vidrio (%d ventanas, %d puertas), barandas metalicas en escalera y balcon." % (len(q["ventanas"]), len(q["puertas"])))
    A(u""); A(u"## 6. Instalaciones")
    A(u"**Sanitarias**: red de agua potable en PVC/CPVC con cisterna de 3,000 galones, bomba y tinaco; desagues sanitarios en PVC SDR-41 con ventilacion, conectados a %s; drenaje pluvial de azotea por bajantes de PVC de 4\" a la via. **Electricas**: acometida de %s, panel principal con breakers, canalizacion en tuberia PVC, cableado THHN, tomacorrientes con tierra, iluminacion LED, salidas de datos y TV; aterrizaje segun el Codigo Electrico. **Gas**: cocina con gas propano en cilindro exterior." % (d("desague", u"pozo septico con filtrante / alcantarillado municipal"), d("acometida", u"EDENORTE, 120/240 V")))
    A(u""); A(u"## 7. Normativa aplicable")
    A(u"- Reglamento para el Analisis y Diseno Sismico de Estructuras R-001 (MOPC) y Reglamento de Cargas R-027; ACI 318 como referencia.")
    A(u"- Reglamento General de Edificaciones y Tramitacion de Planos R-021; Ley 675 de Urbanizacion, Ornato Publico y Construcciones y sus retiros; ordenanzas del Ayuntamiento de %s." % d("municipio", u"Puerto Plata"))
    A(u"- Reglamento para el Diseno de Instalaciones Sanitarias R-008 y Codigo Electrico Nacional; Norma de accesibilidad R-021/NORDOM 778 en accesos.")
    A(u"- Ley 64-00 de Medio Ambiente (permiso ambiental si aplica) y Ley 6-86 (fondo de pensiones de trabajadores de la construccion).")
    A(u""); A(u"## 8. Cuadro de areas"); A(u""); A(u"| Nivel | Area (m2) |"); A(u"|---|---:|")
    for k, v in areas:
        if v: A(u"| %s | %.2f |" % (k, v))
    A(u"| **Total construccion (N1 + N2)** | **%.2f** |" % total_c); A(u"| Solar | %s |" % (u"%.2f" % float(solar) if solar else u"[POR COMPLETAR]")); A(u"| Ocupacion del solar | %.1f %% |" % ocup)
    if pre: A(u""); A(u"Presupuesto estimado de obra (prediseno): **%s %s** (%s %s/m2). Ver `Presupuesto_%s.md`." % (pre.get("moneda", "RD$"), "{:,.0f}".format(pre.get("total", 0)), pre.get("moneda", "RD$"), "{:,.0f}".format(pre.get("total", 0) / max(1.0, total_c)), slug))
    A(u""); A(u"---"); A(u"Elaborado con el modelo BIM del proyecto el %s. Los campos [POR COMPLETAR] se toman del titulo de propiedad, la mensura catastral y los datos del propietario (archivo `built/datos_%s.json`)." % (hoy, slug))
    if not os.path.exists(out_dir): os.makedirs(out_dir)
    txt = u"\n".join(md)
    io.open(os.path.join(out_dir, "Memoria_Descriptiva_%s.md" % slug), "w", encoding="utf-8").write(txt)
    # HTML imprimible
    try:
        import re
        html = []
        for line in md:
            if line.startswith("# "): html.append(u"<h1>%s</h1>" % line[2:])
            elif line.startswith("## "): html.append(u"<h2>%s</h2>" % line[3:])
            elif line.startswith("| "):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if all(set(c) <= set("-:") for c in cells): continue
                html.append(u"<tr>" + u"".join(u"<td>%s</td>" % re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", c) for c in cells) + u"</tr>")
            elif line.startswith("- "): html.append(u"<li>%s</li>" % line[2:])
            elif line.strip() == "---": html.append(u"<hr>")
            elif line.strip(): html.append(u"<p>%s</p>" % re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line))
        body = u"\n".join(html).replace(u"<tr>", u"<table><tr>", 1)
        body = re.sub(r"</tr>\n(?!<tr>)", u"</tr></table>\n", body)
        page = u"<!doctype html><html><head><meta charset='utf-8'><title>Memoria descriptiva</title><style>body{font-family:Arial,Helvetica,sans-serif;font-size:11pt;max-width:19cm;margin:2cm auto;line-height:1.45;color:#222}h1{font-size:18pt;letter-spacing:.06em;text-align:center}h2{font-size:12.5pt;margin-top:1.4em;border-bottom:1px solid #999;padding-bottom:2px}table{border-collapse:collapse;margin:.6em 0}td{border:1px solid #bbb;padding:3px 8px}li{margin:.2em 0}@media print{body{margin:1.5cm}}</style></head><body>%s</body></html>" % body
        io.open(os.path.join(out_dir, "Memoria_Descriptiva_%s.html" % slug), "w", encoding="utf-8").write(page)
    except Exception as e: print("html:", e)
    print("memoria: %d secciones, %.1f m2, %d campos por completar -> %s" % (8, total_c, txt.count(u"[POR COMPLETAR]"), out_dir))

if __name__ == "__main__":
    main()
