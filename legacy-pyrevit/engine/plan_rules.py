# -*- coding: utf-8 -*-
"""Validador parametrico de plantas (puro Python 2/3). Lee design_rules.json y evalua una spec
(rectangulos de estancias, puertas, aberturas, entrada). Uso:
    from plan_rules import validate, report
    print(report(validate(spec)))
"""
import json, codecs, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = json.load(codecs.open(os.path.join(HERE, "design_rules.json"), "r", "utf-8"))
ZONES = {"circ": "circulacion", "social": "social", "humedo": "servicio", "serv": "servicio", "privado": "privado", "ext": "exterior", "void": "exterior"}


def _base(name):
    for k in RULES["ontologia"]:
        if name.startswith(k): return k
    return None


def _area(r): return (r[4] - r[2]) * (r[5] - r[3])


def _touch(a, b):
    """comparten arista con longitud > 0.3"""
    ax0, ay0, ax1, ay1 = a[2:6]; bx0, by0, bx1, by1 = b[2:6]
    if abs(ax1 - bx0) < 1e-6 or abs(bx1 - ax0) < 1e-6:
        return min(ay1, by1) - max(ay0, by0) > 0.3
    if abs(ay1 - by0) < 1e-6 or abs(by1 - ay0) < 1e-6:
        return min(ax1, bx1) - max(ax0, bx0) > 0.3
    return False


def _rooms_at_door(rooms, d):
    x1, y1, x2, y2 = d
    if abs(x1 - x2) < 1e-6: pts = [(x1 - 0.05, (y1 + y2) / 2.0), (x1 + 0.05, (y1 + y2) / 2.0)]
    else: pts = [((x1 + x2) / 2.0, y1 - 0.05), ((x1 + x2) / 2.0, y1 + 0.05)]
    out = []
    for px, py in pts:
        for r in rooms:
            if r[2] - 1e-6 <= px <= r[4] + 1e-6 and r[3] - 1e-6 <= py <= r[5] + 1e-6: out.append(r); break
    return out


def validate(spec):
    if spec.get("units") and not spec.get("_unit"):
        # edificio con varias unidades: se valida cada unidad con las piezas comunes (pasillo comun, patio) y se suman los hallazgos
        out = None
        for u in spec["units"]:
            common = [r for r in spec["rooms"] if not any(r[0].endswith(" " + v) for v in spec["units"])]
            rs = [r for r in spec["rooms"] if r[0].endswith(" " + u)] + common
            names = set(r[0] for r in rs)
            def touches(seg):
                return len([r for r in _rooms_at_door(rs, seg)]) >= 1 and all(r[0] in names for r in _rooms_at_door(spec["rooms"], seg))
            sub = dict(spec); sub["_unit"] = u; sub["rooms"] = rs
            sub["doors"] = [d for d in spec["doors"] if touches(d)]; sub["open"] = [o for o in spec.get("open", []) if touches(o)]
            v = validate(sub)
            v["findings"] = [(a, b, u"[%s] %s" % (u, c)) for a, b, c in v["findings"]]
            if out is None: out = v
            else:
                out["findings"] += v["findings"]; out["score"] = min(out["score"], v["score"])
                for k, val in v["pct"].items(): out["pct"][k] = (out["pct"].get(k, 0) + val) / 2.0
        return out
    rooms = spec["rooms"]; findings = []
    W, H = [float(v) for v in spec.get("size", [12, 8])]
    def add(sev, rule, msg): findings.append((sev, rule, msg))
    total = sum(_area(r) for r in rooms)
    areas = {}
    for r in rooms: areas[r[0]] = areas.get(r[0], 0.0) + _area(r)
    eff = dict(areas)   # areas efectivas: el closet de cada dormitorio suma al dormitorio
    for n in list(areas):
        if n.startswith(u"Cl\u00f3set D"):
            dn = u"Dormitorio " + n.split("D")[-1]
            if dn in eff: eff[dn] += areas[n]
    # 1. ontologia: minimos y ancho
    for name, a0 in areas.items():
        a = eff.get(name, a0)
        b = _base(name)
        if not b: add("aviso", "ontologia", u"'%s' no esta en la ontologia" % name); continue
        o = RULES["ontologia"][b]
        if "lado_min" in o:
            rects = [r for r in rooms if r[0] == name]
            big = max(rects, key=_area); s1, s2 = sorted([big[4] - big[2], big[5] - big[3]])
            alt = RULES["ergonomia"]["bano"].get("bano_completo_puerta_lado_largo_minimo_ejes", [3.0, 1.6]) if b in (u"Ba\u00f1o", u"Ba\u00f1o suite") else None
            ok_alt = alt is not None and s2 >= alt[0] - 0.01 and s1 >= alt[1] - 0.01     # fila en el muro del fondo (puerta en el lado largo)
            if (s1 < o["lado_min"][0] - 0.01 or s2 < o["lado_min"][1] - 0.01) and not ok_alt: add("error", "lado_minimo", u"%s: %.2f x %.2f < %s (o %s con puerta en el lado largo)" % (name, s1, s2, o["lado_min"], alt))
        if "max_m2" in o and a > o["max_m2"] + 0.01: add("error", "sobredimensionado", u"%s: %.1f m2 > maximo %.1f (desproporcion)" % (name, a, o["max_m2"]))
        if a < o["min_m2"] - 0.01: add("error", "area_minima", u"%s: %.1f m2 < minimo %.1f" % (name, a, o["min_m2"]))
        elif "ideal_m2" in o and not (o["ideal_m2"][0] <= a <= o["ideal_m2"][1] * 1.15):
            add("aviso", "area_ideal", u"%s: %.1f m2 fuera del rango ideal %s" % (name, a, o["ideal_m2"]))
        rects = [r for r in rooms if r[0] == name]
        w = max(min(r[4] - r[2], r[5] - r[3]) for r in rects)
        if w < o.get("ancho_min", 0) - 0.01: add("error", "ancho_minimo", u"%s: ancho %.2f < %.2f" % (name, w, o["ancho_min"]))
    # 2. proporcion del programa
    pct = {}
    for r in rooms: pct[ZONES[r[1]]] = pct.get(ZONES[r[1]], 0.0) + _area(r) / total * 100
    P = RULES["proporcion_programa"]
    for key, rng in (("social", P["social_pct"]), ("privado", P["privado_pct"]), ("servicio", P["servicio_pct"]), ("circulacion", P["circulacion_pct"])):
        v = pct.get(key, 0.0)
        if not (rng[0] <= v <= rng[1]): add("aviso", "proporcion", u"%s = %.0f %% (rango %s)" % (key, v, rng))
    banos = [a for n, a in areas.items() if n.startswith(u"Ba\u00f1o")]
    dorms = [a for n, a in areas.items() if n.startswith(u"Dormitorio")]
    if banos and dorms and max(banos) >= min(dorms): add("error", "bano_vs_dormitorio", u"un bano (%.1f) es mayor que un dormitorio (%.1f)" % (max(banos), min(dorms)))
    coc = [a for n, a in areas.items() if u"Cocina" in n]; sala = [a for n, a in areas.items() if n.startswith(u"Sala")]
    if coc and sala and max(coc) > max(sala): add("aviso", "cocina_vs_sala", u"cocina (%.1f) mayor que sala (%.1f)" % (max(coc), max(sala)))
    need = 1
    prog = sum(_area(r) for r in rooms if r[1] not in ("ext", "void") and not r[0].startswith((u"Pasillo com", u"Patio")))   # area propia de la vivienda (sin exterior ni comunes)
    for lo, hi, n in P.get("dormitorios_minimos_por_area", {}).get("tramos", []):
        if lo <= prog < hi: need = n
    if len(dorms) < need and not spec.get("multinivel"): add("error", "dormitorios_por_area", u"%.0f m2 exigen %d dormitorios y hay %d" % (prog, need, len(dorms)))
    smax = P.get("sala_comedor_max_pct", 32)
    for n, a in areas.items():
        if n.startswith(u"Sala") and a / total * 100 > smax: add("error", "sala_comedor_max", u"%s = %.1f m2 (%.0f %% del total, maximo %d %%)" % (n, a, a / total * 100, smax))
    bmin = P.get("banos_minimos", {}).get(str(min(len(dorms), 3)), 1)
    nb = len([n for n in areas if n.startswith(u"Ba\u00f1o") or n.startswith(u"Medio")])
    if nb < bmin and not spec.get("multinivel"): add("aviso", "banos_por_dormitorios", u"%d dormitorios exigen %d banos y hay %d" % (len(dorms), bmin, nb))
    # 3. entrada
    ex, ey = spec["entry"]
    ent = None
    for r in rooms:
        if r[2] - 1e-6 <= ex + (0.05 if ex == 0 else 0) <= r[4] + 1e-6 and r[3] - 1e-6 <= ey + (0.05 if ey == 0 else 0) <= r[5] + 1e-6: ent = r; break
    if ent:
        ok = any(ent[0].startswith(k) for k in RULES["circulacion"]["entrada_abre_a"])
        if not ok: add("error", "entrada", u"la entrada abre a '%s'" % ent[0])
        if any(ent[0].startswith(k) for k in RULES["circulacion"]["entrada_nunca_a"]) and not ok: add("error", "entrada_prohibida", u"entrada por %s" % ent[0])
    # 4. puertas prohibidas y adyacencias
    for d in spec["doors"]:
        rs = _rooms_at_door(rooms, d)
        if len(rs) != 2: continue
        na, nb = rs[0][0], rs[1][0]
        for a, b in RULES["adyacencia"]["puertas_prohibidas"]:
            pair = (na.startswith(a) and nb.startswith(b)) or (na.startswith(b) and nb.startswith(a))
            def same_owner(p, q):
                # 'Closet Dn' solo con 'Dormitorio n'; 'Vestidor' y 'Bano suite' solo con 'Dormitorio 1'
                c, d_ = (p, q) if p.startswith((u"Cl\u00f3set", u"Vestidor", u"Ba\u00f1o suite")) else (q, p)
                if not d_.startswith(u"Dormitorio"): return False
                if c.startswith(u"Cl\u00f3set D"): return d_.endswith(c.split("D")[-1])
                if c.startswith((u"Vestidor", u"Ba\u00f1o suite")): return d_.startswith(u"Dormitorio 1")
                return True
            exc = any((na.startswith(x) and nb.startswith(y)) or (na.startswith(y) and nb.startswith(x)) for x, y in RULES["adyacencia"]["puertas_permitidas_excepcion"]) and same_owner(na, nb)
            if pair and not exc: add("error", "puerta_prohibida", u"puerta directa %s - %s" % (na, nb))
            if (na.startswith(u"Cl\u00f3set D") or nb.startswith(u"Cl\u00f3set D")) and not same_owner(na, nb):
                add("error", "puerta_prohibida", u"puerta %s - %s: el closet de un dormitorio no abre a otra estancia" % (na, nb))
    M = RULES["adyacencia"]["matriz"]
    names = list(areas.keys())
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ba, bb = _base(a) or a, _base(b) or b
            ka = next((k for k in M if ba.startswith(k)), None); kb = next((k for k in M if bb.startswith(k)), None)
            val = None
            if ka and kb in M[ka]: val = M[ka][kb]
            elif kb and ka in M[kb]: val = M[kb][ka]
            if val is None: continue
            touch = any(_touch(ra, rb) for ra in rooms if ra[0] == a for rb in rooms if rb[0] == b)
            if val == 2 and not touch: add("aviso", "adyacencia", u"%s y %s deberian ser adyacentes" % (a, b))
            if val <= -2 and touch: add("aviso", "adyacencia", u"%s y %s no deberian compartir muro" % (a, b))
    # 5. ventanas: estancias habitables con fachada
    for name in areas:
        b = _base(name)
        if not b or RULES["ontologia"][b]["ventana"] != "obligatoria": continue
        rects = [r for r in rooms if r[0] == name]
        has_ext = any(r[2] == 0 or r[4] == W or r[3] == 0 or r[5] == H or any(o[1] in ("ext", "void") and _touch(r, o) for o in rooms) for r in rects)
        if not has_ext: add("error", "ventana", u"%s sin fachada: no puede tener ventana" % name)
    # 6. pasillos
    for r in rooms:
        if r[0].startswith(u"Pasillo") or r[0].startswith(u"Distribuidor"):
            w = min(r[4] - r[2], r[5] - r[3]); L = max(r[4] - r[2], r[5] - r[3])
            if w < RULES["circulacion"]["pasillo"]["ancho_min"]: add("error", "pasillo", u"%s ancho %.2f" % (r[0], w))
            lit = r[2] == 0 or r[4] == W or r[3] == 0 or r[5] == H or any(o[1] == "ext" and _touch(r, o) for o in rooms)
            if L > RULES["circulacion"]["pasillo"]["largo_max_sin_luz"] and not lit: add("aviso", "pasillo", u"%s largo %.1f m sin luz" % (r[0], L))
    # 6b. lavadero: adyacente a cocina y con puerta desde cocina o exterior
    lavs = [r for r in rooms if r[0].startswith(u"Lavadero")]
    cocs = [r for r in rooms if u"Cocina" in r[0]]
    for lv in lavs:
        if not any(_touch(lv, c) for c in cocs):
            ext = lv[2] == 0 or lv[4] == W or lv[3] == 0 or lv[5] == H
            add("aviso" if ext else "error", "lavadero", u"%s no comparte muro con la cocina%s" % (lv[0], u" (tiene fachada: tolerable)" if ext else u""))
        partners = []
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and lv in rs: partners.append([r for r in rs if r is not lv][0][0])
        ok = any(any(k in pn for k in RULES["adyacencia"].get("lavadero_acceso", ["Cocina"])) for pn in partners)
        if partners and not ok: add("aviso", "lavadero_acceso", u"%s se accede desde %s, no desde la cocina" % (lv[0], ", ".join(partners)))
    def rooms_at_seg(seg):
        x1, y1, x2, y2 = seg
        if abs(x1 - x2) < 1e-6: pts = [(x1 - 0.05, (y1 + y2) / 2.0), (x1 + 0.05, (y1 + y2) / 2.0)]
        else: pts = [((x1 + x2) / 2.0, y1 - 0.05), ((x1 + x2) / 2.0, y1 + 0.05)]
        out = []
        for px, py in pts:
            for r in rooms:
                if r[2] - 1e-6 <= px <= r[4] + 1e-6 and r[3] - 1e-6 <= py <= r[5] + 1e-6: out.append(r[0]); break
        return out
    # 6e. banos: uno suite (desde Dormitorio 1) y uno general; nunca dos generales juntos
    bn = [n for n in areas if n.startswith(u"Ba\u00f1o")]
    def only_from_bedroom(bname):
        # bano en suite de cualquier dormitorio: todas sus puertas vienen de un Dormitorio o de un Vestidor
        srcs = []
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and bname in (rs[0][0], rs[1][0]): srcs.append(rs[0][0] if rs[1][0] == bname else rs[1][0])
        return bool(srcs) and all(x.startswith((u"Dormitorio", u"Vestidor")) for x in srcs)
    suites = [n for n in bn if u"suite" in n or only_from_bedroom(n)]; generales = [n for n in bn if n not in suites and not n.startswith(u"Medio")]
    if len(bn) >= 2:
        if not suites: add("error", "banos_tipo", u"hay %d banos y ninguno es suite del dormitorio principal" % len(bn))
        if len(generales) > 1: add("error", "banos_tipo", u"%d banos generales (solo uno; el otro debe ser suite)" % len(generales))
    for sname in [n for n in suites if u"suite" in n]:
        ok = False
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and sname in (rs[0][0], rs[1][0]) and any(x[0].startswith(u"Dormitorio 1") or x[0].startswith(u"Vestidor") for x in rs): ok = True
        if not ok: add("error", "banos_tipo", u"%s no tiene puerta desde Dormitorio 1 (o su vestidor)" % sname)
    for i, ga in enumerate(generales):
        for gb in generales[i + 1:]:
            if any(_touch(ra, rb) for ra in rooms if ra[0] == ga for rb in rooms if rb[0] == gb): add("error", "banos_juntos", u"%s y %s comparten muro" % (ga, gb))
    # 6f. closet por dormitorio
    for dn in [n for n in areas if n.startswith(u"Dormitorio")]:
        num = dn.replace(u"Dormitorio ", u"")          # "1" o "1 A" (unidad)
        suf = dn.split(" ")[-1] if len(dn.split(" ")) > 2 else None
        cl = [n for n in areas if n == u"Cl\u00f3set D" + num or (n.startswith(u"Vestidor") and (suf is None or n.endswith(" " + suf)))]
        ok = False
        for c in cl:
            for d in list(spec["doors"]) + list(spec.get("open", [])):     # frente corredero = vano abierto
                rs = _rooms_at_door(rooms, d)
                if len(rs) == 2 and set([rs[0][0], rs[1][0]]) == set([dn, c]): ok = True
        if not ok: add("error", "closet", u"%s sin closet con puerta propia" % dn)
    # 6i. puertas juntas: dos puertas de estancias distintas a < 0.6 m entre marcos (mismo muro o perpendiculares en la misma estancia)
    def door_pts(d):
        x1, y1, x2, y2 = d
        return [(x1, y1), (x2, y2)]
    PRIO_N = lambda r: (5 if r[0].startswith((u"Ba\u00f1o", u"Medio", u"Vestidor")) else 4 if r[0].startswith((u"Lavadero", u"Despensa")) else 1 if r[0].startswith(u"Cl\u00f3set") else 3 if r[1] == "privado" else 2 if u"Cocina" in r[0] else {"circ": 0, "ext": 0, "social": 1}.get(r[1], 0))
    segs_all = [tuple(d) for d in spec["doors"]]
    ex, ey = spec["entry"]
    if ey == 0: segs_all.append((ex - 0.45, 0.0, ex + 0.45, 0.0))
    if ex == 0: segs_all.append((0.0, ey - 0.45, 0.0, ey + 0.45))
    def pair_rooms(d):
        rs = _rooms_at_door(rooms, d)
        return set(r[0] for r in rs) if len(rs) == 2 else set([u"EXTERIOR"] + [r[0] for r in rs])
    for i, a in enumerate(segs_all):
        for b in segs_all[i + 1:]:
            ra, rb = pair_rooms(a), pair_rooms(b)
            if not (ra & rb): continue                       # no comparten estancia: no se molestan
            if ra == rb: continue
            dmin = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in door_pts(a) for q in door_pts(b))
            # excepcion de rincon (Neufert, final de pasillo): puertas en muros PERPENDICULARES que abren cada una a su
            # estancia (fuera de la compartida) no se molestan; solo se exige que no se toquen (>= 0.10) y que no crucen barridos
            perp = (abs(a[0] - a[2]) < 1e-6) != (abs(b[0] - b[2]) < 1e-6)
            if perp and dmin >= 0.10 - 1e-6:
                shared = ra & rb
                def opens_out(d):
                    rs = _rooms_at_door(rooms, d)
                    if len(rs) != 2: return True
                    t = rs[1] if (PRIO_N(rs[1]) > PRIO_N(rs[0]) or (PRIO_N(rs[1]) == PRIO_N(rs[0]) and _area(rs[1]) <= _area(rs[0]))) else rs[0]
                    return t[0] not in shared
                if opens_out(a) and opens_out(b): continue
            if dmin < RULES["circulacion"]["puertas_juntas"]["separacion_min"] - 1e-6:
                na = u"/".join(sorted(ra)); nb = u"/".join(sorted(rb))
                add("error", "puertas_juntas", u"puertas a %.2f m: %s y %s" % (dmin, na, nb))
    # 6j. entrada lejos de banos: la estancia de entrada no tiene puerta directa a un bano
    if ent:
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and ent in rs and any(x[0].startswith((u"Ba\u00f1o", u"Medio")) for x in rs):
                add("error", "entrada_bano", u"la estancia de entrada (%s) abre directamente a %s" % (ent[0], [x[0] for x in rs if x is not ent][0]))
    # 6p. el vestidor solo se entra desde el dormitorio principal; nada se atraviesa: ninguna estancia privada es paso hacia otra
    for vn in [n for n in areas if n.startswith(u"Vestidor")]:
        partners = []
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and vn in (rs[0][0], rs[1][0]): partners.append([x[0] for x in rs if x[0] != vn][0])
        # frente corredero (vano >= 0.7 en la spec 'open') vale como acceso: evita que una hoja batiente choque con la puerta del dormitorio en un rincon
        for o in spec.get("open", []):
            if math.hypot(o[2] - o[0], o[3] - o[1]) < 0.7 - 1e-6: continue
            rs = _rooms_at_door(rooms, o)
            if len(rs) == 2 and vn in (rs[0][0], rs[1][0]): partners.append([x[0] for x in rs if x[0] != vn][0])
        # proporcion (usuario: "ese vestidor esta demasiado grande para esa habitacion"): salvo que se especifique, el vestidor
        # no pasa del 35 % del dormitorio ni de 6 m2 (ergonomia.vestidor.proporcion_max / area_max)
        vp = RULES["ergonomia"].get("vestidor", {})
        for pn in partners:
            if pn.startswith(u"Dormitorio") and pn in areas:
                lim = min(vp.get("area_max", 6.0), vp.get("proporcion_max", 0.35) * areas[pn])
                if areas[vn] > lim + 1e-6:
                    add("error", "vestidor_proporcion", u"%s: %.1f m2 = %.0f %% de %s (%.1f m2); maximo %.1f m2 (35 %% y <= 6 m2)" % (vn, areas[vn], 100.0 * areas[vn] / areas[pn], pn, areas[pn], lim))
        for pn in partners:
            if not pn.startswith(u"Dormitorio"): add("error", "vestidor_acceso", u"%s se entra desde %s: solo desde el dormitorio" % (vn, pn))
        if not any(pn.startswith(u"Dormitorio") for pn in partners): add("error", "vestidor_acceso", u"%s sin puerta desde el dormitorio" % vn)
    # ninguna pieza privada con mas de una puerta a estancias distintas salvo dormitorio principal (suite + vestidor + pasillo)
    for n in areas:
        if not n.startswith((u"Ba\u00f1o", u"Medio", u"Vestidor", u"Cl\u00f3set", u"Estudio", u"Despensa", u"Lavadero")): continue
        partners = set()
        for d in list(spec["doors"]) + list(spec.get("open", [])):
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and n in (rs[0][0], rs[1][0]): partners.add([x[0] for x in rs if x[0] != n][0])
        if len(partners) > 1: add("error", "estancia_de_paso", u"%s tiene puertas a %s: seria un paso entre estancias" % (n, u", ".join(sorted(partners))))
    # 6k. bano suite directo desde el dormitorio (no a traves del vestidor)
    for sname in [n for n in areas if u"suite" in n]:
        direct = False
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and sname in (rs[0][0], rs[1][0]) and any(x[0].startswith(u"Dormitorio 1") for x in rs): direct = True
        if not direct: add("error", "suite_via_vestidor", u"%s no tiene puerta directa desde Dormitorio 1" % sname)
    PRIO_N = lambda r: (5 if r[0].startswith((u"Ba\u00f1o", u"Medio", u"Vestidor")) else 4 if r[0].startswith((u"Lavadero", u"Despensa")) else 1 if r[0].startswith(u"Cl\u00f3set") else 3 if r[1] == "privado" else 2 if u"Cocina" in r[0] else {"circ": 0, "ext": 0, "social": 1}.get(r[1], 0))
    # 6r. apoyo de la hoja: en algun extremo de la puerta, la hoja abierta (90 grados) descansa contra un muro real en toda su longitud
    def wall_along(o, c, s0, s1):
        bad = 0
        for k in range(4):
            m = s0 + (s1 - s0) * (k + 0.5) / 4.0
            opened = False
            for sg in list(spec["doors"]) + list(spec.get("open", [])):
                x1, y1, x2, y2 = sg
                if o == "h" and abs(y1 - y2) < 1e-6 and abs(y1 - c) < 1e-6 and min(x1, x2) - 1e-6 <= m <= max(x1, x2) + 1e-6: opened = True
                if o == "v" and abs(x1 - x2) < 1e-6 and abs(x1 - c) < 1e-6 and min(y1, y2) - 1e-6 <= m <= max(y1, y2) + 1e-6: opened = True
            if opened: bad += 1; continue
            if o == "h": ra, rb = [r for r in rooms if r[2] - 1e-6 <= m <= r[4] + 1e-6 and r[3] - 1e-6 <= c - 0.05 <= r[5] + 1e-6], [r for r in rooms if r[2] - 1e-6 <= m <= r[4] + 1e-6 and r[3] - 1e-6 <= c + 0.05 <= r[5] + 1e-6]
            else: ra, rb = [r for r in rooms if r[3] - 1e-6 <= m <= r[5] + 1e-6 and r[2] - 1e-6 <= c - 0.05 <= r[4] + 1e-6], [r for r in rooms if r[3] - 1e-6 <= m <= r[5] + 1e-6 and r[2] - 1e-6 <= c + 0.05 <= r[4] + 1e-6]
            if ra and rb and ra[0][0] == rb[0][0]: bad += 1
        return bad == 0      # apoyo COMPLETO: la hoja (0.7-0.9) descansa en muro real en toda su longitud
    for d in spec["doors"]:
        rs = _rooms_at_door(rooms, d)
        if len(rs) != 2: continue
        a, b = rs; tgt = b if (PRIO_N(b) > PRIO_N(a) or (PRIO_N(b) == PRIO_N(a) and _area(b) <= _area(a))) else a
        x1, y1, x2, y2 = d; w = abs(x2 - x1) + abs(y2 - y1)
        big_room = min(tgt[4] - tgt[2], tgt[5] - tgt[3]) >= 2.4
        # el motor imanta la puerta a una esquina de la arista compartida: se evaluan las dos esquinas
        if abs(x1 - x2) < 1e-6:
            fx = 1 if tgt[2] >= x1 - 1e-6 else -1
            slo, shi = max(a[3], b[3]), min(a[5], b[5])
            ok = any(wall_along("h", pc, min(x1, x1 + fx * w), max(x1, x1 + fx * w)) for pc in (slo, shi))
        else:
            fy = 1 if tgt[3] >= y1 - 1e-6 else -1
            slo, shi = max(a[2], b[2]), min(a[4], b[4])
            ok = any(wall_along("v", pc, min(y1, y1 + fy * w), max(y1, y1 + fy * w)) for pc in (slo, shi))
        if not ok: add("error", "hoja_sin_apoyo", u"puerta %s -> %s: la hoja abierta (%.2f) no descansa en un muro real en TODA su longitud en ninguna esquina de la arista; sobresale y estorba" % (a[0], b[0], w))
    # 6q. fondo del closet: a ejes >= 0.55 (percha Neufert) + medio tabique 0.0375 + 0.02 de holgura = 0.61; con fachada detras 0.69
    for r in rooms:
        if not r[0].startswith(u"Cl\u00f3set"): continue
        w_, h_ = r[4] - r[2], r[5] - r[3]
        depth = min(w_, h_)
        if depth < 0.61 - 1e-6:
            add("error", "closet_fondo", u"%s: fondo a ejes %.2f deja %.2f interior; minimo 0.65 a ejes (0.55 de percha + tabique + holgura). El armario asomaria al dormitorio" % (r[0], depth, depth - 0.0375 - 0.02))
    # 6t. escalera: su pie se toma desde el vestibulo, la sala, el comedor o el estar (vano o puerta compartido). Nunca desde la cocina,
    # el lavadero o un bano, ni solo desde un pasillo de servicio (usuario: "para tomar la escalera nunca se pasa por la cocina").
    for name in [n for n in areas if n.startswith(u"Escalera")]:
        nb = set()
        for seg in list(spec["doors"]) + list(spec.get("open", [])):
            rs = _rooms_at_door(rooms, seg)
            if len(rs) == 2 and name in (rs[0][0], rs[1][0]): nb.add(rs[0][0] if rs[1][0] == name else rs[1][0])
        good = [x for x in nb if x.startswith((u"Vest\u00edbulo", u"Recibidor", u"Sala", u"Estar", u"Comedor", u"Galer"))]
        bad = [x for x in nb if x.startswith((u"Cocina", u"Lavadero", u"Ba\u00f1o", u"Despensa"))]
        if not good: add("error", "escalera_acceso", u"%s no se toma desde vestibulo, sala, comedor ni estar (vecinos: %s)" % (name, u", ".join(sorted(nb)) or u"ninguno"))
        if bad: add("error", "escalera_acceso", u"%s abre a zona de servicio (%s): nunca se pasa por la cocina para subir" % (name, u", ".join(bad)))
    # 6h. barrido de puerta dentro de la estancia servida: el cuadrado (ancho x ancho) hacia el lado de apertura no cruza muros
    def inside_room(name, x, y):
        return any(r[0] == name and r[2] - 1e-6 <= x <= r[4] + 1e-6 and r[3] - 1e-6 <= y <= r[5] + 1e-6 for r in rooms)
    for d in spec["doors"]:
        rs = _rooms_at_door(rooms, d)
        if len(rs) != 2: continue
        a, b = rs; tgt = b if (PRIO_N(b) > PRIO_N(a) or (PRIO_N(b) == PRIO_N(a) and _area(b) <= _area(a))) else a
        x1, y1, x2, y2 = d; w = abs(x2 - x1) + abs(y2 - y1)
        if abs(x1 - x2) < 1e-6:
            fx = 1 if tgt[2] >= x1 - 1e-6 else -1; lo, hi = min(y1, y2), max(y1, y2)
            pts = [(x1 + fx * (w + 0.10), lo + 0.02), (x1 + fx * (w + 0.10), hi - 0.02), (x1 + fx * w * 0.5, lo + 0.02), (x1 + fx * w * 0.5, hi - 0.02)]   # hoja + marco/holgura 0.10: la franja mide hoja + 0.15
        else:
            fy = 1 if tgt[3] >= y1 - 1e-6 else -1; lo, hi = min(x1, x2), max(x1, x2)
            pts = [(lo + 0.02, y1 + fy * (w + 0.10)), (hi - 0.02, y1 + fy * (w + 0.10)), (lo + 0.02, y1 + fy * w * 0.5), (hi - 0.02, y1 + fy * w * 0.5)]
        if not all(inside_room(tgt[0], px, py) for px, py in pts):
            add("error", "barrido_choca_muro", u"la puerta %s -> %s (%.2f m) no cabe abierta dentro de %s: la hoja golpea un muro (la franja debe medir hoja + 0.15)" % (a[0], b[0], w, tgt[0]))
    # 6g. la mesa nunca dentro de la cocina: ningun nombre mezcla cocina y comedor
    for n in areas:
        if u"Cocina" in n and u"Comedor" in n: add("error", "comedor_en_cocina", u"'%s': la mesa de comer no va dentro de la zona de trabajo de la cocina; comedor propio o en la sala (cocina abierta si se quiere)" % n)
    # 6n. ventilacion cruzada e iluminacion (Koenigsberger / Brown & DeKay)
    def facades(name):
        rs = [r for r in rooms if r[0] == name]; sides = set()
        for r in rs:
            if r[2] <= 1e-6: sides.add("W")
            if r[4] >= W - 1e-6: sides.add("E")
            if r[3] <= 1e-6 and not any(o[1] in ("ext", "void") and _touch(r, o) for o in rooms): sides.add("S")
            if r[5] >= H - 1e-6: sides.add("N")
            for o in rooms:
                if o[1] not in ("ext", "void") or not _touch(r, o): continue
                # lado real por el que toca al exterior
                if abs(o[4] - r[2]) < 1e-6: sides.add("W")
                elif abs(o[2] - r[4]) < 1e-6: sides.add("E")
                elif abs(o[5] - r[3]) < 1e-6: sides.add("S")
                elif abs(o[3] - r[5]) < 1e-6: sides.add("N")
        return sides
    # 6s. ventilacion de banos: todo bano (y medio bano) toca un muro exterior (fachada, patio o galeria) para ventilar los olores.
    # Un bano centrico solo con extractor no se admite (usuario: "banos en lugares centricos nunca es lo ideal").
    for name in areas:
        if not name.startswith((u"Ba\u00f1o", u"Medio")): continue
        if facades(name): continue
        add("error" if name.startswith(u"Ba\u00f1o") else "aviso", "bano_ventila", u"%s sin muro exterior: no puede ventilar los olores; llevarlo a fachada o a un patio" % name)
    for name in areas:
        b = _base(name)
        if not b or RULES["ontologia"][b]["ventana"] != "obligatoria": continue
        f = facades(name)
        # una fachada ocupada por closet propio no cuenta
        num = name.split(" ")[-1] if name.startswith(u"Dormitorio") else None
        if len(f) < 2:
            sev = "error" if name.startswith((u"Dormitorio 1", u"Sala")) else "aviso"
            add(sev, "ventilacion_cruzada", u"%s con una sola fachada (%s): sin ventilacion cruzada; prever ventana + rejilla alta o puerta enfrentada" % (name, u"/".join(sorted(f)) or u"ninguna"))
        rs = [r for r in rooms if r[0] == name]; big = max(rs, key=_area)
        depth = max(big[4] - big[2], big[5] - big[3])
        if depth > RULES["clima_rd"]["iluminacion"]["profundidad_max_desde_ventana"] + 0.01 and len(f) == 1:
            add("aviso", "iluminacion", u"%s: %.1f m de fondo con una sola fachada (max 5.0 m de luz util)" % (name, depth))
    # 6o. espacio perdido: rectangulos parciales de una estancia que no son franja de puerta ni closet y miden < 0.9 de ancho o < 0.8 m2
    for name in areas:
        rs = [r for r in rooms if r[0] == name]
        if len(rs) < 2: continue
        big = max(rs, key=_area)
        for r in rs:
            if r is big: continue
            w_, h_ = r[4] - r[2], r[5] - r[3]; small = min(w_, h_)
            is_door_strip = False
            for d in spec["doors"]:
                x1, y1, x2, y2 = d
                if r[2] - 1e-6 <= min(x1, x2) and max(x1, x2) <= r[4] + 1e-6 and r[3] - 1e-6 <= min(y1, y2) and max(y1, y2) <= r[5] + 1e-6: is_door_strip = True
                # segmento sobre un borde del rect con solape >= 0.6 tambien cuenta como franja de puerta
                if abs(x1 - x2) < 1e-6 and (abs(x1 - r[2]) < 1e-6 or abs(x1 - r[4]) < 1e-6) and min(max(y1, y2), r[5]) - max(min(y1, y2), r[3]) >= 0.4: is_door_strip = True
                if abs(y1 - y2) < 1e-6 and (abs(y1 - r[3]) < 1e-6 or abs(y1 - r[5]) < 1e-6) and min(max(x1, x2), r[4]) - max(min(x1, x2), r[2]) >= 0.4: is_door_strip = True
            if not is_door_strip and (small < 0.9 or _area(r) < 0.8):
                add("aviso", "espacio_perdido", u"%s: recodo de %.2f x %.2f sin uso (ni franja de puerta ni closet)" % (name, w_, h_))
    # 6q. muro ciego para el cabecero: un lado del rect principal sin fachada, sin puerta y sin vano abierto, de >= 2.4 m
    for dn in [n for n in areas if n.startswith(u"Dormitorio")]:
        rs = [r for r in rooms if r[0] == dn]; big = max(rs, key=_area)
        segs_open = list(spec["doors"]) + list(spec.get("open", []))
        ok_side = None
        for side, (o, c, lo, hi) in (("W", ("v", big[2], big[3], big[5])), ("E", ("v", big[4], big[3], big[5])), ("S", ("h", big[3], big[2], big[4])), ("N", ("h", big[5], big[2], big[4]))):
            if (o == "v" and c in (0.0, W)) or (o == "h" and c in (0.0, H)): continue        # fachada: llevara ventana
            if any(x[1] == "ext" and _touch(big, x) for x in rooms): pass
            cuts = []
            for sg in segs_open:
                x1, y1, x2, y2 = sg
                if o == "v" and abs(x1 - x2) < 1e-6 and abs(x1 - c) < 1e-6: cuts.append((max(min(y1, y2), lo), min(max(y1, y2), hi)))
                if o == "h" and abs(y1 - y2) < 1e-6 and abs(y1 - c) < 1e-6: cuts.append((max(min(x1, x2), lo), min(max(x1, x2), hi)))
            cuts = sorted([cc for cc in cuts if cc[1] > cc[0]])
            free = []; cur = lo
            for a, b in cuts:
                if a > cur: free.append(b - a if False else a - cur)
                cur = max(cur, b)
            free.append(hi - cur)
            if max(free) >= 2.4: ok_side = side; break
        if ok_side is None: add("error", "sin_muro_cabecero", u"%s no tiene un muro ciego de 2.4 m para la cama (fachadas, puertas o frentes de closet en todos los lados)" % dn)
    # 6m. closet dimensionado por dormitorio (principal 2.4 m / 1.5 m2) y nunca sobre fachada
    for dn in [n for n in areas if n.startswith(u"Dormitorio")]:
        num = dn.split(" ")[-1]; cl = [r for r in rooms if r[0] == u"Cl\u00f3set D" + num]
        if not cl: continue
        c = cl[0]; cw, ch = c[4] - c[2], c[5] - c[3]; length = max(cw, ch); area_c = cw * ch
        req = RULES["ontologia"][u"Cl\u00f3set"]["por_dormitorio"].get(dn, {"largo_min": 1.8, "m2_min": 1.1})
        if length < req["largo_min"] - 0.01 or area_c < req["m2_min"] - 0.01:
            add("error", "closet_tamano", u"%s: %.2f m / %.2f m2 (minimo %.1f m / %.1f m2 para %s)" % (c[0], length, area_c, req["largo_min"], req["m2_min"], dn))
        on_facade = c[2] <= 1e-6 and ch > cw or c[4] >= W - 1e-6 and ch > cw or c[3] <= 1e-6 and cw > ch or c[5] >= H - 1e-6 and cw > ch
        if on_facade: add("error", "closet_en_fachada", u"%s apoyado en un muro de fachada: quita ventana y ventilacion cruzada a %s" % (c[0], dn))
    # 6l. closet en el lado corto del dormitorio y con fondo 0.55-0.75
    for dn in [n for n in areas if n.startswith(u"Dormitorio")]:
        num = dn.split(" ")[-1]; cl = [r for r in rooms if r[0] == u"Cl\u00f3set D" + num]
        if not cl: continue
        c = cl[0]; cw, ch = c[4] - c[2], c[5] - c[3]; depth, length = min(cw, ch), max(cw, ch)
        if depth < 0.55 - 0.01 or depth > 0.75 + 0.01: add("error", "closet_fondo", u"%s: fondo %.2f (0.55-0.75)" % (c[0], depth))
        drs = [r for r in rooms if r[0] == dn]; xs = [r[2] for r in drs + cl] + [r[4] for r in drs + cl]; ys = [r[3] for r in drs + cl] + [r[5] for r in drs + cl]
        bw, bh = max(xs) - min(xs), max(ys) - min(ys)          # caja del dormitorio incluido el closet
        along_x = cw > ch
        short_is_x = bw <= bh
        # closet en el muro de la puerta del dormitorio (flujo 'dormir': closet junto a la puerta): valido aunque sea el lado largo
        cval = (c[3] if ch < cw else c[2]); cline = "h" if ch < cw else "v"
        cwall = None
        for r_ in drs:
            if cline == "h":
                if abs(r_[3] - c[5]) < 1e-6 or abs(r_[5] - c[3]) < 1e-6: cwall = ("h", c[3] if abs(r_[5] - c[3]) < 1e-6 else c[5])
            else:
                if abs(r_[2] - c[4]) < 1e-6 or abs(r_[4] - c[2]) < 1e-6: cwall = ("v", c[2] if abs(r_[4] - c[2]) < 1e-6 else c[4])
        # el muro exterior del closet (el que da al pasillo/vecino) es la linea opuesta a su frente
        wall_line = ("h", min(c[3], c[5]) if cline == "h" else None)
        door_on_closet_wall = False
        for d in spec["doors"]:
            rs = _rooms_at_door(rooms, d)
            if len(rs) == 2 and any(r_[0] == dn for r_ in rs):
                x1, y1, x2, y2 = d
                if cline == "h" and abs(y1 - y2) < 1e-6 and (abs(y1 - c[3]) < 1e-6 or abs(y1 - c[5]) < 1e-6): door_on_closet_wall = True
                if cline == "v" and abs(x1 - x2) < 1e-6 and (abs(x1 - c[2]) < 1e-6 or abs(x1 - c[4]) < 1e-6): door_on_closet_wall = True
        if along_x != short_is_x and abs(bw - bh) >= 0.5 and not door_on_closet_wall:
            # hay un lado corto interior (no fachada) sin puertas? solo entonces es un aviso
            x0b, y0b, x1b, y1b = min(xs), min(ys), max(xs), max(ys)
            shorts = [("S", y0b), ("N", y1b)] if short_is_x else [("W", x0b), ("E", x1b)]
            def side_free(sd, val):
                if (sd in "WE" and val in (0.0, W)) or (sd in "SN" and val in (0.0, H)): return False
                for d in spec["doors"]:
                    x1, y1, x2, y2 = d
                    if sd in "WE" and abs(x1 - val) < 1e-6 and abs(x1 - x2) < 1e-6 and y0b - 1e-6 <= min(y1, y2) and max(y1, y2) <= y1b + 1e-6: return False
                    if sd in "SN" and abs(y1 - val) < 1e-6 and abs(y1 - y2) < 1e-6 and x0b - 1e-6 <= min(x1, x2) and max(x1, x2) <= x1b + 1e-6: return False
                return True
            if any(side_free(sd, val) for sd, val in shorts):
                add("aviso", "closet_lado", u"%s en el lado largo del dormitorio (%.1f x %.1f) con un lado corto interior libre" % (c[0], bw, bh))
    # 6d. un solo comedor
    dn = [n for n in areas if u"Comedor" in n]
    if len(dn) > 1: add("error", "comedor_duplicado", u"varias piezas con comedor: %s (solo una lleva la mesa)" % u", ".join(dn))
    # 6c. el vestibulo/recibidor se abre a la sala sin puerta (paso libre)
    if ent and ent[1] == "circ" and not ent[0].startswith(u"Pasillo com"):      # el pasillo comun de un edificio reparte por puertas, no por vanos
        socials = [r for r in rooms if r[1] == "social"]
        opened = False
        for seg in spec.get("open", []):
            rs = rooms_at_seg(seg)
            if len(rs) == 2 and ent[0] in rs and any(sr[0] in rs for sr in socials): opened = True
        if not opened: add("error", "vestibulo_cerrado", u"%s no se abre a la sala sin puerta (debe ser paso libre)" % ent[0])
    # 7. conectividad: toda estancia alcanzable desde la entrada por puertas o aberturas
    def rooms_at_seg(seg):
        x1, y1, x2, y2 = seg
        if abs(x1 - x2) < 1e-6: pts = [(x1 - 0.05, (y1 + y2) / 2.0), (x1 + 0.05, (y1 + y2) / 2.0)]
        else: pts = [((x1 + x2) / 2.0, y1 - 0.05), ((x1 + x2) / 2.0, y1 + 0.05)]
        out = []
        for px, py in pts:
            for r in rooms:
                if r[2] - 1e-6 <= px <= r[4] + 1e-6 and r[3] - 1e-6 <= py <= r[5] + 1e-6: out.append(r[0]); break
        return out
    adj = {}
    def link(a, b):
        adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    for seg in list(spec["doors"]) + list(spec.get("open", [])):
        rs = rooms_at_seg(seg)
        if len(rs) == 2 and rs[0] != rs[1]: link(rs[0], rs[1])
    for i, a in enumerate(rooms):
        for b in rooms[i + 1:]:
            if a[0] == b[0] and _touch(a, b): link(a[0], b[0])
            if a[1] in ("ext", "void") and b[1] in ("ext", "void") and _touch(a, b): link(a[0], b[0])     # exteriores contiguos: sin muro
    start = ent[0] if ent else None
    seen = set([start]) if start else set(); stack = [start] if start else []
    while stack:
        n = stack.pop()
        for m in adj.get(n, ()):
            if m not in seen: seen.add(m); stack.append(m)
    for name in areas:
        if name.startswith(u"Patio"): continue                # patio de luz: sin acceso por diseno
        if name not in seen: add("error", "conectividad", u"%s no es alcanzable desde la entrada" % name)
    score = 10.0 - 1.5 * sum(1 for f in findings if f[0] == "error") - 0.4 * sum(1 for f in findings if f[0] == "aviso")
    return dict(id=spec.get("id"), name=spec.get("name"), total=total, pct=pct, findings=findings, score=max(0.0, round(score, 1)))


def report(v):
    lines = [u"Opcion %s %s: %.0f m2 | nota automatica %.1f/10" % (v["id"], v["name"], v["total"], v["score"])]
    lines.append(u"  reparto: " + ", ".join(u"%s %.0f%%" % (k, p) for k, p in sorted(v["pct"].items())))
    for sev, rule, msg in v["findings"]:
        lines.append(u"  [%s] %s: %s" % (sev.upper(), rule, msg))
    if not v["findings"]: lines.append(u"  sin observaciones")
    return u"\n".join(lines)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "built":
        # valida las specs TAL Y COMO SE CONSTRUYERON (built/opNN.json escritas por op_engine en la fase structure)
        import glob
        specs = [json.load(codecs.open(f, "r", "utf-8")) for f in sorted(glob.glob(os.path.join(HERE, "built", "op*.json")))]
        print("Validando %d specs construidas (built/)" % len(specs))
    else:
        specs = json.load(codecs.open(os.path.join(HERE, "specs.json"), "r", "utf-8"))
    for s in specs:
        out = report(validate(s))
        try: print(out)
        except Exception: print(out.encode("utf-8"))
