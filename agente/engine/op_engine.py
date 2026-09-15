# -*- coding: utf-8 -*-
"""Motor de plantas 12 x 8 en reticula comparativa. IronPython 2.7 dentro de Revit (pyRevit Routes).
Uso:
    import sys; sys.path.append(r"C:\\Users\\deyvi\\Documents\\RevitMCP\\engine")
    import op_engine; reload(op_engine)
    print(op_engine.run(doc, uidoc, DB, 0, "init"))        # archivo combinado vacio
    print(op_engine.run(doc, uidoc, DB, 3, "structure"))   # envolvente, muros, aberturas, habitaciones
    print(op_engine.run(doc, uidoc, DB, 3, "furnish"))     # amueblado
    print(op_engine.run(doc, uidoc, DB, 3, "refurnish"))   # quita mobiliario de esa opcion y vuelve a amueblar
"""
import math, json, codecs, os
from System.Collections.Generic import List

FT = 1.0 / 0.3048
def ft(v): return v * FT
def mt(v): return v * 0.3048
HERE = os.path.dirname(__file__)
EXT_T, INT_T, CLR = 0.115, 0.0375, 0.02
GAP, COLS = 4.0, 5
IDS = dict(lvl1=933, lvl2=1679, plan=76253, tag=58505, wt_int=80330, wt_ext=79707, floor_t=16274, tray=16273, col=61861, scol=11788,
           d70=13021, d80=13015, d90=13017, d100=13019, w160=15648, w140=15652, w120k=16245, w120=13892, w80=13894, w60=16235)
PRIO = {"circ": 0, "ext": 0, "social": 1, "humedo": 2, "serv": 2, "privado": 3}
def prio(r):
    """Jerarquia de servicio: la hoja abre hacia la estancia mas interior. pasillo < sala < cocina < dormitorio < lavadero/despensa < bano/closet/vestidor"""
    n = r["name"]
    if n.startswith(u"Cl\u00f3set"): return 1          # el closet es poco profundo: la hoja abre hacia el dormitorio
    if n.startswith((u"Ba\u00f1o", u"Medio", u"Vestidor")): return 5
    if n.startswith(u"Despensa"): return 4.6          # fondo de saco: la puerta siempre abre hacia la despensa
    if n.startswith(u"Lavadero"): return 4.5
    if r["zone"] == "privado": return 3
    if u"Cocina" in n: return 2
    return PRIO.get(r["zone"], 0)
ORDER = [u"Galer", u"Vest\u00edbulo", u"Recibidor", u"Comedor-Recibidor", u"Sala", u"Comedor", u"Cocina", u"Pasillo", u"Distribuidor", u"Medio", u"Ba\u00f1o",
         u"Lavadero", u"Despensa", u"Cl\u00f3set entrada", u"Estudio", u"Dormitorio 1", u"Dormitorio 2", u"Dormitorio", u"Vestidor", u"Cl\u00f3set"]


class Swallow(object):
    pass


FAILS = []      # mensajes de error de Revit que provocaron un rollback (se vacian en cada transaccion)


def make_swallower(DB):
    class _Sw(DB.IFailuresPreprocessor):
        def PreprocessFailures(self, fa):
            for f in list(fa.GetFailureMessages()):
                if f.GetSeverity() == DB.FailureSeverity.Warning: fa.DeleteWarning(f)
                else:
                    try: FAILS.append(f.GetDescriptionText())
                    except: FAILS.append("error sin descripcion")
                    return DB.FailureProcessingResult.ProceedWithRollBack
            return DB.FailureProcessingResult.Continue
    return _Sw()


def quiet(t, DB):
    fho = t.GetFailureHandlingOptions(); fho.SetFailuresPreprocessor(make_swallower(DB)); fho.SetClearAfterRollback(True)
    t.SetFailureHandlingOptions(fho)
    return t


def load_spec(opt_id):
    with codecs.open(os.path.join(HERE, "specs.json"), "r", "utf-8") as fh:
        specs = json.load(fh)
    for s in specs:
        if s["id"] == opt_id:
            return s
    raise Exception("opcion %s no existe" % opt_id)


def offset_for(opt_id):
    spec = load_spec(opt_id)
    if "origin" in spec: return float(spec["origin"][0]), float(spec["origin"][1])
    col = (opt_id - 1) % COLS; row = (opt_id - 1) // COLS
    return col * (12.0 + GAP), (8.0 + GAP) if row == 0 else 0.0


class Engine(object):
    def __init__(self, doc, uidoc, DB, spec, ox, oy):
        self.doc, self.uidoc, self.DB, self.spec = doc, uidoc, DB, spec
        self.ox, self.oy = ox, oy
        # nivel de trabajo (spec "level": "lvl1" | "lvl2"), nivel superior para rematar muros y pilares, y vista de planta (spec "view")
        lv_key = spec.get("level", "lvl1")
        self.lvl1 = doc.GetElement(DB.ElementId(IDS[lv_key]))
        if lv_key == "lvl1": self.lvl2 = doc.GetElement(DB.ElementId(IDS["lvl2"]))
        else:
            top = [l for l in DB.FilteredElementCollector(doc).OfClass(DB.Level).ToElements() if l.Elevation > self.lvl1.Elevation + 1.0]
            self.lvl2 = min(top, key=lambda l: l.Elevation) if top else None      # se crea en run() si falta
        self.plan = doc.GetElement(DB.ElementId(spec.get("view", IDS["plan"])))
        self.z0 = mt(self.lvl1.Elevation)
        self.ST = DB.Structure.StructuralType.NonStructural
        self.log = []; self.dirty = True
        self.rooms = [dict(name=r[0], zone=r[1], x0=r[2], y0=r[3], x1=r[4], y1=r[5]) for r in spec["rooms"]]
        self.W, self.H = [float(v) for v in spec.get("size", [12, 8])]      # envolvente (m); por defecto 12 x 8
        self.walls = []; self.windows = []; self.door_rects = []
        self.porches = [r for r in self.rooms if r["zone"] == "ext" and r["y0"] == 0 and r["y1"] < self.H]   # porches/balcones abiertos en la fachada sur
        self.porch = self.porches[0] if self.porches else None
        self.hinges = {}     # (o, c, lo, hi) -> 'lo' | 'hi'  (extremo donde va la bisagra)
        self.snap_doors()

    def snap_doors(self):
        """Cada puerta se pega al extremo de la arista compartida (jamba a 0.15 m de la esquina) y la bisagra queda del lado de la esquina."""
        J = 0.15
        out = []
        for x1, y1, x2, y2 in self.spec["doors"]:
            if abs(x1 - x2) < 1e-6:
                o, c, lo, hi = "v", x1, min(y1, y2), max(y1, y2); mid = (lo + hi) / 2.0
                a, b = self.room_at(c - 0.05, mid), self.room_at(c + 0.05, mid)
                if a is None or b is None: out.append([x1, y1, x2, y2]); continue
                slo, shi = max(a["y0"], b["y0"]), min(a["y1"], b["y1"])
            else:
                o, c, lo, hi = "h", y1, min(x1, x2), max(x1, x2); mid = (lo + hi) / 2.0
                a, b = self.room_at(mid, c - 0.05), self.room_at(mid, c + 0.05)
                if a is None or b is None: out.append([x1, y1, x2, y2]); continue
                slo, shi = max(a["x0"], b["x0"]), min(a["x1"], b["x1"])
            w = hi - lo
            # estancia servida (la que recibe la hoja): misma prioridad que build_doors
            pa, pb = prio(a), prio(b)
            if pa == pb: tgt = b if (b["x1"] - b["x0"]) * (b["y1"] - b["y0"]) <= (a["x1"] - a["x0"]) * (a["y1"] - a["y0"]) else a
            else: tgt = b if pb > pa else a
            tlo, thi = (tgt["y0"], tgt["y1"]) if o == "v" else (tgt["x0"], tgt["x1"])
            # la hoja abierta debe descansar contra un MURO REAL de la estancia servida: la esquina no vale si la
            # arista perpendicular en ese punto es una abertura o da a la misma estancia
            def solid_corner(val):
                # la hoja abierta (longitud w) debe descansar contra un muro real: el borde de la estancia servida
                # perpendicular a la puerta mas cercano al extremo 'val' (a menos de 0.25 m)
                po = "h" if o == "v" else "v"
                edges = (tgt["y0"], tgt["y1"]) if o == "v" else (tgt["x0"], tgt["x1"])
                pc = min(edges, key=lambda q: abs(q - val))
                if abs(pc - val) > 0.25: return 4                 # la esquina no es esquina de la estancia servida: la hoja quedaria en el aire
                if o == "v": span = (c, c + w) if tgt["x0"] >= c - 1e-6 else (c - w, c)
                else: span = (c, c + w) if tgt["y0"] >= c - 1e-6 else (c - w, c)
                bad = 0
                for k in range(4):
                    m = span[0] + (span[1] - span[0]) * (k + 0.5) / 4.0
                    if self.in_open(po, pc, m - 0.01, m + 0.01): bad += 1; continue
                    if po == "h": ra, rb = self.room_at(m, pc - 0.05), self.room_at(m, pc + 0.05)
                    else: ra, rb = self.room_at(pc - 0.05, m), self.room_at(pc + 0.05, m)
                    if ra is None or rb is None: continue           # borde exterior: muro
                    if ra["name"] == rb["name"]: bad += 1
                return bad                                         # 0 = apoyo completo (unico valido); > 0 la hoja sobresale del muro
            def swing_hits_closet(end, val):
                # cuadrado de barrido de la hoja dentro de la estancia servida; no debe tocar un closet ni pasar por su frente
                lo_, hi_ = (val + J, val + J + w) if end == "lo" else (val - J - w, val - J)
                if o == "v": sx = 1 if tgt["x0"] >= c - 1e-6 else -1; box = (min(c, c + sx * w), lo_, max(c, c + sx * w), hi_)
                else: sy = 1 if tgt["y0"] >= c - 1e-6 else -1; box = (lo_, min(c, c + sy * w), hi_, max(c, c + sy * w))
                # solo cuentan los closets de la PROPIA estancia servida (su frente abre a ella); el closet del vecino queda detras de un muro
                own = tgt["name"].replace(u"Dormitorio ", u"") if tgt["name"].startswith(u"Dormitorio") else None
                for q in self.rooms:
                    if not q["name"].startswith(u"Cl\u00f3set"): continue
                    if own is None or q["name"] != u"Cl\u00f3set D" + own: continue
                    if box[0] < q["x1"] + 0.3 and q["x0"] - 0.3 < box[2] and box[1] < q["y1"] + 0.3 and q["y0"] - 0.3 < box[3]: return True
                return False
            def support_len(val):
                # longitud de muro REAL continuo (perpendicular a la puerta, dentro de la estancia servida) a partir de la esquina 'val':
                # cuanto mas largo, mejor descansa la hoja y menos rincon deja (el testero de un closet de 0.65 pierde frente a un muro de 3 m)
                po = "h" if o == "v" else "v"
                edges = (tgt["y0"], tgt["y1"]) if o == "v" else (tgt["x0"], tgt["x1"])
                pc = min(edges, key=lambda q: abs(q - val))
                if abs(pc - val) > 0.25: return 0.0
                sgn = 1 if (tgt["x0"] >= c - 1e-6 if o == "v" else tgt["y0"] >= c - 1e-6) else -1
                L = 0.0
                while L < 6.0:
                    m = c + sgn * (L + 0.05)
                    if self.in_open(po, pc, m - 0.01, m + 0.01): break
                    ra, rb = (self.room_at(m, pc - 0.05), self.room_at(m, pc + 0.05)) if po == "h" else (self.room_at(pc - 0.05, m), self.room_at(pc + 0.05, m))
                    if ra is not None and rb is not None and ra["name"] == rb["name"]: break
                    if ra is None and rb is None: break
                    L += 0.1
                return L
            # la spec ya trae la puerta pegada a una esquina (jamba 0.10-0.20): se respeta esa esquina salvo que no tenga apoyo
            pref = "lo" if abs(lo - slo - J) <= 0.06 else ("hi" if abs(shi - hi - J) <= 0.06 else None)
            if shi - slo < w + 2 * J - 1e-6:
                # arista justa: la puerta se queda, pero la bisagra va al extremo donde la hoja descansa en muro real y mas largo
                sc = {"lo": solid_corner(lo), "hi": solid_corner(hi)}
                sl = {"lo": support_len(lo), "hi": support_len(hi)}
                hc = {"lo": swing_hits_closet("lo", slo), "hi": swing_hits_closet("hi", shi)}
                ranked = sorted(("lo", "hi"), key=lambda k: (sc[k] > 0, sc[k], -sl[k], hc[k]))
                end = ranked[0]
                if sc[end] > 0: self.out("AVISO hoja sin apoyo completo en ningun extremo:", [round(v, 2) for v in (x1, y1, x2, y2)])
                self.hinges[(o, round(c, 4), round(lo, 4), round(hi, 4))] = end
                out.append([x1, y1, x2, y2]); continue
            cands = []
            for end, val in (("lo", slo), ("hi", shi)):
                corner_of_target = abs(val - tlo) < 1e-6 or abs(val - thi) < 1e-6
                bad = solid_corner(val)
                cands.append(((5 if bad > 0 else 0) + (0 if corner_of_target else 1) + (3 if swing_hits_closet(end, val) else 0) + (0 if pref in (None, end) else 2) - min(support_len(val), 3.0) / 10.0, abs(val - mid), end, val))
            cands.sort(); _, _, end, val = cands[0]
            if cands[0][0] >= 5: self.out("AVISO hoja sin apoyo completo:", [round(v, 2) for v in (x1, y1, x2, y2)], "-> mover la puerta a una esquina con muro continuo >= hoja")
            nlo, nhi = (val + J, val + J + w) if end == "lo" else (val - J - w, val - J)
            seg = [c, nlo, c, nhi] if o == "v" else [nlo, c, nhi, c]
            self.hinges[(o, round(c, 4), round(nlo, 4), round(nhi, 4))] = end
            out.append(seg)
        # dos puertas no pueden compartir esquina (una hoja taparia la otra): la segunda se va al otro extremo
        def corner(seg, end):
            x1, y1, x2, y2 = seg
            if abs(x1 - x2) < 1e-6: return (x1, min(y1, y2) if end == "lo" else max(y1, y2))
            return (min(x1, x2) if end == "lo" else max(x1, x2), y1)
        info = []
        for seg in out:
            o = "v" if abs(seg[0] - seg[2]) < 1e-6 else "h"
            c = seg[0] if o == "v" else seg[1]; lo = min(seg[1], seg[3]) if o == "v" else min(seg[0], seg[2]); hi = max(seg[1], seg[3]) if o == "v" else max(seg[0], seg[2])
            info.append([seg, o, c, lo, hi, self.hinges.get((o, round(c, 4), round(lo, 4), round(hi, 4)))])
        for i in range(len(info)):
            for j in range(i):
                a, b = info[i], info[j]
                if not a[5] or not b[5]: continue
                ca, cb = corner(a[0], a[5]), corner(b[0], b[5])
                if math.hypot(ca[0] - cb[0], ca[1] - cb[1]) < 0.35:
                    seg, o, c, lo, hi, end = a; w = hi - lo
                    # buscar el otro extremo de la arista compartida
                    mid = (lo + hi) / 2.0
                    if o == "v": ra, rb = self.room_at(c - 0.05, mid), self.room_at(c + 0.05, mid); slo, shi = max(ra["y0"], rb["y0"]), min(ra["y1"], rb["y1"])
                    else: ra, rb = self.room_at(mid, c - 0.05), self.room_at(mid, c + 0.05); slo, shi = max(ra["x0"], rb["x0"]), min(ra["x1"], rb["x1"])
                    nend = "hi" if end == "lo" else "lo"
                    nlo, nhi = (slo + J, slo + J + w) if nend == "lo" else (shi - J - w, shi - J)
                    del self.hinges[(o, round(c, 4), round(lo, 4), round(hi, 4))]
                    self.hinges[(o, round(c, 4), round(nlo, 4), round(nhi, 4))] = nend
                    a[0] = [c, nlo, c, nhi] if o == "v" else [nlo, c, nhi, c]; a[3], a[4], a[5] = nlo, nhi, nend
        # barridos cruzados: dos hojas no pueden barrer la misma zona. Se recoloca la segunda al otro extremo de su arista.
        def swing(seg):
            x1, y1, x2, y2 = seg
            if abs(x1 - x2) < 1e-6:
                lo, hi = min(y1, y2), max(y1, y2); m = (lo + hi) / 2.0; a, b = self.room_at(x1 - 0.05, m), self.room_at(x1 + 0.05, m)
                if a is None or b is None: return None
                tgt = b if (prio(b) > prio(a) or (prio(b) == prio(a) and (b["x1"]-b["x0"])*(b["y1"]-b["y0"]) <= (a["x1"]-a["x0"])*(a["y1"]-a["y0"]))) else a
                fx = 1 if tgt is b else -1; w = hi - lo
                return (min(x1, x1 + fx * (w + 0.05)), lo, max(x1, x1 + fx * (w + 0.05)), hi)
            lo, hi = min(x1, x2), max(x1, x2); m = (lo + hi) / 2.0; a, b = self.room_at(m, y1 - 0.05), self.room_at(m, y1 + 0.05)
            if a is None or b is None: return None
            tgt = b if (prio(b) > prio(a) or (prio(b) == prio(a) and (b["x1"]-b["x0"])*(b["y1"]-b["y0"]) <= (a["x1"]-a["x0"])*(a["y1"]-a["y0"]))) else a
            fy = 1 if tgt is b else -1; w = hi - lo
            return (lo, min(y1, y1 + fy * (w + 0.05)), hi, max(y1, y1 + fy * (w + 0.05)))
        def cross(p, q): return p and q and p[0] < q[2] - 0.02 and q[0] < p[2] - 0.02 and p[1] < q[3] - 0.02 and q[1] < p[3] - 0.02
        for _ in range(3):
            moved = False
            for i in range(len(info)):
                for j in range(i):
                    if not cross(swing(info[i][0]), swing(info[j][0])): continue
                    seg, o, c, lo, hi, end = info[i]; w = hi - lo; mid = (lo + hi) / 2.0
                    if o == "v": ra, rb = self.room_at(c - 0.05, mid), self.room_at(c + 0.05, mid); slo, shi = max(ra["y0"], rb["y0"]), min(ra["y1"], rb["y1"])
                    else: ra, rb = self.room_at(mid, c - 0.05), self.room_at(mid, c + 0.05); slo, shi = max(ra["x0"], rb["x0"]), min(ra["x1"], rb["x1"])
                    nend = "hi" if end == "lo" else "lo"
                    nlo, nhi = (slo + J, slo + J + w) if nend == "lo" else (shi - J - w, shi - J)
                    nseg = [c, nlo, c, nhi] if o == "v" else [nlo, c, nhi, c]
                    if cross(swing(nseg), swing(info[j][0])):
                        # tampoco cabe en el otro extremo: centrar en la arista
                        nlo, nhi = (slo + shi) / 2.0 - w / 2.0, (slo + shi) / 2.0 + w / 2.0; nseg = [c, nlo, c, nhi] if o == "v" else [nlo, c, nhi, c]; nend = None
                        if cross(swing(nseg), swing(info[j][0])): self.out("AVISO puertas cruzadas sin solucion:", seg, info[j][0]); continue
                    if end: self.hinges.pop((o, round(c, 4), round(lo, 4), round(hi, 4)), None)
                    if nend: self.hinges[(o, round(c, 4), round(nlo, 4), round(nhi, 4))] = nend
                    info[i] = [nseg, o, c, nlo, nhi, nend]; moved = True
                    self.out("puerta recolocada por barrido cruzado:", [round(v, 2) for v in nseg])
            if not moved: break
        out = [x[0] for x in info]
        self.spec["doors"] = out
        # entrada: pegarla a la esquina mas cercana de la estancia de entrada
        ex, ey = self.spec["entry"]
        r = self.room_at(ex + (0.05 if ex == 0 else 0), ey + (0.05 if ey == 0 else 0))
        if r is not None and r["zone"] != "ext":
            def solid_v(xc):
                if self.in_open("v", xc, 0.0, 0.6): return False
                ra, rb = self.room_at(xc - 0.05, 0.3), self.room_at(xc + 0.05, 0.3)
                return ra is None or rb is None or ra["name"] != rb["name"]
            if ey == 0:
                lo_, hi_ = r["x0"], r["x1"]
                pref = sorted([("lo", (0 if solid_v(lo_) else 5) + abs(ex - lo_)), ("hi", (0 if solid_v(hi_) else 5) + abs(ex - hi_))], key=lambda q: q[1])
                end = pref[0][0]
                nx = (lo_ + J + 0.45) if end == "lo" else (hi_ - J - 0.45)
                taken = any(math.hypot(cx - (lo_ if end == "lo" else hi_), cy - 0.0) < 0.35 for cx, cy in [corner(sg, self.hinges.get(k)) for k, sg in [((("v" if abs(sg[0]-sg[2])<1e-6 else "h"), round(sg[0] if abs(sg[0]-sg[2])<1e-6 else sg[1], 4), round(min(sg[1], sg[3]) if abs(sg[0]-sg[2])<1e-6 else min(sg[0], sg[2]), 4), round(max(sg[1], sg[3]) if abs(sg[0]-sg[2])<1e-6 else max(sg[0], sg[2]), 4)), sg) for sg in out] if self.hinges.get(k)])
                if taken: end = "hi" if end == "lo" else "lo"; nx = (lo_ + J + 0.45) if end == "lo" else (hi_ - J - 0.45)
                if hi_ - lo_ >= 0.9 + 2 * J: self.spec["entry"] = [round(nx, 3), 0]; self.hinges[("h", 0.0, round(nx - 0.45, 4), round(nx + 0.45, 4))] = end
            elif ex == 0:
                lo_, hi_ = r["y0"], r["y1"]; end = "lo" if abs(ey - lo_) <= abs(ey - hi_) else "hi"
                ny = (lo_ + J + 0.45) if end == "lo" else (hi_ - J - 0.45)
                if hi_ - lo_ >= 0.9 + 2 * J: self.spec["entry"] = [0, round(ny, 3)]; self.hinges[("v", 0.0, round(ny - 0.45, 4), round(ny + 0.45, 4))] = end

    # ---------- utilidades (coordenadas locales de la opcion; P() aplica el desplazamiento)
    def out(self, *a):
        self.log.append(" ".join([x if isinstance(x, basestring) else str(x) for x in a]))
    def P(self, x, y, z=0): return self.DB.XYZ(ft(x + self.ox), ft(y + self.oy), ft(z + self.z0))     # toda la geometria a la cota del nivel de trabajo
    def line(self, a, b): return self.DB.Line.CreateBound(self.P(*a), self.P(*b))
    def sym(self, key):
        s = self.doc.GetElement(self.DB.ElementId(IDS[key]))
        if not s.IsActive: s.Activate()
        return s
    def fam(self, prefix):
        for s in self.DB.FilteredElementCollector(self.doc).OfClass(self.DB.FamilySymbol).ToElements():
            if s.FamilyName.startswith(prefix):
                if not s.IsActive: s.Activate()
                return s
        raise Exception("familia no cargada: " + prefix)
    def sized_type(self, prefix, base, params, label):
        """Tipo de familia con medidas propias: duplica 'base' como '<label> a x b' y fija los parametros de tipo (metros)."""
        DB = self.DB
        name = "%s %s" % (label, " x ".join("%.2f" % params[k] for k in sorted(params)))
        base_s = None
        for t in DB.FilteredElementCollector(self.doc).OfClass(DB.FamilySymbol).ToElements():
            if not t.FamilyName.startswith(prefix): continue
            tn = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()
            if tn == name:
                if not t.IsActive: t.Activate()
                return t
            if tn == base: base_s = t
        if base_s is None: raise Exception("tipo base no encontrado: %s / %s" % (prefix, base))
        ns = base_s.Duplicate(name)
        for k, v in params.items():
            pp = ns.LookupParameter(k)
            if pp is not None and not pp.IsReadOnly: pp.Set(ft(v))
        if not ns.IsActive: ns.Activate()
        self.dirty = True
        return ns
    def regen(self):
        if self.dirty: self.doc.Regenerate(); self.dirty = False
    def bbox(self, e):
        self.regen(); b = e.get_BoundingBox(None)
        return (mt(b.Min.X) - self.ox, mt(b.Min.Y) - self.oy, mt(b.Max.X) - self.ox, mt(b.Max.Y) - self.oy)
    def fmt(self, b): return "x[%.2f,%.2f] y[%.2f,%.2f]" % (b[0], b[2], b[1], b[3])
    def in_region(self, e, zlo=-0.6):
        try:
            b = e.get_BoundingBox(None)
            if b is None: return False
            cx, cy = mt((b.Min.X + b.Max.X) / 2) - self.ox, mt((b.Min.Y + b.Max.Y) / 2) - self.oy
            cz = mt((b.Min.Z + b.Max.Z) / 2) - self.z0
            return -0.5 <= cx <= self.W + 0.5 and -0.5 <= cy <= self.H + 1.5 and zlo <= cz < 2.6
        except: return False
    def room_at(self, x, y):
        for r in self.rooms:
            if r["x0"] - 1e-6 <= x <= r["x1"] + 1e-6 and r["y0"] - 1e-6 <= y <= r["y1"] + 1e-6: return r
        return None
    def in_open(self, o, c, lo, hi):
        for x1, y1, x2, y2 in self.spec.get("open", []):
            if o == "v" and abs(x1 - x2) < 1e-6 and abs(x1 - c) < 1e-6 and min(y1, y2) - 1e-6 <= lo and hi <= max(y1, y2) + 1e-6: return True
            if o == "h" and abs(y1 - y2) < 1e-6 and abs(y1 - c) < 1e-6 and min(x1, x2) - 1e-6 <= lo and hi <= max(x1, x2) + 1e-6: return True
        return False
    def wall_at(self, o, c, t):
        for w in self.walls:
            if w["o"] == o and abs(w["c"] - c) < 1e-3 and w["lo"] - 1e-3 <= t <= w["hi"] + 1e-3: return w
        return None
    def new_wall(self, a, b, wt_key, o, c, lo, hi, ext=False):
        w = self.DB.Wall.Create(self.doc, self.line(a, b), self.DB.ElementId(IDS[wt_key]), self.lvl1.Id, ft(3.0), 0.0, False, False)
        w.get_Parameter(self.DB.BuiltInParameter.WALL_HEIGHT_TYPE).Set(self.lvl2.Id)
        self.walls.append(dict(o=o, c=c, lo=lo, hi=hi, el=w, ext=ext)); self.dirty = True
        return w

    # ---------- fase estructura
    def clear_region(self, only_furniture=False):
        DB, doc = self.DB, self.doc
        ids = List[DB.ElementId]()
        cats = [DB.BuiltInCategory.OST_PlumbingFixtures, DB.BuiltInCategory.OST_Casework, DB.BuiltInCategory.OST_ElectricalEquipment, DB.BuiltInCategory.OST_Furniture,
                DB.BuiltInCategory.OST_SpecialityEquipment, DB.BuiltInCategory.OST_FurnitureSystems, DB.BuiltInCategory.OST_Site, DB.BuiltInCategory.OST_Parking,
                DB.BuiltInCategory.OST_Planting, DB.BuiltInCategory.OST_Entourage]   # TV, lavadora, coche, plaza, arboles (antes se duplicaban en cada reconstruccion)
        if not only_furniture:
            cats += [DB.BuiltInCategory.OST_Doors, DB.BuiltInCategory.OST_Windows, DB.BuiltInCategory.OST_RoomTags, DB.BuiltInCategory.OST_Rooms,
                     DB.BuiltInCategory.OST_RoomSeparationLines, DB.BuiltInCategory.OST_StructuralColumns, DB.BuiltInCategory.OST_Columns, DB.BuiltInCategory.OST_TextNotes]
        for c in cats:
            for e in DB.FilteredElementCollector(doc).OfCategory(c).WhereElementIsNotElementType().ToElements():
                if c == DB.BuiltInCategory.OST_Rooms:
                    loc = e.Location; pt = loc.Point if loc is not None and hasattr(loc, "Point") else None
                    if pt is None or e.Area <= 1e-6: ids.Add(e.Id); continue          # no colocada o redundante: fuera siempre
                    if e.LevelId != self.lvl1.Id: continue
                    x, y = mt(pt.X) - self.ox, mt(pt.Y) - self.oy
                    if -0.5 <= x <= self.W + 0.5 and -0.5 <= y <= self.H + 1.5: ids.Add(e.Id)
                    continue
                if c == DB.BuiltInCategory.OST_TextNotes:
                    if e.OwnerViewId != self.plan.Id: continue
                    q = e.Coord; x, y = mt(q.X) - self.ox, mt(q.Y) - self.oy
                    if -0.5 <= x <= self.W + 0.5 and -0.5 <= y <= self.H + 1.8: ids.Add(e.Id)
                elif c == DB.BuiltInCategory.OST_RoomTags:
                    if e.OwnerViewId == self.plan.Id and self.in_region(e): ids.Add(e.Id)
                elif c == DB.BuiltInCategory.OST_RoomSeparationLines:
                    try:
                        z = mt(e.GeometryCurve.GetEndPoint(0).Z) - self.z0
                        if -0.6 <= z < 2.6 and self.in_region(e): ids.Add(e.Id)
                    except: pass
                elif self.in_region(e): ids.Add(e.Id)
        for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall).ToElements():
            if self.in_region(w) and (not only_furniture or w.WallType.Kind == DB.WallKind.Curtain): ids.Add(w.Id)
        for f in DB.FilteredElementCollector(doc).OfClass(DB.Floor).ToElements():
            if self.in_region(f, zlo=-2.5) and (not only_furniture or f.FloorType.Id.Value == IDS["tray"]): ids.Add(f.Id)   # incluye el vaso de la piscina (-1.5)
        if not only_furniture:
            try:
                from Autodesk.Revit.DB import Architecture as ARCH
                for st in DB.FilteredElementCollector(doc).OfClass(ARCH.Stairs).ToElements():
                    if self.in_region(st): ids.Add(st.Id)
                for rl in DB.FilteredElementCollector(doc).OfClass(ARCH.Railing).ToElements():
                    if self.in_region(rl): ids.Add(rl.Id)
            except Exception as e: self.out("aviso limpieza escaleras:", str(e)[:80])
        if ids.Count: doc.Delete(ids)
        self.dirty = True; self.out("Region limpiada:", ids.Count, "elementos")

    # material de suelo por uso (lectura del render de presentacion: madera clara dentro, piedra gris en terrazas y banos, cesped, pavimento)
    FLOOR_MATS = ((u"Jard", "MCP cesped", "Hierba"), (u"Deck", "MCP piedra", "Baldosas de piedra"), (u"Terraza", "MCP piedra", "Baldosas de piedra"),
                  (u"Balc", "MCP piedra", "Baldosas de piedra"), (u"Marquesina", "MCP pavimento", "Asfalto, pavimento, gris claro"))
    FLOOR_MATS_INT = ((u"Ba\u00f1o", "MCP piedra", "Baldosas de piedra"), (u"Medio", "MCP piedra", "Baldosas de piedra"), (u"Lavadero", "MCP piedra", "Baldosas de piedra"))
    def floor_type_named(self, name, material):
        """Tipo de suelo 'name' (duplicado del tipo base) con todas sus capas en el material 'material'. Se crea una vez."""
        DB, doc = self.DB, self.doc
        for t in DB.FilteredElementCollector(doc).OfClass(DB.FloorType).ToElements():
            if t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == name: return t
        base = doc.GetElement(DB.ElementId(IDS["floor_t"]))
        t = base.Duplicate(name)
        mat = next((m for m in DB.FilteredElementCollector(doc).OfClass(DB.Material).ToElements() if m.Name == material), None)
        if mat is not None:
            cs = t.GetCompoundStructure()
            for i in range(cs.LayerCount): cs.SetMaterialId(i, mat.Id)
            t.SetCompoundStructure(cs)
        return t
    def floor_type_for(self, r):
        for pref, tname, mat in self.FLOOR_MATS:
            if r["name"].startswith(pref) and r["zone"] == "ext": return self.floor_type_named(tname, mat)
        for pref, tname, mat in self.FLOOR_MATS_INT:
            if r["name"].startswith(pref): return self.floor_type_named(tname, mat)
        return self.floor_type_named("MCP parquet", "Madera - Parquet")

    def build_envelope(self):
        DB, doc = self.DB, self.doc
        loop = DB.CurveLoop()
        W, H = self.W, self.H
        voids = [r for r in self.rooms if r["zone"] == "void"]
        exts = [r for r in self.rooms if r["zone"] == "ext"]
        if not voids and not exts:
            for a, b in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]: loop.Append(self.line(a, b))
            DB.Floor.Create(doc, List[DB.CurveLoop]([loop]), DB.ElementId(IDS["floor_t"]), self.lvl1.Id)
        else:
            # con vacios o exteriores: un suelo por pieza, con el material de su uso (cesped, deck, pavimento); la piscina no lleva forjado
            for r in self.rooms:
                if r["zone"] == "void" or r["name"].startswith((u"Escalera", u"Piscina")): continue     # hueco de escalera y vaso: sin forjado
                lp = DB.CurveLoop()
                for a, b in [((r["x0"], r["y0"]), (r["x1"], r["y0"])), ((r["x1"], r["y0"]), (r["x1"], r["y1"])), ((r["x1"], r["y1"]), (r["x0"], r["y1"])), ((r["x0"], r["y1"]), (r["x0"], r["y0"]))]: lp.Append(self.line(a, b))
                DB.Floor.Create(doc, List[DB.CurveLoop]([lp]), self.floor_type_for(r).Id, self.lvl1.Id)
        def void_at(x, y):
            r = self.room_at(x, y); return r is not None and r["zone"] == "void"
        def perimeter(a, b, o, c, lo, hi):
            # tramos CONTINUOS del perimetro, omitiendo solo los que dan a un porche (fachada sur) o a un vacio.
            # No se parte el muro en cada esquina interior: una ventana centrada en un tramo partido no podria cortarlo.
            pts = sorted(set([lo, hi] + [v for r in self.rooms for v in ((r["x0"], r["x1"]) if o == "h" else (r["y0"], r["y1"])) if lo < v < hi]))
            keep = []
            for p0, p1 in zip(pts[:-1], pts[1:]):
                m = (p0 + p1) / 2.0
                omit = (o == "h" and c == 0.0 and any(p["x0"] - 1e-6 <= m <= p["x1"] + 1e-6 for p in self.porches))
                inside = (m, 0.05) if (o == "h" and c == 0.0) else (m, H - 0.05) if o == "h" else (0.05, m) if c == 0.0 else (W - 0.05, m)
                omit = omit or void_at(*inside)
                if omit: continue
                if keep and abs(keep[-1][1] - p0) < 1e-6: keep[-1] = (keep[-1][0], p1)
                else: keep.append((p0, p1))
            for p0, p1 in keep:
                A = (p0, c) if o == "h" else (c, p0); B = (p1, c) if o == "h" else (c, p1)
                self.new_wall(A, B, "wt_ext", o, c, p0, p1, True)
        perimeter((0, 0), (W, 0), "h", 0.0, 0.0, W)
        perimeter((W, 0), (W, H), "v", W, 0.0, H)
        perimeter((W, H), (0, H), "h", H, 0.0, W)
        perimeter((0, H), (0, 0), "v", 0.0, 0.0, H)
        for porch in self.porches:
            col = self.sym("col"); px0, px1 = porch["x0"], porch["x1"]
            n = max(2, int(round((px1 - px0) / 3.0)) + 1); xs = [px0 + 0.15 + (px1 - px0 - 0.3) * i / (n - 1) for i in range(n)]
            for x in xs:
                c = doc.Create.NewFamilyInstance(self.PL(x, 0.15), col, self.lvl1, self.ST)
                p = c.get_Parameter(DB.BuiltInParameter.FAMILY_TOP_LEVEL_PARAM)
                if p: p.Set(self.lvl2.Id)
            ca = DB.CurveArray(); ca.Append(self.line((px0, 0), (px1, 0)))
            doc.Create.NewRoomBoundaryLines(DB.SketchPlane.Create(doc, self.lvl1.Id), ca, self.plan)
            self.out("%s: fachada sur abierta en x %.1f-%.1f con %d pilares" % (porch["name"], px0, px1, n))
        if self.spec.get("columns"):
            scol = self.sym("scol"); n = 0
            for x in self.spec["columns"][0]:
                for y in self.spec["columns"][1]:
                    c = doc.Create.NewFamilyInstance(self.PL(x, y), scol, self.lvl1, DB.Structure.StructuralType.Column)
                    p = c.get_Parameter(DB.BuiltInParameter.FAMILY_TOP_LEVEL_PARAM)
                    if p: p.Set(self.lvl2.Id)
                    n += 1
            self.out("Pilares estructurales:", n)
        tnt = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).FirstElement()
        label = u"Opci\u00f3n %02d \u00b7 %s" % (self.spec["id"], self.spec["name"])
        DB.TextNote.Create(doc, self.plan.Id, self.P(0, self.H + 0.9), label, tnt.Id)
        self.dirty = True; self.out("Envolvente creada")

    def build_walls(self):
        DB, doc = self.DB, self.doc
        lines = {}
        for r in self.rooms:
            for o, c, lo, hi in (("v", r["x0"], r["y0"], r["y1"]), ("v", r["x1"], r["y0"], r["y1"]), ("h", r["y0"], r["x0"], r["x1"]), ("h", r["y1"], r["x0"], r["x1"])):
                if (o == "v" and c in (0.0, self.W)) or (o == "h" and c in (0.0, self.H)): continue
                lines.setdefault((o, round(c, 4)), set()).update([lo, hi])
        for x1, y1, x2, y2 in self.spec.get("open", []):
            if abs(x1 - x2) < 1e-6: lines.setdefault(("v", round(x1, 4)), set()).update([min(y1, y2), max(y1, y2)])
            else: lines.setdefault(("h", round(y1, 4)), set()).update([min(x1, x2), max(x1, x2)])
        segs = []
        for (o, c), pts in lines.items():
            pts = sorted(pts)
            for lo, hi in zip(pts[:-1], pts[1:]):
                mid = (lo + hi) / 2.0
                if o == "v": a, b = self.room_at(c - 0.05, mid), self.room_at(c + 0.05, mid)
                else: a, b = self.room_at(mid, c - 0.05), self.room_at(mid, c + 0.05)
                if a is None or b is None: continue
                if a["name"] == b["name"]: kind = "none"
                elif a["zone"] in ("ext", "void") and b["zone"] in ("ext", "void"): kind = "open"   # jardin/marquesina/deck/piscina entre si: sin muro, solo linea de habitacion
                elif self.in_open(o, c, lo, hi): kind = "open"
                elif a["zone"] in ("ext", "void") or b["zone"] in ("ext", "void"): kind = "wall_ext"
                else: kind = "wall_int"
                segs.append((o, c, lo, hi, kind))
        segs.sort(); merged = []
        for s in segs:
            if merged and merged[-1][0] == s[0] and abs(merged[-1][1] - s[1]) < 1e-6 and abs(merged[-1][3] - s[2]) < 1e-6 and merged[-1][4] == s[4]:
                merged[-1] = (s[0], s[1], merged[-1][2], s[3], s[4])
            else: merged.append(s)
        seps = DB.CurveArray(); nw = 0
        for o, c, lo, hi, kind in merged:
            a = (c, lo) if o == "v" else (lo, c); b = (c, hi) if o == "v" else (hi, c)
            if kind in ("wall_int", "wall_ext"):
                self.new_wall(a, b, "wt_ext" if kind == "wall_ext" else "wt_int", o, c, lo, hi, kind == "wall_ext"); nw += 1
            elif kind == "open": seps.Append(self.line(a, b))
        self.regen(); self.out("Tabiques:", nw)
        if seps.Size:
            sp = DB.SketchPlane.Create(doc, self.lvl1.Id)
            doc.Create.NewRoomBoundaryLines(sp, seps, self.plan); self.dirty = True; self.out("Separaciones:", seps.Size)

    def door_type(self, w):
        if w >= 0.95: return "d100"
        if w >= 0.85: return "d90"
        if w >= 0.75: return "d80"
        return "d70"

    def place_door(self, o, c, lo, hi, fx, fy, label):
        DB, doc = self.DB, self.doc
        host = self.wall_at(o, c, (lo + hi) / 2.0)
        if host is None: self.out("SIN MURO para puerta", label, o, c, lo, hi); return
        x, y = (c, (lo + hi) / 2.0) if o == "v" else ((lo + hi) / 2.0, c)
        d = doc.Create.NewFamilyInstance(self.P(x, y), self.sym(self.door_type(hi - lo)), host["el"], self.lvl1, self.ST)
        doc.Regenerate(); f = d.FacingOrientation
        if abs(f.X - fx) > 0.1 or abs(f.Y - fy) > 0.1: d.flipFacing()
        end = self.hinges.get((o, round(c, 4), round(lo, 4), round(hi, 4)))
        if end:
            doc.Regenerate(); h = d.HandOrientation
            want = (0, -1) if (o == "v" and end == "lo") else (0, 1) if o == "v" else (-1, 0) if end == "lo" else (1, 0)
            if h.X * want[0] + h.Y * want[1] < 0: d.flipHand()
        w = hi - lo; self.dirty = True
        if o == "v": self.door_rects.append((min(x, x + fx * (w + 0.1)), lo, max(x, x + fx * (w + 0.1)), hi))
        else: self.door_rects.append((lo, min(y, y + fy * (w + 0.1)), hi, max(y, y + fy * (w + 0.1))))
        self.out("Puerta", label, "%.2f,%.2f" % (x, y), "%.2f m" % w, "abre (%d,%d)" % (fx, fy))

    def build_doors(self):
        for x1, y1, x2, y2 in self.spec["doors"]:
            if abs(x1 - x2) < 1e-6:
                o, c, lo, hi = "v", x1, min(y1, y2), max(y1, y2); mid = (lo + hi) / 2.0
                a, b = self.room_at(c - 0.05, mid), self.room_at(c + 0.05, mid)
            else:
                o, c, lo, hi = "h", y1, min(x1, x2), max(x1, x2); mid = (lo + hi) / 2.0
                a, b = self.room_at(mid, c - 0.05), self.room_at(mid, c + 0.05)
            if a is None or b is None: self.out("puerta fuera", x1, y1); continue
            pa, pb = prio(a), prio(b)
            if pa == pb:
                aa = (a["x1"] - a["x0"]) * (a["y1"] - a["y0"]); ab = (b["x1"] - b["x0"]) * (b["y1"] - b["y0"]); target_b = ab <= aa
            else: target_b = pb > pa
            sgn = 1 if target_b else -1
            fx, fy = (sgn, 0) if o == "v" else (0, sgn)
            self.place_door(o, c, lo, hi, fx, fy, (b if target_b else a)["name"])
        ex, ey = self.spec["entry"]
        r = self.room_at(ex + (0.05 if ex == 0 else 0), ey + (0.05 if ey == 0 else 0))
        if r is not None and r["zone"] == "ext": self.out("Entrada por galeria: sin puerta exterior"); return
        if r is not None and r["zone"] not in ("circ", "social"): self.out("AVISO: la entrada no abre a vestibulo ni sala:", r["name"])
        if ey == 0: self.place_door("h", 0.0, ex - 0.45, ex + 0.45, 0, 1, "ENTRADA")
        elif ex == 0: self.place_door("v", 0.0, ey - 0.45, ey + 0.45, 1, 0, "ENTRADA")

    def win_type(self, r, L):
        n, z = r["name"], r["zone"]
        if n.startswith(u"Ba\u00f1o") or n.startswith(u"Medio"): return "w80", 1.5
        if u"Cocina" in n: return ("w120k", 1.1)
        if z == "social": return ("w160" if L >= 3.0 else "w140", 0.9)
        if n.startswith(u"Dormitorio") or n.startswith(u"Estudio"): return ("w160" if L >= 3.6 else "w140", 0.9)
        if z == "privado": return ("w80", 1.5)
        return ("w60", 1.5)

    def build_openings(self):
        """Corredera real: en cada vano abierto entre una estancia interior y una exterior se abre el muro (hueco de 2.10 m) de lado a lado.
        Antes el vano era solo una linea de habitacion y el muro seguia entero (y recibia ventanas encima): el plano mentia."""
        DB, doc = self.DB, self.doc; n = 0
        for x1, y1, x2, y2 in self.spec.get("open", []):
            vert = abs(x1 - x2) < 1e-6
            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            a, b = (self.room_at(mx - 0.05, my), self.room_at(mx + 0.05, my)) if vert else (self.room_at(mx, my - 0.05), self.room_at(mx, my + 0.05))
            if a is None or b is None: continue
            if not ((a["zone"] == "ext") != (b["zone"] == "ext")): continue
            if a["zone"] == "void" or b["zone"] == "void": continue
            host = self.wall_at("v" if vert else "h", x1 if vert else y1, my if vert else mx)
            if host is None: continue          # el muro ya se construyo partido en el vano (build_walls omite las aberturas): nada que abrir
            try:
                lo, hi = (min(y1, y2), max(y1, y2)) if vert else (min(x1, x2), max(x1, x2))
                p1 = self.P(x1, lo, 0.0) if vert else self.P(lo, y1, 0.0)
                p2 = self.P(x1, hi, 2.1) if vert else self.P(hi, y1, 2.1)
                doc.Create.NewOpening(host["el"], p1, p2); n += 1
            except Exception as e: self.out("corredera fallo:", str(e)[:100])
        if n: self.out("Correderas (vanos en muro):", n)
        self.dirty = True

    def build_windows(self):
        DB, doc = self.DB, self.doc
        ex, ey = self.spec["entry"]
        blocked = [(("h", y1, min(x1, x2), max(x1, x2)) if abs(y1 - y2) < 1e-6 else ("v", x1, min(y1, y2), max(y1, y2))) for x1, y1, x2, y2 in self.spec["doors"]]
        # vanos abiertos (correderas a terraza/balcon, aberturas): tambien bloquean el muro para las ventanas (+0.3 a cada lado)
        blocked += [(("h", y1, min(x1, x2) - 0.3, max(x1, x2) + 0.3) if abs(y1 - y2) < 1e-6 else ("v", x1, min(y1, y2) - 0.3, max(y1, y2) + 0.3)) for x1, y1, x2, y2 in self.spec.get("open", [])]
        if ey == 0: blocked.append(("h", 0.0, ex - 0.5, ex + 0.5))
        if ex == 0: blocked.append(("v", 0.0, ey - 0.5, ey + 0.5))
        n = 0
        for r in self.rooms:
            if r["zone"] in ("ext", "void") or r["name"].startswith((u"Cl\u00f3set", u"Vestidor", u"Despensa", u"Cuarto de bombas")): continue
            only_patio = r["zone"] == "circ"          # un pasillo solo recibe ventana si da a un patio de luz
            cand = []
            for o, c, lo, hi, side in (("v", r["x0"], r["y0"], r["y1"], "W"), ("v", r["x1"], r["y0"], r["y1"], "E"), ("h", r["y0"], r["x0"], r["x1"], "S"), ("h", r["y1"], r["x0"], r["x1"], "N")):
                mid = (lo + hi) / 2.0
                other = self.room_at(c + (-0.05 if side in "WS" else 0.05), mid) if o == "v" else self.room_at(mid, c + (-0.05 if side == "S" else 0.05))
                exterior = (o == "v" and c in (0.0, self.W)) or (o == "h" and c in (0.0, self.H)) or (other is not None and other["zone"] in ("ext", "void"))
                if not exterior: continue
                if o == "h" and c == 0.0 and any(p_["x0"] - 1e-6 <= (lo + hi) / 2.0 <= p_["x1"] + 1e-6 for p_ in self.porches): continue
                to_patio = other is not None and other["name"].startswith(u"Patio")
                free = [(lo, hi)]
                for bo, bc, blo, bhi in blocked:
                    if bo == o and abs(bc - c) < 1e-6:
                        nf = []
                        for flo, fhi in free:
                            if bhi <= flo or blo >= fhi: nf.append((flo, fhi))
                            else:
                                if blo - flo > 0.3: nf.append((flo, blo))
                                if fhi - bhi > 0.3: nf.append((bhi, fhi))
                        free = nf
                if not free: continue
                flo, fhi = max(free, key=lambda f: f[1] - f[0])
                if fhi - flo < 1.3: continue
                cand.append((fhi - flo, o, c, flo, fhi, side, to_patio))
            if only_patio: cand = [q for q in cand if q[6]]
            if not cand: continue
            # ventana al patio de luz solo cuando la estancia no tiene otra fachada (el patio es estrecho: no roba el muro de TV a la sala)
            if any(not q[6] for q in cand): cand = [q for q in cand if not q[6]]
            cand = [q[:6] for q in cand]
            shift = {}; small = None; high = None
            if r["name"].startswith(u"Dormitorio"):
                plan = self.bed_plan(r)
                if plan:
                    _, hb, center = plan; tvside = {"W": "E", "E": "W", "S": "N", "N": "S"}[hb]
                    behind = [q for q in cand if q[5] == hb]
                    cand = [q for q in cand if q[5] != hb]                     # nunca detras del cabecero...
                    if not cand and behind:
                        # ...salvo que sea la UNICA fachada: ventana alta sobre el cabecero (alfeizar 1.5) en vez de dejar el dormitorio a ciegas
                        cand = behind[:1]; high = (behind[0][1], behind[0][2]); self.out("  ventana alta sobre el cabecero", r["name"])
                    for q in list(cand):
                        L2, o2, c2, lo2, hi2, side2 = q
                        if side2 == tvside:
                            # ventana pequena en la esquina mas alejada del eje de la cama (la TV va en el eje)
                            pos = (lo2 + 0.62) if abs(lo2 - center) >= abs(hi2 - center) else (hi2 - 0.62)
                            shift[(o2, c2)] = pos; small = (o2, c2)
                    self.out("  plan cama", r["name"], "cabecero", hb, "eje %.2f" % center)
                cand.sort(reverse=True); cand = cand[:2]
            elif r["name"].startswith(u"Estudio"):
                cand.sort(reverse=True); cand = cand[:1]
            for L, o, c, flo, fhi, side in cand:
                key, sill = self.win_type(r, L)
                if small == (o, c): key, sill = "w120", 0.9
                if high == (o, c): key, sill = "w120", 1.5
                mid = shift.get((o, c), (flo + fhi) / 2.0)
                host = self.wall_at(o, c, mid)
                if host is None: continue
                x, y = (c, mid) if o == "v" else (mid, c)
                w = doc.Create.NewFamilyInstance(self.P(x, y), self.sym(key), host["el"], self.lvl1, self.ST)
                p = w.get_Parameter(DB.BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM)
                if p and not p.IsReadOnly: p.Set(ft(sill))
                self.windows.append(dict(name=r["name"], side=side, rect=(r["x0"], r["y0"], r["x1"], r["y1"]), pos=mid)); n += 1
        self.dirty = True; self.out("Ventanas:", n)

    def build_rooms(self):
        DB, doc = self.DB, self.doc
        self.regen()
        names = []
        for r in self.rooms:
            if r["zone"] != "void" and not r["name"].startswith(u"Piscina") and r["name"] not in names: names.append(r["name"])
        tnt = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).FirstElement()
        for r in [q for q in self.rooms if q["name"].startswith(u"Piscina")]:
            DB.TextNote.Create(doc, self.plan.Id, self.P((r["x0"] + r["x1"]) / 2.0 - 0.6, (r["y0"] + r["y1"]) / 2.0), u"%s %.0f m\u00b2" % (r["name"], (r["x1"] - r["x0"]) * (r["y1"] - r["y0"])), tnt.Id)
        def prio(n):
            for i, k in enumerate(ORDER):
                if n.startswith(k): return i
            return 99
        names.sort(key=prio)
        pos = []
        for n in names:
            rects = [r for r in self.rooms if r["name"] == n]
            r = max(rects, key=lambda q: (q["x1"] - q["x0"]) * (q["y1"] - q["y0"]))
            pos.append([n, (r["x0"] + r["x1"]) / 2.0, (r["y0"] + r["y1"]) / 2.0, r])
        for i in range(len(pos)):
            for j in range(len(pos)):
                if i == j: continue
                a, b = pos[i], pos[j]
                if abs(a[1] - b[1]) < 2.4 and abs(a[2] - b[2]) < 0.9:
                    r = b[3]
                    if b[2] - 0.9 > r["y0"] + 0.4: b[2] -= 0.9
                    elif b[2] + 0.9 < r["y1"] - 0.4: b[2] += 0.9
        for i, (n, cx, cy, r) in enumerate(pos, 1):
            room = doc.Create.NewRoom(self.lvl1, DB.UV(ft((r["x0"] + r["x1"]) / 2.0 + self.ox), ft((r["y0"] + r["y1"]) / 2.0 + self.oy)))
            room.get_Parameter(DB.BuiltInParameter.ROOM_NAME).Set(n); room.get_Parameter(DB.BuiltInParameter.ROOM_NUMBER).Set("%02d" % i)
            tag = doc.Create.NewRoomTag(DB.LinkElementId(room.Id), DB.UV(ft(cx + self.ox), ft(cy + self.oy)), self.plan.Id)
            tag.RoomTagType = doc.GetElement(DB.ElementId(IDS["tag"]))
        self.dirty = True; self.regen()
        for room in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType().ToElements():
            if self.in_region(room):
                self.out(room.get_Parameter(DB.BuiltInParameter.ROOM_NUMBER).AsString(), room.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString(), "%.1f m2" % (room.Area * 0.09290304))

    # ---------- registro desde el modelo (para amueblar en otra llamada)
    def rebuild_registry(self):
        DB, doc = self.DB, self.doc
        self.walls = []
        for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall).ToElements():
            if not self.in_region(w) or w.WallType.Kind == DB.WallKind.Curtain: continue
            lc = w.Location
            if not hasattr(lc, "Curve"): continue
            a, b = lc.Curve.GetEndPoint(0), lc.Curve.GetEndPoint(1)
            ax, ay, bx, by = mt(a.X) - self.ox, mt(a.Y) - self.oy, mt(b.X) - self.ox, mt(b.Y) - self.oy
            if abs(ax - bx) < 0.01: self.walls.append(dict(o="v", c=ax, lo=min(ay, by), hi=max(ay, by), el=w))
            else: self.walls.append(dict(o="h", c=ay, lo=min(ax, bx), hi=max(ax, bx), el=w))
        self.windows = []
        for w in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Windows).WhereElementIsNotElementType().ToElements():
            if not self.in_region(w): continue
            p = w.Location.Point; x, y = mt(p.X) - self.ox, mt(p.Y) - self.oy
            for r in self.rooms:
                for side, ok in (("W", abs(x - r["x0"]) < 0.05 and r["y0"] < y < r["y1"]), ("E", abs(x - r["x1"]) < 0.05 and r["y0"] < y < r["y1"]),
                                 ("S", abs(y - r["y0"]) < 0.05 and r["x0"] < x < r["x1"]), ("N", abs(y - r["y1"]) < 0.05 and r["x0"] < x < r["x1"])):
                    if ok: self.windows.append(dict(name=r["name"], side=side, rect=(r["x0"], r["y0"], r["x1"], r["y1"]), pos=(y if side in "WE" else x)))
        self.door_rects = []
        for d in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Doors).WhereElementIsNotElementType().ToElements():
            if not self.in_region(d): continue
            p = d.Location.Point; x, y = mt(p.X) - self.ox, mt(p.Y) - self.oy; f = d.FacingOrientation
            pw = d.Symbol.get_Parameter(DB.BuiltInParameter.DOOR_WIDTH); wdt = mt(pw.AsDouble()) if pw else 0.9
            if abs(f.X) > 0.5:
                self.door_rects.append((min(x, x + f.X * (wdt + 0.1)), y - wdt / 2 - 0.05, max(x, x + f.X * (wdt + 0.1)), y + wdt / 2 + 0.05))
                self.door_rects.append((min(x, x - f.X * 0.6), y - wdt / 2 - 0.05, max(x, x - f.X * 0.6), y + wdt / 2 + 0.05))      # acceso al otro lado
            else:
                self.door_rects.append((x - wdt / 2 - 0.05, min(y, y + f.Y * (wdt + 0.1)), x + wdt / 2 + 0.05, max(y, y + f.Y * (wdt + 0.1))))
                self.door_rects.append((x - wdt / 2 - 0.05, min(y, y - f.Y * 0.6), x + wdt / 2 + 0.05, max(y, y - f.Y * 0.6)))

    # ---------- amueblado
    def inner(self, r):
        def ins(o, c, lo, hi, side):
            if (o == "v" and c in (0.0, self.W)) or (o == "h" and c in (0.0, self.H)): return EXT_T + CLR
            mid = (lo + hi) / 2.0
            other = self.room_at(c + (-0.05 if side in "WS" else 0.05), mid) if o == "v" else self.room_at(mid, c + (-0.05 if side == "S" else 0.05))
            if other is not None and other["zone"] in ("ext", "void"): return EXT_T + CLR
            return INT_T + CLR
        return (r["x0"] + ins("v", r["x0"], r["y0"], r["y1"], "W"), r["y0"] + ins("h", r["y0"], r["x0"], r["x1"], "S"),
                r["x1"] - ins("v", r["x1"], r["y0"], r["y1"], "E"), r["y1"] - ins("h", r["y1"], r["x0"], r["x1"], "N"))
    def inner_union(self, r):
        """Caras interiores de TODAS las piezas de la estancia; en las aristas que separan dos piezas de la misma estancia no hay muro y no se descuenta."""
        out = []
        for q in [p for p in self.rooms if p["name"] == r["name"]]:
            ix0, iy0, ix1, iy1 = self.inner(q)
            mx, my = (q["x0"] + q["x1"]) / 2.0, (q["y0"] + q["y1"]) / 2.0
            def same(x, y):
                o = self.room_at(x, y); return o is not None and o["name"] == r["name"]
            if same(q["x0"] - 0.05, my): ix0 = q["x0"]
            if same(q["x1"] + 0.05, my): ix1 = q["x1"]
            if same(mx, q["y0"] - 0.05): iy0 = q["y0"]
            if same(mx, q["y1"] + 0.05): iy1 = q["y1"]
            out.append((ix0, iy0, ix1, iy1))
        return out
    def room_doors(self, r):
        res = []; ex, ey = self.spec["entry"]
        segs = [tuple(d) for d in self.spec["doors"]]
        if ey == 0: segs.append((ex - 0.45, 0.0, ex + 0.45, 0.0))
        if ex == 0: segs.append((0.0, ey - 0.45, 0.0, ey + 0.45))
        for x1, y1, x2, y2 in segs:
            if abs(x1 - x2) < 1e-6 and r["y0"] - 1e-6 <= min(y1, y2) and max(y1, y2) <= r["y1"] + 1e-6:
                if abs(x1 - r["x0"]) < 1e-6: res.append(("W", min(y1, y2), max(y1, y2)))
                if abs(x1 - r["x1"]) < 1e-6: res.append(("E", min(y1, y2), max(y1, y2)))
            if abs(y1 - y2) < 1e-6 and r["x0"] - 1e-6 <= min(x1, x2) and max(x1, x2) <= r["x1"] + 1e-6:
                if abs(y1 - r["y0"]) < 1e-6: res.append(("S", min(x1, x2), max(x1, x2)))
                if abs(y1 - r["y1"]) < 1e-6: res.append(("N", min(x1, x2), max(x1, x2)))
        return res
    def has_wall(self, r, side):
        o, c, lo, hi = {"W": ("v", r["x0"], r["y0"], r["y1"]), "E": ("v", r["x1"], r["y0"], r["y1"]), "S": ("h", r["y0"], r["x0"], r["x1"]), "N": ("h", r["y1"], r["x0"], r["x1"])}[side]
        if o == "h" and c == 0.0 and any(p["x0"] - 1e-6 <= (lo + hi) / 2.0 <= p["x1"] + 1e-6 for p in self.porches): return False
        return self.wall_at(o, c, (lo + hi) / 2.0) is not None
    def wall_cover(self, o, c, lo, hi):
        pts = sorted(set([lo, hi] + [w[k] for w in self.walls if w["o"] == o and abs(w["c"] - c) < 1e-3 for k in ("lo", "hi") if lo < w[k] < hi]))
        cov = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            if self.wall_at(o, c, (a + b) / 2.0): cov += b - a
        return cov / max(hi - lo, 1e-6)
    def is_exterior(self, r, side):
        o, c, lo, hi = {"W": ("v", r["x0"], r["y0"], r["y1"]), "E": ("v", r["x1"], r["y0"], r["y1"]), "S": ("h", r["y0"], r["x0"], r["x1"]), "N": ("h", r["y1"], r["x0"], r["x1"])}[side]
        if (o == "v" and c in (0.0, self.W)) or (o == "h" and c in (0.0, self.H)): return not (o == "h" and c == 0.0 and any(p["x0"] - 1e-6 <= (lo + hi) / 2.0 <= p["x1"] + 1e-6 for p in self.porches))
        mid = (lo + hi) / 2.0
        other = self.room_at(c + (-0.05 if side in "WS" else 0.05), mid) if o == "v" else self.room_at(mid, c + (-0.05 if side == "S" else 0.05))
        return other is not None and other["zone"] in ("ext", "void")
    def bed_plan(self, r):
        """Decide muro del cabecero y posicion de la cama antes de repartir ventanas. Devuelve (score, side, center)."""
        OPP = {"W": "E", "E": "W", "S": "N", "N": "S"}
        ix0, iy0, ix1, iy1 = self.inner(r); doors = self.room_doors(r)
        ext = [sd for sd in "WESN" if self.is_exterior(r, sd)]
        best = None; need = 1.4 + 2 * 0.46
        for side in "WESN":
            L = (iy1 - iy0) if side in "WE" else (ix1 - ix0)
            if L < 2.4 or not self.has_wall(r, side): continue
            span = (iy0, iy1) if side in "WE" else (ix0, ix1)
            free = [span]
            blocks = [(lo, hi) for sd, lo, hi in doors if sd == side]
            # zonas de acceso de TODAS las puertas de la estancia (incluidas las de rincones/nichos) que invaden la franja de la cama:
            # 1.91 m desde el cabecero. Misma zona inflada (0.3) que usa el control de calidad, asi el plan y la QA coinciden.
            wallc = {"W": ix0, "E": ix1, "S": iy0, "N": iy1}[side]
            band = (wallc, wallc + 1.91) if side in "WS" else (wallc - 1.91, wallc)
            for q in self.door_zones_for(r):
                qd = (q[0], q[2]) if side in "WE" else (q[1], q[3])      # extension de la zona en la direccion de la profundidad
                qa = (q[1], q[3]) if side in "WE" else (q[0], q[2])      # extension a lo largo del muro del cabecero
                if min(qd[1], band[1]) - max(qd[0], band[0]) > 0.02: blocks.append(qa)
            for lo, hi in blocks:
                nf = []
                for a, b in free:
                    if hi + 0.05 <= a or lo - 0.05 >= b: nf.append((a, b))
                    else:
                        if lo - 0.05 - a > 0.3: nf.append((a, lo - 0.05))
                        if b - (hi + 0.05) > 0.3: nf.append((hi + 0.05, b))
                free = nf
            segs = [(a, b) for a, b in free if b - a >= need]; pen = 0.0
            if not segs:
                segs = [(a, b) for a, b in free if b - a >= 1.4 + 0.46 + 0.05]; pen = 0.6      # cabe la cama con una sola mesita
            if not segs: continue
            a, b = max(segs, key=lambda q: q[1] - q[0]); mid = (span[0] + span[1]) / 2.0
            half = need / 2.0 if not pen else 0.75
            center = min(max(mid, a + half), b - half)
            # PRIORIDAD 1 (usuario): la cama mira a una pared LISA sin ventana (ahi va la TV). Un muro de fachada enfrente vale casi nada
            # aunque la ventana se corra a la esquina; una puerta o el frente del closet enfrente tambien restan.
            # PRIORIDAD 2: el cabecero no tiene ventana detras; puede ir en fachada, porque esa fachada se deja sin ventana y la
            # ventana del dormitorio va a otro muro. PRIORIDAD 3: cabecero en muro interior.
            opp = OPP[side]
            oc = {"W": r["x0"], "E": r["x1"], "S": r["y0"], "N": r["y1"]}[opp]
            opp_open = any((abs(x1 - x2) < 1e-6 and abs(x1 - oc) < 1e-6 and opp in "WE" and min(y1, y2) < r["y1"] and max(y1, y2) > r["y0"]) or
                           (abs(y1 - y2) < 1e-6 and abs(y1 - oc) < 1e-6 and opp in "SN" and min(x1, x2) < r["x1"] and max(x1, x2) > r["x0"])
                           for x1, y1, x2, y2 in self.spec.get("open", []))
            if opp in ext: tv = 0.5
            elif any(d[0] == opp for d in doors): tv = 2.0
            elif opp_open: tv = 1.0
            else: tv = 3.0
            score = (1.0 if side not in ext else 0.0) + tv + (0.5 if not any(d[0] == side for d in doors) else 0.0) + L / 10.0 - pen
            if side in ext and len(ext) == 1: score -= 1.0     # unica fachada: la ventana ira alta sobre el cabecero (peor que una ventana normal, mejor que cabecero en muro con puerta)
            if best is None or score > best[0]: best = (score, side, center)
        return best
    def has_window(self, r, side):
        return any(w["rect"] == (r["x0"], r["y0"], r["x1"], r["y1"]) and w["side"] == side for w in self.windows)
    def PL(self, x, y):
        """Punto para familias basadas en nivel: Revit toma la Z como desfase respecto al nivel, asi que va a 0 (P() lleva la cota absoluta,
        que es lo que necesitan muros, suelos, lineas y las familias alojadas en muro)."""
        return self.DB.XYZ(ft(x + self.ox), ft(y + self.oy), 0.0)
    def place(self, s, x, y):
        self.dirty = True
        return self.doc.Create.NewFamilyInstance(self.PL(x, y), s, self.lvl1, self.ST)
    def rot_to(self, i, fx, fy):
        self.regen(); f = i.FacingOrientation; a = math.atan2(fy, fx) - math.atan2(f.Y, f.X)
        if abs(a) > 1e-3:
            b = i.get_BoundingBox(None); c = (b.Min + b.Max) / 2
            self.DB.ElementTransformUtils.RotateElement(self.doc, i.Id, self.DB.Line.CreateBound(self.DB.XYZ(c.X, c.Y, 0), self.DB.XYZ(c.X, c.Y, 1)), a)
            self.dirty = True
    def fit(self, i, xmin=None, xmax=None, ymin=None, ymax=None, cx=None, cy=None):
        b = self.bbox(i); dx = dy = 0.0
        if xmin is not None: dx = xmin - b[0]
        if xmax is not None: dx = xmax - b[2]
        if cx is not None: dx = cx - (b[0] + b[2]) / 2.0
        if ymin is not None: dy = ymin - b[1]
        if ymax is not None: dy = ymax - b[3]
        if cy is not None: dy = cy - (b[1] + b[3]) / 2.0
        if abs(dx) > 1e-4 or abs(dy) > 1e-4:
            self.DB.ElementTransformUtils.MoveElement(self.doc, i.Id, self.DB.XYZ(ft(dx), ft(dy), 0)); self.dirty = True
        return (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)
    def overlaps(self, b, rects):
        return any(b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in rects)
    # Sentido del frente respecto al muro de apoyo: +1 = FacingOrientation apunta HACIA el muro (respaldo/cisterna/panel al muro),
    # -1 = FacingOrientation apunta hacia la habitacion (cubeta del lavabo, rociador de la ducha).
    ORIENT = {"Fregadero de ba": -1, "Shower": -1, "ADA": 1, "Bosch FSR": 1, "Bosch Refrig": 1, "Encimera": 1, "T70": 1, "Bed_": 1, "Night_": 0, "Mesa": 0, "Table": 0,
              "ADBK_FURN": -1, "TV - Ecran": -1, "34": 0, "Washer": -1, "Cubeta": 0}
    def shower_head_vector(self, inst):
        """Vector en planta desde la base de la columna (puntos bajos, pegados al muro) hasta el rociador (puntos altos: el brazo y el
        disco estan en el 15 % superior de la pieza). Independiente de FacingOrientation, que en esta familia apunta al reves del rociador."""
        DB = self.DB; pts = []
        def walk(ge):
            for o in ge:
                if isinstance(o, DB.GeometryInstance): walk(o.GetInstanceGeometry())
                elif isinstance(o, DB.Solid) and o.Volume > 1e-9:
                    for e in o.Edges:
                        for p in e.Tessellate(): pts.append(p)
        walk(inst.get_Geometry(DB.Options()))
        if len(pts) < 10: return None
        zmin = min(p.Z for p in pts); zmax = max(p.Z for p in pts)
        top = [p for p in pts if p.Z > zmin + 0.85 * (zmax - zmin)]; low = [p for p in pts if p.Z < zmin + 0.5 * (zmax - zmin)]
        if not top or not low: return None
        tx, ty = sum(p.X for p in top) / len(top), sum(p.Y for p in top) / len(top)
        lx, ly = sum(p.X for p in low) / len(low), sum(p.Y for p in low) / len(low)
        return (tx - lx, ty - ly)
    def orient_check(self, inst, wall):
        """Garantiza que la familia no queda al reves respecto al muro 'wall' (W/E/S/N). Gira 180 si hace falta."""
        fam = inst.Symbol.FamilyName; sgn = 0
        if fam.startswith("Shower"):
            # geometria: el rociador (arco mayor) debe apuntar hacia la habitacion, es decir, en sentido contrario a la normal saliente del muro
            n = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[wall]
            hv = self.shower_head_vector(inst)
            if hv is not None and (hv[0] * n[0] + hv[1] * n[1]) > 0.02:
                self.regen(); b = inst.get_BoundingBox(None); c = (b.Min + b.Max) / 2
                self.DB.ElementTransformUtils.RotateElement(self.doc, inst.Id, self.DB.Line.CreateBound(self.DB.XYZ(c.X, c.Y, 0), self.DB.XYZ(c.X, c.Y, 1)), math.pi)
                self.dirty = True; self.out("  ORIENTACION corregida: ducha (rociador hacia el plato) en muro", wall)
            return
        for k, v in self.ORIENT.items():
            if fam.startswith(k): sgn = v; break
        if not sgn: return
        n = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[wall]
        self.regen(); f = inst.FacingOrientation
        if (f.X * n[0] + f.Y * n[1]) * sgn < 0.5:
            b = inst.get_BoundingBox(None); c = (b.Min + b.Max) / 2
            self.DB.ElementTransformUtils.RotateElement(self.doc, inst.Id, self.DB.Line.CreateBound(self.DB.XYZ(c.X, c.Y, 0), self.DB.XYZ(c.X, c.Y, 1)), math.pi)
            self.dirty = True; self.out("  ORIENTACION corregida:", fam[:18], "en muro", wall)
    def side_fit(self, inst, side, ix, along):
        ix0, iy0, ix1, iy1 = ix
        self.orient_check(inst, side)
        if side == "W": return self.fit(inst, xmin=ix0, cy=along)
        if side == "E": return self.fit(inst, xmax=ix1, cy=along)
        if side == "S": return self.fit(inst, ymin=iy0, cx=along)
        return self.fit(inst, ymax=iy1, cx=along)

    def furnish(self):
        placed = []; seen = set()
        # un solo comedor por vivienda: si hay una pieza 'Comedor' propia, las salas y cocinas con sufijo -Comedor no reciben mesa
        dining_names = [q["name"] for q in self.rooms if u"Comedor" in q["name"] and u"Cocina" not in q["name"]]
        units = self.spec.get("units") or [""]
        self.dining_owners = set()
        for u in units:
            cand = [n for n in dining_names if (n.endswith(" " + u) if u else True)]
            for pref in (u"Comedor", u"Sala"):
                c = [n for n in cand if n.startswith(pref)]
                if c: self.dining_owners.add(c[0]); break
        self.dining_owner = next(iter(self.dining_owners)) if self.dining_owners else None
        for r in self.rooms:
            n = r["name"]
            big = max([q for q in self.rooms if q["name"] == n], key=lambda q: (q["x1"] - q["x0"]) * (q["y1"] - q["y0"]))
            if r is not big or n in seen: continue
            seen.add(n)
            try:
                if n.startswith(u"Ba\u00f1o") or n.startswith(u"Medio"): self.do_bath(r, placed)
                elif u"Cocina" in n: self.do_kitchen(r, placed)
                elif n.startswith(u"Dormitorio"): self.do_bed(r, placed)
                elif n.startswith((u"Sala", u"Family", u"Estar")): self.do_living(r, placed)
                elif n.startswith(u"Comedor") and n in getattr(self, "dining_owners", set()): self.do_dining(r, placed)
                elif n.startswith(u"Cl\u00f3set"): self.do_closet(r, placed)
                elif n.startswith(u"Vestidor"): self.do_vestidor(r, placed)
                elif n.startswith(u"Lavadero"): self.do_laundry(r, placed)
                elif r["zone"] == "ext": self.do_exterior(r, placed)
            except Exception as e:
                import traceback; self.out("ERROR en", n, str(e), traceback.format_exc()[-500:])
        try: self.retag(placed)
        except Exception as e: self.out("retag fallo", str(e))
        # QA: nada del dormitorio dentro de la zona de acceso de una puerta (barrido + 0.3 m)
        DB = self.DB
        for cat in (DB.BuiltInCategory.OST_Furniture, DB.BuiltInCategory.OST_FurnitureSystems, DB.BuiltInCategory.OST_Casework):
            for i in DB.FilteredElementCollector(self.doc).OfCategory(cat).WhereElementIsNotElementType().ToElements():
                if not self.in_region(i): continue
                fam = i.Symbol.FamilyName
                b = self.bbox(i); rq = self.room_at((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)
                if rq is None: continue
                if fam.startswith(("Bed_", "Night_")) and self.overlaps(b, self.door_zones_for(rq)):
                    self.out("ERROR QA: %s invade la zona de acceso de una puerta %s" % (fam[:10], self.fmt(b)))
                if fam.startswith(("ADBK_FURN_Wardrobe", "3d_flower")): continue      # armarios van dentro del hueco; macetas en esquinas
                if self.overlaps(b, self.open_strips(rq)):
                    self.out("ERROR QA: %s en el paso de un vano abierto (entrada/corredera) en %s %s" % (fam[:24], rq["name"], self.fmt(b)))

    def retag(self, placed):
        """Mueve cada etiqueta a un punto libre de la estancia: sin pisar mobiliario, aparatos ni barridos de puerta."""
        DB, doc = self.DB, self.doc
        scale = self.plan.Scale; ch = 0.0025 * scale      # altura de linea en metros (texto 2.5 mm)
        blockers = list(placed) + list(self.door_rects)
        for tag in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_RoomTags).WhereElementIsNotElementType().ToElements():
            if not self.in_region(tag) or tag.Room is None: continue
            name = tag.Room.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString()
            rects = [q for q in self.rooms if q["name"] == name]
            if not rects: continue
            r = max(rects, key=lambda q: (q["x1"] - q["x0"]) * (q["y1"] - q["y0"]))
            ix0, iy0, ix1, iy1 = self.inner(r)
            tw = max(len(name), 7) * ch * 0.55; th = 3 * ch * 1.3
            cx0, cy0 = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0
            best = None
            for dy in (0, -0.5, 0.5, -1.0, 1.0, -1.5, 1.5, -2.0, 2.0):
                for dx in (0, -0.5, 0.5, -1.0, 1.0, -1.5, 1.5, -2.0, 2.0, -2.5, 2.5):
                    cx, cy = cx0 + dx, cy0 + dy
                    b = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
                    inside = b[0] >= ix0 - 0.3 and b[2] <= ix1 + 0.3 and b[1] >= iy0 and b[3] <= iy1
                    hits = sum(1 for q in blockers if b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3])
                    score = hits * 10 + (0 if inside else 3) + abs(dx) * 0.3 + abs(dy) * 0.3
                    if best is None or score < best[0]: best = (score, cx, cy, b)
            if best:
                p = tag.Location.Point
                DB.ElementTransformUtils.MoveElement(doc, tag.Id, DB.XYZ(ft(best[1] + self.ox) - p.X, ft(best[2] + self.oy) - p.Y, 0))
                blockers.append(best[3])
        self.dirty = True

    def do_bath(self, r, placed):
        """Marco canonico: puerta en v=0, U a lo largo del muro de la puerta, V hacia el fondo. Orden desde la puerta: lavabo, inodoro, ducha."""
        DB, doc = self.DB, self.doc
        ix = self.inner(r); ix0, iy0, ix1, iy1 = ix
        doors = self.room_doors(r); side = doors[0][0] if doors else "S"
        if side == "S": O, U, V = (ix0, iy0), (1, 0), (0, 1); w, h = ix1 - ix0, iy1 - iy0
        elif side == "N": O, U, V = (ix1, iy1), (-1, 0), (0, -1); w, h = ix1 - ix0, iy1 - iy0
        elif side == "W": O, U, V = (ix0, iy1), (0, -1), (1, 0); w, h = iy1 - iy0, ix1 - ix0
        else: O, U, V = (ix1, iy0), (0, 1), (-1, 0); w, h = iy1 - iy0, ix1 - ix0
        def Wd(u, v): return (O[0] + u * U[0] + v * V[0], O[1] + u * U[1] + v * V[1])
        def VEC(a, b): return (a * U[0] + b * V[0], a * U[1] + b * V[1])
        def SIDE(vec): return {(1, 0): "E", (-1, 0): "W", (0, 1): "N", (0, -1): "S"}[(int(round(vec[0])), int(round(vec[1])))]
        def box(u0, v0, u1, v1):
            xs = [Wd(u0, v0)[0], Wd(u1, v1)[0]]; ys = [Wd(u0, v0)[1], Wd(u1, v1)[1]]
            return (min(xs), min(ys), max(xs), max(ys))
        def along(p, sd): return p[0] if sd in "SN" else p[1]
        def tray(u0, v0, u1, v1, glass):
            # plato de ducha REAL (familia Cubeta de ducha) con las medidas exactas del hueco: de muro a muro
            bw = box(u0, v0, u1, v1); Lx, Ly = bw[2] - bw[0], bw[3] - bw[1]
            cx_, cy_ = (bw[0] + bw[2]) / 2.0, (bw[1] + bw[3]) / 2.0
            cub = self.place(self.sized_type("Cubeta de ducha - Desag", "1200 x 800 mm", {"Anchura": max(Lx, Ly), "Profundidad": min(Lx, Ly)}, "MCP plato"), cx_, cy_)
            if Ly > Lx + 1e-3:
                DB.ElementTransformUtils.RotateElement(doc, cub.Id, DB.Line.CreateBound(self.P(cx_, cy_, 0), self.P(cx_, cy_, 1)), math.pi / 2); self.dirty = True
            self.fit(cub, cx=cx_, cy=cy_)
            ct = [x for x in DB.FilteredElementCollector(doc).OfClass(DB.WallType).ToElements() if x.Kind == DB.WallKind.Curtain and x.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "Muro cortina - simple"][0]
            for a, b in glass:
                cw = DB.Wall.Create(doc, self.line(Wd(*a), Wd(*b)), ct.Id, self.lvl1.Id, ft(2.0), ft(0.06), False, False)
                cw.get_Parameter(DB.BuiltInParameter.WALL_ATTR_ROOM_BOUNDING).Set(0)
            self.dirty = True
            tb = box(u0, v0, u1, v1); placed.append(tb); bath_items.append(tb); self.out("  plato %.2f x %.2f" % (u1 - u0, v1 - v0), self.fmt(tb))
            # columna de ducha: en el LADO CORTO del plato (muro real, no mampara), centrada en ese lado, con las llaves
            # pegadas al muro y el rociador saliendo a lo largo del lado largo (donde se para la persona). Si los dos lados
            # cortos son muro, se prefiere el que continua el muro de aparatos (mismo bajante) y, si no, el mas lejano a la puerta.
            gl_sides = set()
            for (a, b) in glass:
                if abs(a[0] - b[0]) < 1e-6: gl_sides.add("u0" if abs(a[0] - u0) < 1e-6 else "u1")
                else: gl_sides.add("v0" if abs(a[1] - v0) < 1e-6 else "v1")
            real = {"u0": abs(u0) < 1e-6, "u1": abs(u1 - w) < 1e-6, "v0": abs(v0) < 1e-6, "v1": abs(v1 - h) < 1e-6}
            du, dv = u1 - u0, v1 - v0
            short = ["v0", "v1"] if du < dv else ["u0", "u1"]           # lados cuya longitud es la menor
            cands = [k for k in short if real[k] and k not in gl_sides]
            if not cands: cands = [k for k in ("u0", "u1", "v0", "v1") if real[k] and k not in gl_sides] or ["v1"]
            pref = {"u0": "u0" if abs(su) < 1e-6 else None, "u1": "u1" if abs(su - w) < 1e-6 else None}
            mount = next((k for k in cands if pref.get(k) == k), None) or ("v1" if "v1" in cands else cands[0])
            if mount in ("v0", "v1"):
                cu = Wd((u0 + u1) / 2.0, v1 - 0.28 if mount == "v1" else v0 + 0.28)
                vec = VEC(0, -1) if mount == "v1" else VEC(0, 1); wall_side = SIDE(VEC(0, 1)) if mount == "v1" else SIDE(VEC(0, -1))
            else:
                cu = Wd(u0 + 0.28 if mount == "u0" else u1 - 0.28, (v0 + v1) / 2.0)
                vec = VEC(1, 0) if mount == "u0" else VEC(-1, 0); wall_side = SIDE(VEC(-1, 0)) if mount == "u0" else SIDE(VEC(1, 0))
            sh = self.place(self.fam("Shower"), *cu); self.rot_to(sh, *vec)
            self.side_fit(sh, wall_side, ix, along(cu, wall_side))
            self.out("  ducha (lado corto %.2f, muro %s)" % (min(du, dv), wall_side), self.fmt(self.side_fit(sh, wall_side, ix, along(cu, wall_side))))
        if doors:
            dm = (doors[0][1] + doors[0][2]) / 2.0
            ud = {"S": dm - r["x0"], "N": r["x1"] - dm, "W": r["y1"] - dm, "E": dm - r["y0"]}[side]
        else: ud = w / 2.0
        lav = self.fam("Fregadero de ba"); wc = self.fam("ADA"); far = SIDE(V)
        right = ud <= w / 2.0                       # puerta a la izquierda -> aparatos en el muro derecho (lejos de la hoja)
        su = w if right else 0.0; sv = VEC(1 if right else -1, 0); sside = SIDE(sv)     # muro de aparatos
        ou = 0.0 if right else w; ov = VEC(-1 if right else 1, 0); oside = SIDE(ov)     # muro opuesto
        bath_items = []
        def settle(inst, sd, p, label):
            b = self.side_fit(inst, sd, ix, along(p, sd))
            for k in range(5):
                if not self.overlaps(b, bath_items + self.door_rects): break
                if k == 0: self.out("  ajuste:", label, "desplazado por solape")
                step = 0.15 * (k + 1)
                b = self.side_fit(inst, sd, ix, along(p, sd) + step) if k % 2 == 0 else self.side_fit(inst, sd, ix, along(p, sd) - step)
            if self.overlaps(b, bath_items + self.door_rects) or b[0] < ix0 - 0.02 or b[2] > ix1 + 0.02 or b[1] < iy0 - 0.02 or b[3] > iy1 + 0.02:
                self.doc.Delete(inst.Id); self.dirty = True; self.out("  AVISO bano insuficiente: no cabe", label); return None
            bath_items.append(b); placed.append(b); self.out("  " + label, self.fmt(b)); return b
        def put_lav(u, v, vec, sd):
            p = Wd(u, v); l = self.place(lav, *p); self.rot_to(l, *vec); return settle(l, sd, p, "lavabo")
        def put_wc(u, v, vec, sd):
            p = Wd(u, v); t = self.place(wc, *p); self.rot_to(t, *vec); return settle(t, sd, p, "inodoro")
        def far_v(b):
            # extremo de una caja (mundo) medido en el eje V del marco canonico
            pts = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])]
            return max((px - O[0]) * V[0] + (py - O[1]) * V[1] for px, py in pts)
        def far_u(b):
            pts = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])]
            return [(px - O[0]) * U[0] + (py - O[1]) * U[1] for px, py in pts]
        # Disposicion LINEAL (Neufert / NKBA): los tres aparatos en un solo muro de instalaciones, en el orden
        # lavabo -> inodoro -> ducha desde la puerta. Si la puerta esta en el lado corto la fila va por el muro lateral;
        # si esta en el lado largo, la fila va por el muro del fondo. Rincon y medio bano solo como reserva.
        self.out("Bano", r["name"], "puerta", side, "w %.2f h %.2f" % (w, h))
        # Holguras NKBA/Neufert: eje lavabo a 0.50 del muro, 0.76 entre ejes lavabo-inodoro, 0.38 del eje del inodoro a
        # cualquier obstaculo, y 0.35 libres junto al inodoro para papelera y portarrollos antes de la mampara.
        LAV, SEP, BIN = 0.50, 0.76, 0.35
        if r["name"].startswith(u"Medio"):
            lu = 0.36 if ud <= w / 2.0 else w - 0.36
            wu = max(0.38, w - 0.38) if ud <= w / 2.0 else min(w - 0.38, 0.38)
            put_lav(lu, h - 0.3, VEC(0, -1), far); put_wc(wu, h - 0.5, VEC(0, 1), far); return
        wc_end = LAV + SEP + 0.255                 # borde de la taza mas alejado de la puerta (a lo largo del muro)
        if w > h and w >= wc_end + BIN + 0.8 and h >= 1.4:
            # fila en el muro del fondo: lavabo junto al lado de la puerta, inodoro, papelera, ducha en el extremo opuesto
            left = ud <= w / 2.0
            bl = put_lav(LAV if left else w - LAV, h - 0.3, VEC(0, -1), far)
            lav_end = (max(far_u(bl)) if left else min(far_u(bl))) if bl else (LAV + 0.31 if left else w - LAV - 0.31)
            wc_c = max(LAV + SEP, lav_end + 0.47) if left else min(w - LAV - SEP, lav_end - 0.47)
            bw_ = put_wc(wc_c, h - 0.5, VEC(0, 1), far)
            wc_end = (max(far_u(bw_)) if left else min(far_u(bw_))) if bw_ else (wc_c + 0.26 if left else wc_c - 0.26)
            sw = (w - wc_end - BIN) if left else (wc_end - BIN)
            sw = max(0.8, min(1.0, sw))
            tu0, tu1 = (w - sw, w) if left else (0.0, sw)
            gu = tu0 if left else tu1
            if (left and tu0 < wc_end + 0.2) or (not left and tu1 > wc_end - 0.2): self.out("  AVISO bano justo: ducha a %.2f del inodoro" % abs((tu0 if left else tu1) - wc_end))
            tray(tu0, 0.0, tu1, h, [((gu, 0.0), (gu, h))])            # plato de muro a muro (toda la profundidad), mampara en el lado abierto
            return
        if h >= wc_end + BIN + 0.8 and w >= 1.3:
            # fila en el muro lateral opuesto a la bisagra: lavabo, inodoro, papelera, ducha al fondo (encadenados por caja real)
            bl = put_lav(su, LAV, ov, sside)
            lav_end = far_v(bl) if bl else LAV + 0.31
            bw_ = put_wc(su, max(LAV + SEP, lav_end + 0.47), sv, sside)
            wc_end2 = far_v(bw_) if bw_ else LAV + SEP + 0.26
            v0 = max(wc_end2 + BIN, h - 1.0)                     # ancho de ducha entre 0.8 y 1.0
            d = h - v0
            if d < 0.8: d = 0.8; v0 = h - d; self.out("  AVISO bano justo: papelera reducida a %.2f" % (v0 - wc_end2))
            tray(0.0, h - d, w, h, [((0.65 if not right else 0.0, h - d), (w - (0.0 if not right else 0.65), h - d))])   # plato de pared a pared, mampara con paso de 0.65
            return
        if w >= 1.35 and h >= 1.7:
            # reserva: ducha en el rincon del fondo del lado de la puerta, inodoro al fondo, lavabo junto a la puerta
            sd = max(0.8, min(1.0, h - 0.75))
            tray(0.0, h - sd, w, h, [((0.0, h - sd), (w - 0.65, h - sd)) if not right else ((0.65, h - sd), (w, h - sd))])
            put_lav(su, 0.42, ov, sside)
            put_wc(w - 0.38 if right else 0.38, h - sd - 0.55, VEC(0, 1), SIDE(VEC(0, -1)) if False else sside)
            return
        # medio bano (aseo): lavabo e inodoro en el muro del fondo, de frente a la puerta; el lavabo del lado de la puerta
        lu = 0.36 if ud <= w / 2.0 else w - 0.36
        wu = max(0.38, w - 0.38) if ud <= w / 2.0 else min(w - 0.38, 0.38)
        put_lav(lu, h - 0.3, VEC(0, -1), far)
        put_wc(wu, h - 0.5, VEC(0, 1), far)

    def covered_from(self, o, c, start, direction, maxlen):
        """longitud contigua de muro real desde 'start' en 'direction' (+1/-1) sobre la linea (o, c)"""
        L = 0.0
        while L < maxlen:
            t = start + direction * (L + 0.05)
            if not self.wall_at(o, c, t): break
            L += 0.1
        return min(L, maxlen)

    def l_short_end(self, inst, axis):
        """Extremo ('lo'|'hi') del eje dado en el que la encimera en L tiene la pata corta (mayor extension transversal)."""
        DB = self.DB; opt = DB.Options()
        pts = []
        for g in inst.get_Geometry(opt):
            geos = g.GetInstanceGeometry() if hasattr(g, "GetInstanceGeometry") else [g]
            for sd in geos:
                if isinstance(sd, DB.Solid) and sd.Volume > 0:
                    for e in sd.Edges:
                        for p in e.Tessellate(): pts.append((mt(p.X) - self.ox, mt(p.Y) - self.oy))
        if not pts: return "lo"
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        a = xs if axis == "x" else ys; b = ys if axis == "x" else xs
        lo, hi = min(a), max(a)
        near_lo = [b[i] for i in range(len(a)) if a[i] < lo + 0.15]; near_hi = [b[i] for i in range(len(a)) if a[i] > hi - 0.15]
        ext_lo = (max(near_lo) - min(near_lo)) if near_lo else 0; ext_hi = (max(near_hi) - min(near_hi)) if near_hi else 0
        return "lo" if ext_lo > ext_hi else "hi"

    def do_kitchen(self, r, placed):
        ix0, iy0, ix1, iy1 = self.inner(r)
        doors = self.room_doors(r)
        Lx, Ly = ix1 - ix0, iy1 - iy0
        def door_dist(x, y):
            d = 9.9
            for side, lo, hi in doors:
                px, py = {"W": (r["x0"], (lo + hi) / 2), "E": (r["x1"], (lo + hi) / 2), "S": ((lo + hi) / 2, r["y0"]), "N": ((lo + hi) / 2, r["y1"])}[side]
                d = min(d, math.hypot(px - x, py - y))
            return d
        cands = []
        for cx, cy, sx, sy in ((ix0, iy1, "W", "N"), (ix1, iy1, "E", "N"), (ix0, iy0, "W", "S"), (ix1, iy0, "E", "S")):
            ax = self.covered_from("h", r["y1"] if sy == "N" else r["y0"], r["x0"] if sx == "W" else r["x1"], 1 if sx == "W" else -1, Lx)
            ay = self.covered_from("v", r["x0"] if sx == "W" else r["x1"], r["y0"] if sy == "S" else r["y1"], 1 if sy == "S" else -1, Ly)
            for dside, lo, hi in doors:
                if dside == sy: ax = min(ax, (lo - r["x0"]) if sx == "W" else (r["x1"] - hi))
                if dside == sx: ay = min(ay, (lo - r["y0"]) if sy == "S" else (r["y1"] - hi))
                sw = hi - lo + 0.1
                if dside == sy and ((sx == "W" and lo - r["x0"] < 1.0) or (sx == "E" and r["x1"] - hi < 1.0)): ay = min(ay, Ly - sw)
                if dside == sx and ((sy == "S" and lo - r["y0"] < 1.0) or (sy == "N" and r["y1"] - hi < 1.0)): ax = min(ax, Lx - sw)
            # zonas de puerta (barrido + acceso 0.6) que caen sobre la banda de cada muro: la pata (y el fuego en su extremo) no pasan de ahi
            for q in self.door_rects:
                by = (r["y0"], r["y0"] + 0.8) if sy == "S" else (r["y1"] - 0.8, r["y1"])
                if q[1] < by[1] - 0.02 and q[3] > by[0] + 0.02 and q[0] < r["x1"] and q[2] > r["x0"]:
                    ax = min(ax, (q[0] - r["x0"]) if sx == "W" else (r["x1"] - q[2]))
                bx = (r["x0"], r["x0"] + 0.8) if sx == "W" else (r["x1"] - 0.8, r["x1"])
                if q[0] < bx[1] - 0.02 and q[2] > bx[0] + 0.02 and q[1] < r["y1"] and q[3] > r["y0"]:
                    ay = min(ay, (q[1] - r["y0"]) if sy == "S" else (r["y1"] - q[3]))
            ax -= 0.05; ay -= 0.05
            for orient, L1, L2 in (("A", ax, ay), ("B", ay, ax)):
                if L1 < 2.3 or L2 < 1.0: continue
                fits = L2 >= 2.25
                q1 = max(1.5, min(3.4, L1 - (1.05 if fits else 0.86))); q2 = (max(1.4, min(2.4, L2 - 0.95)) if fits else max(0.9, min(1.4, L2 - 0.10)))
                if q1 > L1 - 0.05 or q2 > L2 - 0.05: continue            # la encimera no puede pasar del muro real (vano abierto o puerta)
                back_w = sy if orient == "A" else sx; end_w = sx if orient == "A" else sy
                range_wall = end_w if fits else back_w
                ext_bonus = 4.0 if self.is_exterior(r, range_wall) else (1.5 if self.is_exterior(r, back_w) or self.is_exterior(r, end_w) else 0.0)
                score = door_dist(cx, cy) + (1.0 if sy == "N" else 0.0) + (2.0 if fits else 0.0) + min(L1, 3.4) * 0.3 + min(L2, 2.4) * 0.3 + (0.3 if orient == "A" else 0.0) + ext_bonus
                cands.append((score, cx, cy, sx, sy, orient, L1, L2, fits))
        if not cands: self.out("Cocina sin esquina de dos muros reales (L1 >= 2.3, L2 >= 1.0): replantear la cocina", r["name"]); return
        cands.sort(reverse=True); _, cx, cy, sx, sy, orient, L1, L2, fits = cands[0]
        self.out("  esquinas:", ", ".join("%s%s/%s %.1f (L %.2f/%.2f)" % (c_[3], c_[4], c_[5], c_[0], c_[6], c_[7]) for c_ in cands))
        if fits: p1 = max(1.6, min(3.4, L1 - 0.95 - 0.10)); p2 = max(1.4, min(2.4, L2 - 0.85 - 0.10))
        else: p1 = max(1.5, min(3.4, L1 - 0.76 - 0.10)); p2 = max(0.9, min(1.4, L2 - 0.10))     # pata minima 1.5 (fregadero 0.8 + preparacion 0.6): deja sitio al fuego en fachada
        back = sy if orient == "A" else sx          # muro de la pata larga
        endw = sx if orient == "A" else sy          # muro de la pata corta
        VEC = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}
        WALL = {"W": ("xmin", ix0), "E": ("xmax", ix1), "S": ("ymin", iy0), "N": ("ymax", iy1)}
        OPP = {"W": "E", "E": "W", "S": "N", "N": "S"}
        c = self.place(self.fam("Encimera"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        c.LookupParameter("Longitud - Pata 1").Set(ft(p1)); c.LookupParameter("Longitud - Pata  2").Set(ft(p2)); c.LookupParameter(u"Ubicaci\u00f3n de fregadero").Set(ft(min(1.4, p1 - 0.7)))
        self.dirty = True; self.rot_to(c, *VEC[back]); self.regen()
        axis = "x" if orient == "A" else "y"
        want = ("lo" if endw in "WS" else "hi")
        if self.l_short_end(c, axis) != want:
            c.flipHand(); self.dirty = True; self.regen()
            if self.l_short_end(c, axis) != want: self.out("  aviso: no se pudo orientar la pata corta hacia", endw)
        self.orient_check(c, back)
        kw = dict([WALL[sx], WALL[sy]]); bc = self.fit(c, **kw); placed.append(bc)
        self.out("Encimera esquina", sx + sy, "pata larga en", back, self.fmt(bc), "patas %.2f/%.2f" % (p1, p2), "" if fits else "| corta: fuego en la pata larga")
        blockers = list(self.door_rects) + placed
        def ok(b):
            tol = 0.03
            bt = (b[0] + tol, b[1] + tol, b[2] - tol, b[3] - tol)
            return b[0] >= ix0 - 0.01 and b[2] <= ix1 + 0.01 and b[1] >= iy0 - 0.01 and b[3] <= iy1 + 0.01 and not self.overlaps(bt, blockers)
        SIDE_OF = {(-1, 0): "W", (1, 0): "E", (0, -1): "S", (0, 1): "N"}
        def backed(b, side):
            """el lado del aparato pegado al muro 'side' tiene muro REAL en toda su longitud (nunca delante de un vano abierto)"""
            if side in "WE":
                cc = r["x0"] if side == "W" else r["x1"]
                return all(self.wall_at("v", cc, b[1] + (b[3] - b[1]) * t) is not None for t in (0.1, 0.5, 0.9))
            cc = r["y0"] if side == "S" else r["y1"]
            return all(self.wall_at("h", cc, b[0] + (b[2] - b[0]) * t) is not None for t in (0.1, 0.5, 0.9))
        def touches_open(b):
            """la caja pisa (o queda a menos de 0.1 de) un vano abierto de la spec: un aparato no se planta en medio de un paso"""
            for x1, y1, x2, y2 in self.spec.get("open", []):
                if abs(x1 - x2) < 1e-6:
                    if b[0] - 0.1 < x1 < b[2] + 0.1 and min(y1, y2) < b[3] and max(y1, y2) > b[1]: return True
                elif b[1] - 0.1 < y1 < b[3] + 0.1 and min(x1, x2) < b[2] and max(x1, x2) > b[0]: return True
            return False
        def try_put(inst, spots):
            for label, vec, kwp in spots:
                self.rot_to(inst, *vec); self.orient_check(inst, SIDE_OF[vec]); b = self.fit(inst, **kwp)
                if ok(b) and backed(b, SIDE_OF[vec]) and not touches_open(b): placed.append(b); blockers.append(b); return label, b
            return None, None
        def beyond(b, wall, gap=0.0):
            """clave para colocar un elemento pegado al muro 'wall' justo despues de la caja b, alejandose de la esquina"""
            if wall in "NS": return ("xmin", b[2] + gap) if sx == "W" else ("xmax", b[0] - gap)
            return ("ymin", b[3] + gap) if sy == "S" else ("ymax", b[1] - gap)
        rg = self.place(self.fam("Bosch FSR"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        spots = []
        s_corta = ("pata corta", VEC[endw], dict([WALL[endw], beyond(bc, endw)])); s_larga = ("pata larga", VEC[back], dict([WALL[back], beyond(bc, back)]))
        if self.is_exterior(r, endw) and not self.is_exterior(r, back): spots = [s_corta, s_larga]
        elif self.is_exterior(r, back) and not self.is_exterior(r, endw): spots = [s_larga, s_corta]
        else: spots = [s_corta, s_larga] if fits else [s_larga, s_corta]
        lab, br = try_put(rg, spots)
        if lab and not self.is_exterior(r, endw if lab == "pata corta" else back): self.out("  AVISO: fuego en muro interior (campana sin salida directa)")
        if not lab:
            # acortar la pata corta para que el fuego quepa en su extremo (cocinas poco profundas con puerta en el frente)
            p2b = max(0.9, L2 - 0.76 - 0.10)
            if p2b < p2 - 0.05:
                c.LookupParameter("Longitud - Pata  2").Set(ft(p2b)); self.dirty = True; self.regen()
                old_bc = bc; bc = self.fit(c, **kw); p2 = p2b
                placed[:] = [q for q in placed if q != old_bc] + [bc]
                blockers[:] = list(self.door_rects) + placed
                spots = [("pata corta", VEC[endw], dict([WALL[endw], beyond(bc, endw)]))]
                lab, br = try_put(rg, spots)
                self.out("  pata corta acortada a %.2f" % p2b)
        if lab: self.out("Fuego", lab, self.fmt(br))
        else: self.doc.Delete(rg.Id); self.dirty = True; self.out("  aviso: fuego sin sitio"); br = None
        fr = self.place(self.fam("Bosch Refrig"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        spots = []
        if br and lab == "pata larga": spots.append(("pata larga", VEC[back], dict([WALL[back], beyond(br, back, 0.05)])))
        else: spots.append(("pata larga", VEC[back], dict([WALL[back], beyond(bc, back, 0.05)])))
        if br and lab == "pata corta": spots.append(("pata corta", VEC[endw], dict([WALL[endw], beyond(br, endw, 0.05)])))
        spots.append(("muro opuesto", VEC[OPP[endw]], dict([WALL[OPP[endw]], WALL[back]])))
        spots.append(("fondo", VEC[OPP[back]], dict([WALL[OPP[back]], WALL[endw]])))
        spots.append(("fondo opuesto", VEC[OPP[back]], dict([WALL[OPP[back]], WALL[OPP[endw]]])))
        lab2, bf = try_put(fr, spots)
        if lab2: self.out("Nevera", lab2, self.fmt(bf))
        else: self.doc.Delete(fr.Id); self.dirty = True; self.out("  aviso: nevera sin sitio")
        if r["name"] == getattr(self, "dining_owner", None): self.do_dining(r, placed, avoid=list(placed))

    def door_zones_for(self, r, margin=0.3):
        """Zonas de puerta (barrido + acceso, infladas) SOLO de las puertas que tocan esta estancia: el barrido del vecino
        detras de un muro no cuenta (evita falsos choques de cama contra la puerta del dormitorio de al lado)."""
        rects = [q for q in self.rooms if q["name"] == r["name"]]
        out = []
        for q in self.door_rects:
            for rr in rects:
                ox0, oy0, ox1, oy1 = max(q[0], rr["x0"]), max(q[1], rr["y0"]), min(q[2], rr["x1"]), min(q[3], rr["y1"])
                if ox1 - ox0 > 0.12 and oy1 - oy0 > 0.12:
                    out.append((q[0] - margin, q[1] - margin, q[2] + margin, q[3] + margin)); break
        return out
    def open_strips(self, r, depth=0.9):
        """Franjas de paso de los VANOS ABIERTOS (correderas, aberturas sin puerta) que tocan la estancia: 0.9 de fondo a cada lado
        y 0.2 mas a cada extremo. Un vano es una entrada: nada de mobiliario delante (usuario: 'no permitir muebles asi en la entrada')."""
        out = []
        rects = [q for q in self.rooms if q["name"] == r["name"]]
        for x1, y1, x2, y2 in self.spec.get("open", []):
            # frente corredero de un closet o vestidor: no es una entrada (su holgura la resuelve el propio armario)
            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            sides = (self.room_at(mx - 0.05, my), self.room_at(mx + 0.05, my)) if abs(x1 - x2) < 1e-6 else (self.room_at(mx, my - 0.05), self.room_at(mx, my + 0.05))
            if any(q is not None and q["name"].startswith((u"Cl\u00f3set", u"Vestidor")) for q in sides): continue
            for rr in rects:
                if abs(x1 - x2) < 1e-6 and (abs(x1 - rr["x0"]) < 1e-6 or abs(x1 - rr["x1"]) < 1e-6) and min(y1, y2) < rr["y1"] - 1e-6 and max(y1, y2) > rr["y0"] + 1e-6:
                    out.append((x1 - depth, min(y1, y2) - 0.2, x1 + depth, max(y1, y2) + 0.2)); break
                if abs(y1 - y2) < 1e-6 and (abs(y1 - rr["y0"]) < 1e-6 or abs(y1 - rr["y1"]) < 1e-6) and min(x1, x2) < rr["x1"] - 1e-6 and max(x1, x2) > rr["x0"] + 1e-6:
                    out.append((min(x1, x2) - 0.2, y1 - depth, max(x1, x2) + 0.2, y1 + depth)); break
        return out
    def pass_zones(self, r):
        """Todo lo que es paso en una estancia: zonas de puerta (barrido + acceso) y franjas de los vanos abiertos."""
        return self.door_zones_for(r) + self.open_strips(r)
    def door_zones(self, margin=0.3):
        return [(q[0] - margin, q[1] - margin, q[2] + margin, q[3] + margin) for q in self.door_rects]
    def do_bed(self, r, placed):
        ix0, iy0, ix1, iy1 = self.inner(r)
        doors = self.room_doors(r); dsides = [d[0] for d in doors]
        cands = []
        for side in "WESN":
            if side in dsides or not self.has_wall(r, side): continue
            L = (iy1 - iy0) if side in "WE" else (ix1 - ix0)
            if L < 2.4: continue
            ext = (side in "WE" and (r["x0"] == 0 or r["x1"] == self.W)) or (side in "SN" and (r["y0"] == 0 or r["y1"] == self.H))
            opp = {"W": "E", "E": "W", "S": "N", "N": "S"}[side]
            axis = ((iy0 + iy1) / 2.0) if side in "WE" else ((ix0 + ix1) / 2.0)
            wins_opp = [w for w in self.windows if w["rect"] == (r["x0"], r["y0"], r["x1"], r["y1"]) and w["side"] == opp]
            if not wins_opp: tv = 3.0
            elif all(abs(w.get("pos", axis) - axis) >= 0.9 for w in wins_opp): tv = 1.5   # ventana en la esquina: TV cabe descentrada
            else: tv = 0.0
            # cabecero con ventana: casi descartado (-4); pared de TV enfrente ciega (+3)
            score = (-4 if self.has_window(r, side) else 2) + tv + (0 if ext else 1) + L / 10.0
            if opp in dsides: score -= 0.5   # puerta frente a la cama: aceptable pero peor
            cands.append((score, side))
        if not cands: self.out("Dormitorio sin muro para cabecero", r["name"]); return
        self.out("  cabecero candidatos", ", ".join("%s:%.1f" % (sd, sc) for sc, sd in sorted(cands, reverse=True)))
        cands.sort(reverse=True)
        plan = self.bed_plan(r)
        if plan: cands = [(99, plan[1])] + [c for c in cands if c[1] != plan[1]]
        cxm, cym = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0
        bd = self.place(self.fam("Bed_"), cxm, cym)
        for _, side in cands:
            fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[side]
            self.rot_to(bd, fx, fy)
            along_c = plan[2] if (plan and side == plan[1]) else (cym if side in "WE" else cxm)
            bb = self.side_fit(bd, side, (ix0, iy0, ix1, iy1), along_c)
            if not self.overlaps(bb, self.door_zones_for(r)): break
            self.out("  cabecero", side, "choca con puerta, probando otro muro")
        for q in self.door_zones_for(r):
            if side in "WE":
                near = (q[0] < ix0 + 1.2) if side == "W" else (q[2] > ix1 - 1.2)
                if not near or q[3] < iy0 or q[1] > iy1: continue
                # se corre la cama fuera de la zona de la puerta; basta con que quepa la mesita del lado de la puerta (la otra puede omitirse)
                if q[3] > bb[1] - 0.46 and (q[1] + q[3]) / 2 < (bb[1] + bb[3]) / 2 and q[3] + 0.46 + 1.4 + 0.05 <= iy1: bb = self.fit(bd, cy=q[3] + 0.46 + 0.7)
                elif q[1] < bb[3] + 0.46 and (q[1] + q[3]) / 2 >= (bb[1] + bb[3]) / 2 and q[1] - 0.46 - 1.4 - 0.05 >= iy0: bb = self.fit(bd, cy=q[1] - 0.46 - 0.7)
            else:
                near = (q[1] < iy0 + 1.2) if side == "S" else (q[3] > iy1 - 1.2)
                if not near or q[2] < ix0 or q[0] > ix1: continue
                if q[2] > bb[0] - 0.46 and (q[0] + q[2]) / 2 < (bb[0] + bb[2]) / 2 and q[2] + 0.46 + 1.4 + 0.05 <= ix1: bb = self.fit(bd, cx=q[2] + 0.46 + 0.7)
                elif q[0] < bb[2] + 0.46 and (q[0] + q[2]) / 2 >= (bb[0] + bb[2]) / 2 and q[0] - 0.46 - 1.4 - 0.05 >= ix0: bb = self.fit(bd, cx=q[0] - 0.46 - 0.7)
        placed.append(bb); self.out("Cama", r["name"], "cabecero", side, self.fmt(bb))
        for k in (0, 1):
            ns = self.place(self.fam("Night_"), cxm, cym)
            if side in "WE":
                kw = dict(xmin=ix0) if side == "W" else dict(xmax=ix1)
                if k == 0: kw["ymax"] = bb[1] - 0.05
                else: kw["ymin"] = bb[3] + 0.05
            else:
                kw = dict(ymin=iy0) if side == "S" else dict(ymax=iy1)
                if k == 0: kw["xmax"] = bb[0] - 0.05
                else: kw["xmin"] = bb[2] + 0.05
            nb = self.fit(ns, **kw)
            if nb[0] < ix0 - 0.01 or nb[2] > ix1 + 0.01 or nb[1] < iy0 - 0.01 or nb[3] > iy1 + 0.01 or self.overlaps(nb, self.door_zones_for(r)):
                self.doc.Delete(ns.Id); self.dirty = True; self.out("  mesita omitida (sin sitio)")
            else: placed.append(nb)

    def do_living(self, r, placed):
        ix0, iy0, ix1, iy1 = self.inner(r)
        doors = self.room_doors(r); dsides = [d[0] for d in doors]
        cands = []
        for side in "WESN":
            o, c, lo, hi = {"W": ("v", r["x0"], r["y0"], r["y1"]), "E": ("v", r["x1"], r["y0"], r["y1"]), "S": ("h", r["y0"], r["x0"], r["x1"]), "N": ("h", r["y1"], r["x0"], r["x1"])}[side]
            # tramo continuo de muro real mas largo en ese lado; las puertas de ese lado (con 0.6 de acceso) cortan el tramo
            dseg = [(max(lo, d[1] - 0.6), min(hi, d[2] + 0.6)) for d in doors if d[0] == side]
            pts = sorted(set([lo, hi] + [q[k] for q in self.walls if q["o"] == o and abs(q["c"] - c) < 1e-3 for k in ("lo", "hi") if lo < q[k] < hi]
                             + [v for seg in self.spec.get("open", []) for v in ((seg[1], seg[3]) if o == "v" else (seg[0], seg[2])) if lo < v < hi]
                             + [v for dl, dh in dseg for v in (dl, dh) if lo < v < hi]))
            best = None; cur = None
            for a, b in zip(pts[:-1], pts[1:]):
                m = (a + b) / 2.0
                if self.wall_at(o, c, m) and not any(dl <= m <= dh for dl, dh in dseg): cur = (cur[0], b) if cur else (a, b)
                else: cur = None
                if cur and (best is None or cur[1] - cur[0] > best[1] - best[0]): best = cur
            if best is None or best[1] - best[0] < 2.6 - 1e-6: continue     # tolerancia: 10.9 - 8.3 = 2.5999999
            ext = self.is_exterior(r, side)            # fachada o muro a balcon/galeria: el sofa da la espalda a la luz
            # muro de TV enfrente: real y sin ventana en el eje del sofa; con credenza (1.5) o al menos TV colgada (0.8)
            opp = {"W": "E", "E": "W", "S": "N", "N": "S"}[side]
            mid_span = (best[0] + best[1]) / 2.0
            anc = self.tv_anchor(r, opp, mid_span)
            if anc is not None: tv = 1.5 if abs(anc - mid_span) <= 0.6 else 0.8
            else:
                anc2 = self.tv_anchor(r, opp, mid_span, 0.6)
                tv = 0.0 if anc2 is None else (0.8 if abs(anc2 - mid_span) <= 0.6 else 0.4)
            cands.append(((1 if ext else 0) + tv + (best[1] - best[0]) / 10.0, side, best))
        if not cands: self.out("Sala sin muro para sofa"); return
        cands.sort(reverse=True); side = cands[0][1]; span = cands[0][2]
        fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[side]
        cxm, cym = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0
        along = (iy1 - iy0) if side in "WE" else (ix1 - ix0)
        has_dining = r["name"] in getattr(self, "dining_owners", set())
        depth = (ix1 - ix0) if side in "WE" else (iy1 - iy0)
        long_wall = along >= 5.0 or along >= depth + 1.0
        pos = (iy0 + along * 0.3 if side in "WE" else ix0 + along * 0.3) if (has_dining and long_wall) else (cym if side in "WE" else cxm)
        pos = min(max(pos, span[0] + 1.2), span[1] - 1.2)      # dentro del tramo de muro real
        # el sofa se alinea con el tramo ciego del muro opuesto donde ira la TV (si existe)
        opp = {"W": "E", "E": "W", "S": "N", "N": "S"}[side]
        anchor = self.tv_anchor(r, opp, pos)
        if anchor is None: anchor = self.tv_anchor(r, opp, pos, 0.6)          # al menos la TV colgada alineada con el sofa
        self._tv_anchor = anchor
        if anchor is not None:
            pos = min(max(anchor, span[0] + 1.2), span[1] - 1.2)
            self.out("  sofa alineado con el muro de TV (%s) en %.2f" % (opp, anchor))
        so = self.place(self.fam("T70"), cxm, cym); self.rot_to(so, fx, fy)
        bs = self.side_fit(so, side, (ix0, iy0, ix1, iy1), pos)
        # estancia profunda: el sofa no se pega a la fachada si la TV queda a mas de 3.5 m; flota dejando paso (>= 0.9) detras (manual sala_tv)
        opp_c = {"W": ix1, "E": ix0, "S": iy1, "N": iy0}[side]
        front = {"W": bs[2], "E": bs[0], "S": bs[3], "N": bs[1]}[side]
        dist = abs(opp_c - front) - 0.5                     # menos la credenza
        if dist > 3.5:
            mv = min(dist - 3.2, abs(opp_c - front))
            kwf = {"W": dict(xmin=bs[0] + mv), "E": dict(xmax=bs[2] - mv), "S": dict(ymin=bs[1] + mv), "N": dict(ymax=bs[3] - mv)}[side]
            bs = self.fit(so, **kwf); self.out("  sofa flotante: TV a %.1f m -> se adelanta %.2f (paso detras)" % (dist, mv))
        # el sofa nunca pisa una zona de paso: puertas (barrido + acceso) ni vanos abiertos (correderas al balcon/terraza, aberturas)
        pz = self.pass_zones(r)
        for _ in range(4):
            hit = [q for q in pz if bs[0] < q[2] and q[0] < bs[2] and bs[1] < q[3] and q[1] < bs[3]]
            if not hit: break
            q = hit[0]
            if side in "WE": bs = self.fit(so, cy=(bs[1] + bs[3]) / 2 + ((q[3] - bs[1] + 0.1) if (q[1] + q[3]) / 2 < (bs[1] + bs[3]) / 2 else -(bs[3] - q[1] + 0.1)))
            else: bs = self.fit(so, cx=(bs[0] + bs[2]) / 2 + ((q[2] - bs[0] + 0.1) if (q[0] + q[2]) / 2 < (bs[0] + bs[2]) / 2 else -(bs[2] - q[0] + 0.1)))
            self.out("  sofa corrido fuera de una zona de paso (puerta/vano)")
        if bs[0] < ix0 - 0.02 or bs[2] > ix1 + 0.02 or bs[1] < iy0 - 0.02 or bs[3] > iy1 + 0.02 or self.overlaps(bs, pz):
            self.out("AVISO sala: el sofa no cabe fuera de las zonas de paso en el muro %s; replantear sala" % side)
        placed.append(bs); self.out("Sofa", r["name"], "respaldo", side, self.fmt(bs))
        ct = self.place(self.fam("Table basse"), cxm, cym); gap = 0.45          # mesa de centro a 0.45 del sofa (manual 0.4-0.6): deja mas paso hacia la TV
        kw = {"W": dict(xmin=bs[2] + gap, cy=(bs[1] + bs[3]) / 2), "E": dict(xmax=bs[0] - gap, cy=(bs[1] + bs[3]) / 2), "S": dict(ymin=bs[3] + gap, cx=(bs[0] + bs[2]) / 2), "N": dict(ymax=bs[1] - gap, cx=(bs[0] + bs[2]) / 2)}[side]
        bt = self.fit(ct, **kw)
        if self.overlaps(bt, pz):
            for sh in (0.4, -0.4, 0.8, -0.8):
                kw2 = dict(kw)
                if side in "WE": kw2["cy"] = kw["cy"] + sh
                else: kw2["cx"] = kw["cx"] + sh
                bt = self.fit(ct, **kw2)
                if not self.overlaps(bt, pz) and not self.overlaps(bt, placed): break
        if self.overlaps(bt, pz) or self.overlaps(bt, placed): self.doc.Delete(ct.Id); self.dirty = True; self.out("  mesa de centro omitida: pisaria una zona de paso")
        else: placed.append(bt); self.out("Mesa centro", self.fmt(bt))
        try: self.do_tv(r, {"W": "E", "E": "W", "S": "N", "N": "S"}[side], bs, placed)
        except Exception as e: self.out("TV fallo", str(e))
        if has_dining:
            if long_wall:
                # comedor en el extremo del muro largo opuesto al sofa, centrado en el fondo que la estancia tenga ahi (incluye el brazo de la L)
                lo_, hi_ = (iy0, iy1) if side in "WE" else (ix0, ix1)
                q = (lo_ + 1.3) if pos > (lo_ + hi_) / 2.0 else (hi_ - 1.3)
                # el comedor se aleja del sofa: en el fondo opuesto de la estancia a esa altura (en una L, dentro del brazo),
                # dejando la banda central libre para pasar entre el grupo de estar y la mesa
                U = self.inner_union(r)
                if side in "WE":
                    hit = [u for u in U if u[1] - 1e-6 <= q <= u[3] + 1e-6]
                    far = (max(u[2] for u in hit) - 0.75) if side == "W" else (min(u[0] for u in hit) + 0.75)
                    at = (far, q)
                else:
                    hit = [u for u in U if u[0] - 1e-6 <= q <= u[2] + 1e-6]
                    far = (max(u[3] for u in hit) - 0.75) if side == "S" else (min(u[1] for u in hit) + 0.75)
                    at = (q, far)
            else:
                # comedor en el fondo opuesto al sofa
                at = {"W": (ix1 - 1.0, cym), "E": (ix0 + 1.0, cym), "S": (cxm, iy1 - 1.0), "N": (cxm, iy0 + 1.0)}[side]
            self.do_dining(r, placed, at=at)

    def do_dining(self, r, placed, avoid=None, at=None):
        ix0, iy0, ix1, iy1 = self.inner(r)
        cx, cy = at if at else ((ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        if r["name"].startswith(u"Comedor"):
            # comedor propio: mesa de 6 con sillas (1.60 x 0.80, caja 2.36 x 1.59) a lo largo del eje mayor de la pieza
            tb = self.place(self.fam("Mesa Comedor 6"), cx, cy)
            if (iy1 - iy0) > (ix1 - ix0):
                self.DB.ElementTransformUtils.RotateElement(self.doc, tb.Id, self.DB.Line.CreateBound(self.P(cx, cy, 0), self.P(cx, cy, 1)), math.pi / 2); self.dirty = True
        else: tb = self.place(self.fam("Mesa-Comedor"), cx, cy)
        b = self.fit(tb, cx=cx, cy=cy)
        blockers = list(self.door_rects) + (avoid or []) + placed
        for _ in range(6):
            hit = [q for q in blockers if b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3]]
            if not hit: break
            q = hit[0]; qx, qy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; bx, by = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if abs(bx - qx) >= abs(by - qy): b = self.fit(tb, cx=bx + (0.3 if bx >= qx else -0.3))
            else: b = self.fit(tb, cy=by + (0.3 if by >= qy else -0.3))
        hw, hh = (b[2] - b[0]) / 2.0, (b[3] - b[1]) / 2.0
        rects = self.inner_union(r)          # piezas de la estancia sin descontar muro en las aristas internas (una L cuenta entera)
        def inside(bb):
            pts = [(bb[0], bb[1]), (bb[2], bb[1]), (bb[0], bb[3]), (bb[2], bb[3]), ((bb[0] + bb[2]) / 2, bb[1]), ((bb[0] + bb[2]) / 2, bb[3]), (bb[0], (bb[1] + bb[3]) / 2), (bb[2], (bb[1] + bb[3]) / 2)]
            return all(any(q[0] - 1e-3 <= px <= q[2] + 1e-3 and q[1] - 1e-3 <= py <= q[3] + 1e-3 for q in rects) for px, py in pts)
        if not inside(b) or self.overlaps(b, blockers):
            # busqueda en rejilla (0.25 m) dentro de la UNION de piezas: sitio libre mas cercano al punto pedido, con 0.25 de holgura.
            # Solo cuentan los obstaculos que estan DENTRO de la estancia (un mueble al otro lado del tabique no molesta)
            blockers = [q for q in blockers if any(q[0] < u[2] + 0.02 and u[0] - 0.02 < q[2] and q[1] < u[3] + 0.02 and u[1] - 0.02 < q[3] for u in rects)]
            best = None
            X0, Y0, X1, Y1 = min(q[0] for q in rects), min(q[1] for q in rects), max(q[2] for q in rects), max(q[3] for q in rects)
            x = X0 + hw
            while x <= X1 - hw + 1e-6:
                y = Y0 + hh
                while y <= Y1 - hh + 1e-6:
                    core = (x - hw, y - hh, x + hw, y + hh)
                    bb = (core[0] - 0.25, core[1] - 0.25, core[2] + 0.25, core[3] + 0.25)
                    if inside(core) and not self.overlaps(bb, blockers):
                        d = math.hypot(x - cx, y - cy)
                        if best is None or d < best[0]: best = (d, x, y)
                    y += 0.25
                x += 0.25
            if best: b = self.fit(tb, cx=best[1], cy=best[2]); self.out("  mesa recolocada a sitio libre (%.2f m)" % best[0])
            else:
                b = self.fit(tb, cx=min(max(cx, ix0 + hw), ix1 - hw), cy=min(max(cy, iy0 + hh), iy1 - hh))
                self.out("  AVISO comedor sin sitio libre para la mesa: replantear sala-comedor")
        placed.append(b); self.out("Mesa comedor", r["name"], self.fmt(b))

    def tv_span_ok(self, r, wall, a, half=1.05):
        """Tramo [a-half, a+half] del muro 'wall' de la estancia: muro real completo y sin ventana en el tramo."""
        o, c, lo, hi = {"W": ("v", r["x0"], r["y0"], r["y1"]), "E": ("v", r["x1"], r["y0"], r["y1"]), "S": ("h", r["y0"], r["x0"], r["x1"]), "N": ("h", r["y1"], r["x0"], r["x1"])}[wall]
        if a - half < lo - 0.02 or a + half > hi + 0.02: return False
        for k in range(5):
            m = a - half + 0.15 + (2 * half - 0.30) * k / 4.0        # se muestrea el interior del tramo (los pilares recortan el muro en las esquinas)
            if self.wall_at(o, c, m) is None: return False
        wins = [w for w in self.windows if w["rect"] == (r["x0"], r["y0"], r["x1"], r["y1"]) and w["side"] == wall]
        if not all(abs(w["pos"] - a) > half + 0.7 for w in wins): return False
        # el mueble (0.55 de fondo) no puede pisar el barrido ni el acceso de ninguna puerta
        rect = {"W": (r["x0"], a - half, r["x0"] + 0.6, a + half), "E": (r["x1"] - 0.6, a - half, r["x1"], a + half),
                "S": (a - half, r["y0"], a + half, r["y0"] + 0.6), "N": (a - half, r["y1"] - 0.6, a + half, r["y1"])}[wall]
        return not self.overlaps(rect, self.door_rects)
    def tv_anchor(self, r, wall, pref, half=1.05):
        for k in range(0, 31):
            for d in ((0.0,) if k == 0 else (k * 0.1, -k * 0.1)):
                if self.tv_span_ok(r, wall, pref + d, half): return pref + d
        return None
    def room_span_center(self, r, axis, q):
        """Centro del tramo que ocupa la estancia (todas sus piezas) en el eje perpendicular, a la altura q del eje 'axis' ('x' o 'y')."""
        rects = [p for p in self.rooms if p["name"] == r["name"]]
        if axis == "x": hit = [p for p in rects if p["x0"] - 1e-6 <= q <= p["x1"] + 1e-6]; return (min(p["y0"] for p in hit) + max(p["y1"] for p in hit)) / 2.0 if hit else (r["y0"] + r["y1"]) / 2.0
        hit = [p for p in rects if p["y0"] - 1e-6 <= q <= p["y1"] + 1e-6]; return (min(p["x0"] for p in hit) + max(p["x1"] for p in hit)) / 2.0 if hit else (r["x0"] + r["x1"]) / 2.0

    def do_tv(self, r, wall, sofa_b, placed):
        """TV sobre credenza FRENTE al sofa, en muro real y ciego (sin ventana en el tramo), a 1.7-3.5 m."""
        ix0, iy0, ix1, iy1 = self.inner(r)
        o, c, lo, hi = {"W": ("v", r["x0"], r["y0"], r["y1"]), "E": ("v", r["x1"], r["y0"], r["y1"]), "S": ("h", r["y0"], r["x0"], r["x1"]), "N": ("h", r["y1"], r["x0"], r["x1"])}[wall]
        axis = (sofa_b[1] + sofa_b[3]) / 2.0 if wall in "WE" else (sofa_b[0] + sofa_b[2]) / 2.0
        a = getattr(self, "_tv_anchor", None); credenza = True
        if a is None or not self.tv_span_ok(r, wall, a): a = self.tv_anchor(r, wall, axis)
        if a is None:
            a = self.tv_anchor(r, wall, axis, 0.6); credenza = False           # sin sitio para la credenza: TV colgada en el muro
            if a is not None: self.out("  TV colgada (sin credenza): tramo ciego corto")
        if a is not None and abs(a - axis) > 1.0: self.out("  AVISO TV descentrada %.2f respecto al sofa" % abs(a - axis))
        if a is None: self.out("AVISO sala sin muro ciego para la TV frente al sofa (lado %s): replantear sala" % wall); return
        fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[wall]
        DB = self.DB
        bc = None
        if credenza:
            cr = self.place(self.fam("34"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
            if wall in "SN":
                self.regen(); b = cr.get_BoundingBox(None); cc = (b.Min + b.Max) / 2
                DB.ElementTransformUtils.RotateElement(self.doc, cr.Id, DB.Line.CreateBound(DB.XYZ(cc.X, cc.Y, 0), DB.XYZ(cc.X, cc.Y, 1)), math.pi / 2); self.dirty = True
            bc = self.side_fit(cr, wall, (ix0, iy0, ix1, iy1), a)
            if self.overlaps(bc, list(self.door_rects) + placed):
                self.doc.Delete(cr.Id); self.dirty = True; self.out("  credenza choca con puerta o mueble: TV colgada"); bc = None
            else: placed.append(bc)
        tv = self.place(self.fam("TV - Ecran"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        self.rot_to(tv, -fx, -fy)                       # pantalla hacia la habitacion
        kw = {"W": dict(xmin=ix0 + 0.12, cy=a), "E": dict(xmax=ix1 - 0.12, cy=a), "S": dict(ymin=iy0 + 0.12, cx=a), "N": dict(ymax=iy1 - 0.12, cx=a)}[wall]
        bt = self.fit(tv, **kw)
        try:
            pe = tv.get_Parameter(DB.BuiltInParameter.INSTANCE_ELEVATION_PARAM)
            if pe is not None and not pe.IsReadOnly: pe.Set(ft(0.5))
        except: pass
        dist = {"W": sofa_b[0] - bt[2], "E": bt[0] - sofa_b[2], "S": sofa_b[1] - bt[3], "N": bt[1] - sofa_b[3]}[wall]
        placed.append(bt)
        self.out("TV %s muro %s, a %.2f del sofa%s" % ("+ credenza" if bc else "colgada", wall, dist, "" if 1.7 <= dist <= 3.5 else " (AVISO: fuera de 1.7-3.5)"), self.fmt(bc or bt))

    def do_closet(self, r, placed):
        """Armario lineal real dentro del hueco del closet: espalda al muro del fondo, frente hacia el vano abierto."""
        ix0, iy0, ix1, iy1 = self.inner(r)
        front = None
        for x1, y1, x2, y2 in self.spec.get("open", []):
            if abs(x1 - x2) < 1e-6 and r["y0"] - 1e-6 <= min(y1, y2) and max(y1, y2) <= r["y1"] + 1e-6:
                if abs(x1 - r["x0"]) < 1e-6: front = "W"
                if abs(x1 - r["x1"]) < 1e-6: front = "E"
            if abs(y1 - y2) < 1e-6 and r["x0"] - 1e-6 <= min(x1, x2) and max(x1, x2) <= r["x1"] + 1e-6:
                if abs(y1 - r["y0"]) < 1e-6: front = "S"
                if abs(y1 - r["y1"]) < 1e-6: front = "N"
        if front is None:
            self.out("  closet con puerta batiente (blancos): sin armario, estantes en obra", r["name"]); return
        back = {"W": "E", "E": "W", "S": "N", "N": "S"}[front]
        # el armario empotrado LLENA el hueco: de cara a cara de los muros laterales y desde el muro del fondo hasta la linea del vano
        # (las puertas correderas van en esa linea). Sin holguras: en planta se lee como un closet, no como un mueble suelto.
        L = (iy1 - iy0) if front in "WE" else (ix1 - ix0)
        W = max(0.6, round(L, 2))
        front_line = {"W": r["x0"], "E": r["x1"], "S": r["y0"], "N": r["y1"]}[front]
        back_face = {"W": ix1, "E": ix0, "S": iy1, "N": iy0}[front]
        avail = abs(front_line - back_face)
        Dp = round(min(0.60, avail), 2)
        if Dp < 0.55: self.out("  AVISO closet poco profundo: fondo interior %.2f < 0.55 (Neufert); subir el fondo a ejes a 0.65" % avail)
        Dp = max(0.45, Dp)
        sym = self.sized_type("ADBK_FURN_WardrobeI", "0.80", {"W": W, "D": Dp}, "MCP armario")
        cx, cy = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0
        wd = self.place(sym, cx, cy)
        fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[front]
        self.rot_to(wd, fx, fy)
        b = self.side_fit(wd, back, (ix0, iy0, ix1, iy1), cy if back in "WE" else cx)
        self.closet_symbol(wd)
        placed.append(b); self.out("Armario", r["name"], "W %.2f D %.2f frente %s" % (W, Dp, front), self.fmt(b))

    def do_vestidor(self, r, placed):
        """Vestidor (walk-in): armarios de 0.60 sobre los muros sin puerta, en L cuando el ancho lo permite (manual ergonomia.vestidor:
        dos frentes de 0.55 + paso de 0.90; lineal de 1.4 con barra a un lado). El frente se recorta donde hay puerta o vano."""
        ix0, iy0, ix1, iy1 = self.inner(r); w, h = ix1 - ix0, iy1 - iy0
        zones = list(self.door_zones_for(r, 0.0))
        for x1, y1, x2, y2 in self.spec.get("open", []):     # frente corredero: franja de paso de 0.6 hacia dentro
            if abs(x1 - x2) < 1e-6 and r["y0"] - 1e-6 <= min(y1, y2) and max(y1, y2) <= r["y1"] + 1e-6 and (abs(x1 - r["x0"]) < 1e-6 or abs(x1 - r["x1"]) < 1e-6):
                zones.append((x1 - 0.6, min(y1, y2), x1 + 0.6, max(y1, y2)))
            if abs(y1 - y2) < 1e-6 and r["x0"] - 1e-6 <= min(x1, x2) and max(x1, x2) <= r["x1"] + 1e-6 and (abs(y1 - r["y0"]) < 1e-6 or abs(y1 - r["y1"]) < 1e-6):
                zones.append((min(x1, x2), y1 - 0.6, max(x1, x2), y1 + 0.6))
        dsides = [d[0] for d in self.room_doors(r)] + [sd for sd in "WESN" for q in zones if {"W": q[0] < ix0 + 0.05, "E": q[2] > ix1 - 0.05, "S": q[1] < iy0 + 0.05, "N": q[3] > iy1 - 0.05}[sd]]
        D = 0.60; done = []
        order = sorted("WESN", key=lambda sd: -((iy1 - iy0) if sd in "WE" else (ix1 - ix0)))   # primero el muro mas largo
        for sd in order:
            if sd in dsides or not self.has_wall(r, sd):
                self.out("  vestidor: muro", sd, "descartado (puerta/vano)" if sd in dsides else "sin muro"); continue
            # el segundo frente solo si queda paso >= 0.9 (dos frentes perpendiculares no se restan entre si; dos enfrentados si)
            opp = {"W": "E", "E": "W", "S": "N", "N": "S"}[sd]
            if opp in done and ((w if sd in "WE" else h) - 2 * D) < 0.9: continue
            if len(done) == 1 and done[0] not in (opp,) and min(w, h) - D < 0.9: continue
            lo, hi = (iy0, iy1) if sd in "WE" else (ix0, ix1)
            # recortar por armarios ya puestos en los muros perpendiculares y por zonas de puerta que toquen este muro
            inside = [q for q in placed if q[0] < ix1 and q[2] > ix0 and q[1] < iy1 and q[3] > iy0]      # solo lo que esta dentro del vestidor
            for q in inside + zones:
                # cualquier caja o zona que entre en la banda del armario (fondo D) recorta el tramo
                touches = {"W": q[0] < ix0 + D, "E": q[2] > ix1 - D, "S": q[1] < iy0 + D, "N": q[3] > iy1 - D}[sd]
                if not touches: continue
                a, b = (q[1], q[3]) if sd in "WE" else (q[0], q[2])
                if a <= lo + 0.05: lo = max(lo, b + 0.02)
                elif b >= hi - 0.05: hi = min(hi, a - 0.02)
            L = round(hi - lo, 2)
            if L < 0.8: self.out("  vestidor: muro", sd, "tramo libre %.2f < 0.8" % L); continue
            sym = self.sized_type("ADBK_FURN_WardrobeI", "0.80", {"W": L, "D": D}, "MCP armario")
            wd = self.place(sym, (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
            fx, fy = {"W": (1, 0), "E": (-1, 0), "S": (0, 1), "N": (0, -1)}[sd]      # frente hacia el centro del vestidor
            self.rot_to(wd, fx, fy)
            b = self.side_fit(wd, sd, (ix0, iy0, ix1, iy1), (lo + hi) / 2.0)
            if self.overlaps(b, zones + placed):
                self.out("  vestidor: armario muro", sd, "choca", self.fmt(b), "zonas", [tuple(round(v, 2) for v in q) for q in zones + placed if self.overlaps(b, [q])][:2])
                self.doc.Delete(wd.Id); self.dirty = True; continue
            self.closet_symbol(wd); placed.append(b); done.append(sd)
            self.out("Vestidor", r["name"], "armario muro", sd, "W %.2f" % L, self.fmt(b))
            if len(done) == 2: break
        if not done: self.out("  AVISO vestidor sin muro libre para armarios", r["name"])

    def closet_symbol(self, inst):
        """Figura de closet en planta (convencion de la referencia): sin relleno de material, solo contorno y rayado de perchas.
        El cuerpo del armario es una caja maciza; en vista sombreada saldria un bloque marron. Se hace transparente en esta vista."""
        DB = self.DB
        try:
            ogs = DB.OverrideGraphicSettings()
            ogs.SetSurfaceTransparency(100)
            ogs.SetSurfaceForegroundPatternVisible(False); ogs.SetSurfaceBackgroundPatternVisible(False)
            ogs.SetCutForegroundPatternVisible(False); ogs.SetCutBackgroundPatternVisible(False)
            self.plan.SetElementOverrides(inst.Id, ogs)
        except Exception as e: self.out("  aviso: no se pudo aplicar la figura de closet:", str(e))

    def do_laundry(self, r, placed):
        """Lavadora contra el muro opuesto a la puerta (o lateral), en el rincon mas lejano a la puerta, fuera del barrido."""
        ix0, iy0, ix1, iy1 = self.inner(r)
        doors = self.room_doors(r); dsides = [d[0] for d in doors]
        opp = {"W": "E", "E": "W", "S": "N", "N": "S"}
        order = [opp[d] for d in dsides] + [sd for sd in "NESW" if sd not in dsides and sd not in [opp[d] for d in dsides]]
        wm = self.place(self.fam("Washer_"), (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
        dz = list(self.door_rects)
        for side in order:
            if side in dsides or not self.has_wall(r, side): continue
            fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[side]
            self.rot_to(wm, -fx, -fy)
            # dos rincones de ese muro: primero el mas lejano a la puerta
            if side in "WE": corners = [dict(ymax=iy1), dict(ymin=iy0)]
            else: corners = [dict(xmax=ix1), dict(xmin=ix0)]
            if doors:
                dm = (doors[0][1] + doors[0][2]) / 2.0
                if side in "WE": corners.sort(key=lambda k: -abs((iy1 if "ymax" in k else iy0) - dm))
                else: corners.sort(key=lambda k: -abs((ix1 if "xmax" in k else ix0) - dm))
            for kw in corners:
                kw2 = dict(kw); kw2.update({"W": dict(xmin=ix0), "E": dict(xmax=ix1), "S": dict(ymin=iy0), "N": dict(ymax=iy1)}[side])
                self.orient_check(wm, side); b = self.fit(wm, **kw2)
                if not self.overlaps(b, dz + placed):
                    placed.append(b); self.out("Lavadora", r["name"], "muro", side, self.fmt(b)); return
        self.doc.Delete(wm.Id); self.dirty = True; self.out("AVISO lavadero sin sitio para la lavadora fuera del barrido", r["name"])

    def build_stairs(self):
        """Escalera nativa de Revit en cada pieza 'Escalera' (solo en el nivel base con nivel superior): dos tramos rectos de 1.1 con
        descanso automatico al fondo, arrancando por el lado abierto al vestibulo. Va fuera de la transaccion principal (StairsEditScope)."""
        DB, doc = self.DB, self.doc
        if self.lvl2 is None: return
        try:
            import clr; clr.AddReference("RevitAPI")
            from Autodesk.Revit.DB import Architecture as ARCH
        except Exception as e: self.out("AVISO escalera: no se pudo cargar Architecture:", str(e)[:100]); return
        types = list(DB.FilteredElementCollector(doc).OfClass(ARCH.StairsType).ToElements())
        if not types: self.out("sin tipos de escalera"); return
        st = next((t for t in types if u"Losa" in t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()), types[0])
        rise = mt(self.lvl2.Elevation - self.lvl1.Elevation)
        for r in [q for q in self.rooms if q["name"].startswith(u"Escalera")]:
            ix0, iy0, ix1, iy1 = self.inner(r); w, h = ix1 - ix0, iy1 - iy0
            along_y = h >= w
            long_len = h if along_y else w; short_len = w if along_y else h
            run_w = min(1.1, (short_len - 0.1) / 2.0)
            n_ris = int(math.ceil(rise / 0.175)); n1 = n_ris // 2; n2 = n_ris - n1
            tread = 0.28
            L1, L2 = (n1 - 1) * tread, (n2 - 1) * tread
            landing = min(1.2, long_len - max(L1, L2) - 0.05)
            if landing < 0.9: self.out("AVISO escalera: hueco corto para dos tramos (%.2f)" % long_len)
            # lado de arranque (UX, regla del usuario): el pie de la escalera esta en el lado del VESTIBULO / SALA / ESTAR, nunca en el del
            # pasillo de servicio, la cocina o un bano. Se mira que estancia hay al otro lado de cada extremo del hueco.
            SOCIAL = (u"Vest\u00edbulo", u"Recibidor", u"Sala", u"Estar", u"Comedor", u"Galer")
            def beyond(end_lo):
                if along_y: return self.room_at((r["x0"] + r["x1"]) / 2.0, r["y0"] - 0.05 if end_lo else r["y1"] + 0.05)
                return self.room_at(r["x0"] - 0.05 if end_lo else r["x1"] + 0.05, (r["y0"] + r["y1"]) / 2.0)
            def score(end_lo):
                q = beyond(end_lo)
                if q is None: return -1
                if q["name"].startswith(SOCIAL): return 3
                if q["zone"] == "circ": return 1
                if q["name"].startswith((u"Cocina", u"Lavadero", u"Ba\u00f1o", u"Despensa")): return -2
                return 0
            start_lo = score(True) >= score(False)
            ql, qh = beyond(True), beyond(False)
            self.out("  escalera arranca por el lado", "sur/oeste" if start_lo else "norte/este", "(%s | %s)" % (ql["name"] if ql else "-", qh["name"] if qh else "-"))
            if max(score(True), score(False)) < 1: self.out("AVISO escalera: ningun extremo da a vestibulo, sala o estar; el recorrido para subir es malo")
            z1 = self.lvl1.Elevation
            def pt(a, b, zft): return DB.XYZ(ft(a + self.ox), ft(b + self.oy), zft)
            if along_y:
                c1, c2 = ix0 + run_w / 2.0, ix1 - run_w / 2.0
                s0, s1 = (iy0 + 0.05, iy0 + 0.05 + L1) if start_lo else (iy1 - 0.05, iy1 - 0.05 - L1)
                e1, e0 = (iy0 + 0.05 + L2, iy0 + 0.05) if start_lo else (iy1 - 0.05 - L2, iy1 - 0.05)
                l1 = (pt(c1, s0, z1), pt(c1, s1, z1)); l2 = (pt(c2, e1, 0), pt(c2, e0, 0))
            else:
                c1, c2 = iy1 - run_w / 2.0, iy0 + run_w / 2.0
                s0, s1 = (ix0 + 0.05, ix0 + 0.05 + L1) if start_lo else (ix1 - 0.05, ix1 - 0.05 - L1)
                e1, e0 = (ix0 + 0.05 + L2, ix0 + 0.05) if start_lo else (ix1 - 0.05 - L2, ix1 - 0.05)
                l1 = (pt(s0, c1, z1), pt(s1, c1, z1)); l2 = (pt(e1, c2, 0), pt(e0, c2, 0))
            ses = DB.StairsEditScope(doc, "MCP escalera")
            sid = ses.Start(self.lvl1.Id, self.lvl2.Id)
            committed = False; t = None
            try:
                t = DB.Transaction(doc, "tramos"); t.Start()
                run1 = ARCH.StairsRun.CreateStraightRun(doc, sid, DB.Line.CreateBound(l1[0], l1[1]), ARCH.StairsRunJustification.Center)
                run1.ActualRunWidth = ft(run_w)
                ztop = run1.TopElevation
                p2a = DB.XYZ(l2[0].X, l2[0].Y, ztop); p2b = DB.XYZ(l2[1].X, l2[1].Y, ztop)
                run2 = ARCH.StairsRun.CreateStraightRun(doc, sid, DB.Line.CreateBound(p2a, p2b), ARCH.StairsRunJustification.Center)
                run2.ActualRunWidth = ft(run_w)
                ARCH.StairsLanding.CreateAutomaticLanding(doc, run1.Id, run2.Id)
                t.Commit(); t = None
                del FAILS[:]
                ses.Commit(make_swallower(DB)); committed = True
                self.out("Escalera creada en", r["name"], "tramos %d+%d contrahuellas, ancho %.2f" % (n1, n2, run_w))
            except Exception as e:
                self.out("AVISO escalera no creada:", str(e)[:300], "|", " | ".join(FAILS))
            finally:
                if t is not None:
                    try: t.RollBack()
                    except: pass
                if not committed:
                    try: ses.Cancel()
                    except Exception as e2: self.out("  (cancelar edicion de escalera fallo: %s)" % str(e2)[:100])
        self.dirty = True

    def build_pool(self):
        """Piscina: vaso (solera a -1.50) y lamina de agua (suelo fino con material Agua a -0.15) en cada pieza 'Piscina'."""
        DB, doc = self.DB, self.doc
        pools = [q for q in self.rooms if q["name"].startswith(u"Piscina")]
        if not pools: return
        base = self.floor_type_named("MCP vaso", "Smooth - Aqua")        # fondo del vaso azul claro: es lo que se ve a traves del agua
        water = None
        for ftp in DB.FilteredElementCollector(doc).OfClass(DB.FloorType).ToElements():
            if ftp.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "MCP agua": water = ftp
        if water is None:
            water = doc.GetElement(DB.ElementId(IDS["tray"])).Duplicate("MCP agua")
            mat = next((m for m in DB.FilteredElementCollector(doc).OfClass(DB.Material).ToElements() if m.Name == "Agua"), None)
            if mat is not None:
                cs = water.GetCompoundStructure()
                for i in range(cs.LayerCount): cs.SetMaterialId(i, mat.Id)
                water.SetCompoundStructure(cs)
        for r in pools:
            for ftype, off in ((base, -1.5), (water, -0.15)):
                lp = DB.CurveLoop()
                for a, b in [((r["x0"], r["y0"]), (r["x1"], r["y0"])), ((r["x1"], r["y0"]), (r["x1"], r["y1"])), ((r["x1"], r["y1"]), (r["x0"], r["y1"])), ((r["x0"], r["y1"]), (r["x0"], r["y0"]))]: lp.Append(self.line(a, b))
                fl = DB.Floor.Create(doc, List[DB.CurveLoop]([lp]), ftype.Id, self.lvl1.Id)
                fl.get_Parameter(DB.BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).Set(ft(off))
            self.out("Piscina: vaso a -1.50 y lamina de agua", "%.2f x %.2f" % (r["x1"] - r["x0"], r["y1"] - r["y0"]))
            try: self.pool_symbol(r)
            except Exception as e: self.out("Piscina: simbolo fallo", str(e)[:120])
        self.dirty = True

    def pool_symbol(self, r):
        """Region rellena azul (tipo 'MCP Piscina') sobre la vista de planta: el vaso queda bajo el rango de vista y sin esto la
        piscina se lee como un rectangulo vacio."""
        DB, doc = self.DB, self.doc
        # borrar regiones anteriores dentro del vaso
        for fr in DB.FilteredElementCollector(doc, self.plan.Id).OfClass(DB.FilledRegion).ToElements():
            b = fr.get_BoundingBox(self.plan)
            if b is None: continue
            cx, cy = mt((b.Min.X + b.Max.X) / 2) - self.ox, mt((b.Min.Y + b.Max.Y) / 2) - self.oy
            if r["x0"] - 0.1 <= cx <= r["x1"] + 0.1 and r["y0"] - 0.1 <= cy <= r["y1"] + 0.1: doc.Delete(fr.Id)
        typ = None
        types = list(DB.FilteredElementCollector(doc).OfClass(DB.FilledRegionType).ToElements())
        for t in types:
            if t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString() == "MCP Piscina": typ = t
        if typ is None:
            typ = types[0].Duplicate("MCP Piscina")
            solid = next((fp for fp in DB.FilteredElementCollector(doc).OfClass(DB.FillPatternElement).ToElements()
                          if fp.GetFillPattern().IsSolidFill and fp.GetFillPattern().Target == DB.FillPatternTarget.Drafting), None)
            if solid is not None: typ.ForegroundPatternId = solid.Id
            typ.ForegroundPatternColor = DB.Color(120, 190, 235)
            typ.IsMasking = False
        lp = DB.CurveLoop()
        for a, b in [((r["x0"], r["y0"]), (r["x1"], r["y0"])), ((r["x1"], r["y0"]), (r["x1"], r["y1"])), ((r["x1"], r["y1"]), (r["x0"], r["y1"])), ((r["x0"], r["y1"]), (r["x0"], r["y0"]))]: lp.Append(self.line(a, b))
        DB.FilledRegion.Create(doc, typ.Id, self.plan.Id, List[DB.CurveLoop]([lp]))
        self.out("Piscina: simbolo (region azul) en la vista")

    def has_fam(self, prefix):
        return any(t.FamilyName.startswith(prefix) for t in self.DB.FilteredElementCollector(self.doc).OfClass(self.DB.FamilySymbol).ToElements())
    def pool_side(self, r):
        """Lado de la pieza que da a la piscina (o None)."""
        for sd in "WESN":
            x, y = {"W": (r["x0"] - 0.05, (r["y0"] + r["y1"]) / 2.0), "E": (r["x1"] + 0.05, (r["y0"] + r["y1"]) / 2.0),
                    "S": ((r["x0"] + r["x1"]) / 2.0, r["y0"] - 0.05), "N": ((r["x0"] + r["x1"]) / 2.0, r["y1"] + 0.05)}[sd]
            q = self.room_at(x, y)
            if q is not None and q["name"].startswith(u"Piscina"): return sd
        return None
    def pool_span(self, r, sd):
        """Tramo del borde (a lo largo) que comparte con la piscina."""
        for q in self.rooms:
            if not q["name"].startswith(u"Piscina"): continue
            if sd in "SN": 
                if q["x0"] < r["x1"] and q["x1"] > r["x0"]: return (max(q["x0"], r["x0"]), min(q["x1"], r["x1"]))
            else:
                if q["y0"] < r["y1"] and q["y1"] > r["y0"]: return (max(q["y0"], r["y0"]), min(q["y1"], r["y1"]))
        return (r["x0"], r["x1"]) if sd in "SN" else (r["y0"], r["y1"])

    def do_exterior(self, r, placed):
        """Exteriores amueblados como se presentan al cliente: terraza con grupo de estar (sofa contra la casa, mesa baja, dos butacas
        enfrente) y grupo de comer (mesa redonda con sillas) mas plantas en los extremos; balcon y deck con dos butacas y mesa; jardin con
        arboles; marquesina con los coches. Nada delante de una corredera ni de una puerta."""
        ix0, iy0, ix1, iy1 = self.inner(r); w, h = ix1 - ix0, iy1 - iy0; n = r["name"]
        # zonas de paso: puertas y vanos (correderas) que abren a esta pieza, con 0.9 de fondo
        blk = list(self.door_rects) + self.open_strips(r)      # puertas y vanos abiertos (0.9): misma franja que el control de calidad
        last = {}
        def put(prefix, x, y, rot=0.0, fx=None, fy=None, kw=None):
            i = self.place(self.fam(prefix), x, y); last["inst"] = i
            if fx is not None: self.rot_to(i, fx, fy)
            elif rot:
                self.regen(); b = i.get_BoundingBox(None); cc = (b.Min + b.Max) / 2
                self.DB.ElementTransformUtils.RotateElement(self.doc, i.Id, self.DB.Line.CreateBound(self.DB.XYZ(cc.X, cc.Y, 0), self.DB.XYZ(cc.X, cc.Y, 1)), rot); self.dirty = True
            b = self.fit(i, **(kw or dict(cx=x, cy=y)))
            if b[0] < ix0 - 0.02 or b[2] > ix1 + 0.02 or b[1] < iy0 - 0.02 or b[3] > iy1 + 0.02 or self.overlaps(b, blk + placed):
                why = "fuera de la pieza" if (b[0] < ix0 - 0.02 or b[2] > ix1 + 0.02 or b[1] < iy0 - 0.02 or b[3] > iy1 + 0.02) else ("pisa un vano/puerta" if self.overlaps(b, blk) else "pisa otro mueble")
                self.out("  %s: %s no cabe (%s) %s" % (n, prefix[:28], why, self.fmt(b)))
                self.doc.Delete(i.Id); self.dirty = True; return None
            placed.append(b); return b
        count = 0
        try:
            if n.startswith(u"Marquesina"):
                car = self.fam("CAR_BMW"); along_y = h >= w; slots = 2 if (w if along_y else h) >= 4.8 else 1
                for k in range(slots):
                    if along_y: x, y = ix0 + (w / (slots * 2.0)) * (2 * k + 1), (iy0 + iy1) / 2.0
                    else: x, y = (ix0 + ix1) / 2.0, iy0 + (h / (slots * 2.0)) * (2 * k + 1)
                    c = self.place(car, x, y)
                    if not along_y:
                        self.regen(); b = c.get_BoundingBox(None); cc = (b.Min + b.Max) / 2
                        self.DB.ElementTransformUtils.RotateElement(self.doc, c.Id, self.DB.Line.CreateBound(self.DB.XYZ(cc.X, cc.Y, 0), self.DB.XYZ(cc.X, cc.Y, 1)), math.pi / 2); self.dirty = True
                    placed.append(self.fit(c, cx=x, cy=y))
                self.out("Marquesina: %d coches" % slots)
            elif n.startswith(u"Deck") and self.pool_side(r) and self.has_fam("17"):
                pside = self.pool_side(r)
                # tumbonas perpendiculares al borde del agua, pies hacia la piscina a 0.5 del borde, 1.1 entre ejes; mesita entre las dos primeras
                head_rot = {"S": 0.0, "N": math.pi, "E": math.pi / 2, "W": -math.pi / 2}[pside]     # la familia 17 lleva el respaldo en +Y
                along_pool = pside in "SN"
                lo, hi = (max(ix0, self.pool_span(r, pside)[0]), min(ix1, self.pool_span(r, pside)[1])) if along_pool else (max(iy0, self.pool_span(r, pside)[0]), min(iy1, self.pool_span(r, pside)[1]))
                k = int(min(3, max(1, (hi - lo - 0.4) // 1.2)))
                start = (lo + hi) / 2.0 - (k - 1) * 0.6
                edge = {"S": dict(ymin=iy0 + 0.5), "N": dict(ymax=iy1 - 0.5), "W": dict(xmin=ix0 + 0.5), "E": dict(xmax=ix1 - 0.5)}[pside]
                pos = []
                for j in range(k):
                    t = start + j * 1.2
                    kwl = dict(edge, **(dict(cx=t) if along_pool else dict(cy=t)))
                    xx, yy = (t, (iy0 + iy1) / 2.0) if along_pool else ((ix0 + ix1) / 2.0, t)
                    if put("17", xx, yy, rot=head_rot, kw=kwl): count += 1; pos.append(t)
                if len(pos) >= 2:
                    t = (pos[0] + pos[1]) / 2.0
                    kwt = dict(edge, **(dict(cx=t) if along_pool else dict(cy=t)))
                    xx, yy = (t, (iy0 + iy1) / 2.0) if along_pool else ((ix0 + ix1) / 2.0, t)
                    if put("HAY_CPH20", xx, yy, kw=kwt): count += 1
                far = {"S": dict(ymax=iy1 - 0.05), "N": dict(ymin=iy0 + 0.05), "W": dict(xmax=ix1 - 0.05), "E": dict(xmin=ix0 + 0.05)}[pside]
                for kwp in ((dict(xmin=ix0 + 0.05, **far) if along_pool else dict(ymin=iy0 + 0.05, **far)), (dict(xmax=ix1 - 0.05, **far) if along_pool else dict(ymax=iy1 - 0.05, **far))):
                    if put("3d_flower", (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0, kw=kwp): count += 1
                self.out("%s amueblada: %d piezas (%d tumbonas frente a la piscina)" % (n, count, len(pos)))
            elif n.startswith((u"Terraza", u"Balc", u"Deck")):
                # muro de la casa (lado interior con muro real) = espalda del sofa; eje largo de la pieza = reparto estar / comer
                # lado de la casa: interior con muro real; si el frente a la casa es todo vano (balcon con corredera), el lado interior sin mas
                house = [sd for sd in "WESN" if not self.is_exterior(r, sd) and self.has_wall(r, sd)] or [sd for sd in "WESN" if not self.is_exterior(r, sd)]
                sd = house[0] if house else ("S" if h >= w else "W")
                fx, fy = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[sd]
                long_x = sd in "SN"                 # el reparto va PARALELO al muro de la casa (el sofa da la espalda a ese muro)
                L = w if long_x else h
                count = 0
                def along(t):   # punto sobre el eje largo -> (x, y) en el centro del eje corto
                    return (t, (iy0 + iy1) / 2.0) if long_x else ((ix0 + ix1) / 2.0, t)
                def kw_wall(t, extra=None):   # pegado al muro de la casa, centrado en t sobre el eje largo
                    k = {"W": dict(xmin=ix0, cy=t), "E": dict(xmax=ix1, cy=t), "S": dict(ymin=iy0, cx=t), "N": dict(ymax=iy1, cx=t)}[sd]
                    if extra: k.update(extra)
                    return k
                def kw_front(b, gap, t):     # delante de la caja b (hacia el exterior), centrado en t
                    return {"W": dict(xmin=b[2] + gap, cy=t), "E": dict(xmax=b[0] - gap, cy=t), "S": dict(ymin=b[3] + gap, cx=t), "N": dict(ymax=b[1] - gap, cx=t)}[sd]
                def try_along(prefix, fracs, **kws):   # prueba varias posiciones sobre el eje largo hasta que una quepa sin pisar puertas/vanos
                    for f in fracs:
                        t = (ix0 if long_x else iy0) + L * f
                        x, y = along(t)
                        b = put(prefix, x, y, **kws)
                        if b: return b
                    return None
                outer = {"N": dict(ymin=iy0 + 0.05), "S": dict(ymax=iy1 - 0.05), "W": dict(xmax=ix1 - 0.05), "E": dict(xmin=ix0 + 0.05)}[sd]   # borde exterior (barandilla)
                def depth_free(grp):
                    """Banda libre en el eje corto entre el grupo de estar (pegado a la casa) y el borde exterior: (lo, hi)."""
                    if not grp: return None
                    if sd == "N": return (iy0, min(g[1] for g in grp))
                    if sd == "S": return (max(g[3] for g in grp), iy1)
                    if sd == "W": return (max(g[2] for g in grp), ix1)
                    return (ix0, min(g[0] for g in grp))
                if L >= 5.0 and min(w, h) >= 2.4 and w * h >= 14.0 and n.startswith(u"Terraza"):
                    # dos grupos: estar (sofa + mesa baja + dos butacas flanqueando) pegado a la casa; comedor exterior en la banda
                    # que queda hacia la barandilla (terraza cuadrada) o en el resto del eje largo (terraza alargada)
                    grp = []; arm = []
                    sofa = None
                    for off in (0.0, 0.65):          # 1) sofa pegado a la casa; 2) flotando tras la franja de paso de las correderas
                        offk = {"W": dict(xmin=ix0 + off), "E": dict(xmax=ix1 - off), "S": dict(ymin=iy0 + off), "N": dict(ymax=iy1 - off)}[sd]
                        for f0 in (0.22, 0.3, 0.16, 0.38, 0.45, 0.52, 0.6, 0.7, 0.78):
                            a0 = (ix0 if long_x else iy0) + L * f0
                            x, y = along(a0)
                            sofa = put("Furniture_Sofas-Armchairs_Talenti_Cruise", x, y, fx=fx, fy=fy, kw=kw_wall(a0, offk))
                            if sofa: break
                        if sofa: break
                    if sofa:
                        count += 1; grp.append(sofa)
                        tb = None
                        for tname in ("Table basse", "HAY_CPH20"):     # mesa baja grande, o mas estrecha si la terraza es poco profunda
                            tb = put(tname, x, y, kw=kw_front(sofa, 0.45, a0))
                            if tb: break
                        if tb:
                            count += 1; grp.append(tb)
                            half = ((tb[2] - tb[0]) if long_x else (tb[3] - tb[1])) / 2.0
                            tc = ((tb[1] + tb[3]) / 2.0) if long_x else ((tb[0] + tb[2]) / 2.0)   # centro de la mesa en el eje corto
                            for sgn in (-1, 1):
                                t = a0 + sgn * (half + 0.45 + 0.4)
                                bfx, bfy = ((sgn, 0) if long_x else (0, sgn))     # FacingOrientation de la Poltrona = respaldo (medido): respaldo hacia fuera, mira a la mesa
                                kwa = dict(cx=t, cy=tc) if long_x else dict(cx=tc, cy=t)
                                xx, yy = (t, tc) if long_x else (tc, t)
                                bt = put("Poltrona Febo", xx, yy, fx=bfx, fy=bfy, kw=kwa)
                                if bt: count += 1; grp.append(bt); arm.append((last["inst"], bt))
                    band = depth_free(grp)
                    if band and band[1] - band[0] >= 1.9:
                        dc = (band[0] + band[1]) / 2.0        # comedor en la banda libre hacia la barandilla
                        fr_d = (0.7, 0.64, 0.76, 0.58, 0.82, 0.5, 0.4)
                    else:
                        dc = ((iy0 + iy1) / 2.0) if long_x else ((ix0 + ix1) / 2.0)
                        fr_d = (0.7, 0.64, 0.76, 0.58, 0.82)
                    def try_dining():
                        # barrido fino a lo largo del eje (paso 0.25) empezando por el extremo opuesto al sofa
                        a_s = ((grp[0][0] + grp[0][2]) / 2.0 if long_x else (grp[0][1] + grp[0][3]) / 2.0) if grp else (ix0 if long_x else iy0)
                        ts = [(ix0 if long_x else iy0) + 0.9 + 0.25 * j for j in range(int((L - 1.8) / 0.25) + 1)]
                        ts.sort(key=lambda t: -abs(t - a_s))
                        for t in ts:
                            xx, yy = (t, dc) if long_x else (dc, t)
                            if put("Mesa-Comedor", xx, yy): return True
                        return False
                    ok = try_dining()
                    if not ok and arm:
                        # sin sitio para comer: las butacas sobran (el comedor exterior vale mas que dos butacas)
                        for inst, bt in arm:
                            self.doc.Delete(inst.Id); self.dirty = True; count -= 1
                            if bt in placed: placed.remove(bt)
                            if bt in grp: grp.remove(bt)
                        self.out("  %s: butacas retiradas para que quepa el comedor exterior" % n)
                        ok = try_dining()
                    if ok: count += 1
                    else: self.out("  AVISO %s sin sitio para el comedor exterior" % n)
                    # macetas en las esquinas exteriores; si no, en las esquinas de la casa
                    for kwp in ((dict(xmin=ix0 + 0.05, **outer) if long_x else dict(ymin=iy0 + 0.05, **outer)),
                                (dict(xmax=ix1 - 0.05, **outer) if long_x else dict(ymax=iy1 - 0.05, **outer))):
                        if put("3d_flower", (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0, kw=kwp): count += 1
                else:
                    # pieza pequena: dos butacas mirando al exterior y mesa baja; si el vano central lo impide, butacas en los extremos y macetas
                    cx, cy = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0
                    ctr = cx if long_x else cy
                    got = 0
                    for offs in ((-0.9, 0.9), (-1.4, 1.4)):
                        for off in offs:
                            t = ctr + off
                            xx, yy = along(t)
                            if put("Poltrona Febo", xx, yy, fx=fx, fy=fy, kw=kw_wall(t)): got += 1
                        if got: break
                    if not got:
                        for t in ((ix0 if long_x else iy0) + 0.55, (ix1 if long_x else iy1) - 0.55):
                            xx, yy = along(t)
                            if put("Poltrona Febo", xx, yy, fx=fx, fy=fy, kw=kw_wall(t)): got += 1
                    if not got:
                        # balcon estrecho con corredera central: dos sillas ligeras en la barandilla mirando al paisaje y mesita entre ellas
                        ends = ((ix0 + 0.35, ix1 - 0.35) if long_x else (iy0 + 0.35, iy1 - 0.35))
                        for pair in ((ctr - 0.45, ctr + 0.45), ends):
                            for t in pair:
                                kws = dict(cx=t, **outer) if long_x else dict(cy=t, **outer)
                                xx, yy = along(t)
                                if put("M_Silla-Breuer", xx, yy, fx=-fx, fy=-fy, kw=kws): got += 1
                            if got: break
                        if got:
                            xx, yy = along(ctr)
                            if put("HAY_CPH20", xx, yy, kw=(dict(cx=ctr, **outer) if long_x else dict(cy=ctr, **outer))): got += 1
                    count += got
                    xx, yy = along(ctr)
                    depth = h if long_x else w
                    tbl = "Table basse" if depth >= 2.0 else "HAY_CPH20"       # mesa baja de vidrio o mesita auxiliar en balcones estrechos (Table ronde se lee como un disco verde: no usar)
                    if depth >= 2.0: kwt = kw_wall(ctr, {"W": dict(xmin=ix0 + 1.0), "E": dict(xmax=ix1 - 1.0), "S": dict(ymin=iy0 + 1.0), "N": dict(ymax=iy1 - 1.0)}[sd])
                    else: kwt = kw_wall(ctr)
                    if put(tbl, xx, yy, kw=kwt): count += 1
                    for kwp in ((dict(xmin=ix0 + 0.05, cy=cy) if long_x else dict(cx=cx, ymin=iy0 + 0.05)), (dict(xmax=ix1 - 0.05, cy=cy) if long_x else dict(cx=cx, ymax=iy1 - 0.05))):
                        if put("3d_flower", cx, cy, kw=kwp): count += 1
                self.out("%s amueblada: %d piezas" % (n, count))
            elif n.startswith(u"Jard"):
                # camino de acceso: franja de 1.2 desde cada puerta que abre al jardin hasta el borde opuesto (la calle)
                for x1, y1, x2, y2 in self.spec.get("doors", []):
                    if abs(y1 - y2) < 1e-6 and (abs(y1 - r["y0"]) < 1e-6 or abs(y1 - r["y1"]) < 1e-6) and r["x0"] - 1e-6 <= min(x1, x2) and max(x1, x2) <= r["x1"] + 1e-6:
                        blk.append((min(x1, x2) - 0.6, r["y0"], max(x1, x2) + 0.6, r["y1"]))
                    if abs(x1 - x2) < 1e-6 and (abs(x1 - r["x0"]) < 1e-6 or abs(x1 - r["x1"]) < 1e-6) and r["y0"] - 1e-6 <= min(y1, y2) and max(y1, y2) <= r["y1"] + 1e-6:
                        blk.append((r["x0"], min(y1, y2) - 0.6, r["x1"], max(y1, y2) + 0.6))
                tree = self.fam("M_RPC"); k = 0
                for (fx_, fy_) in ((0.2, 0.75), (0.8, 0.75), (0.5, 0.3)):
                    x, y = ix0 + w * fx_, iy0 + h * fy_
                    b = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
                    if self.overlaps(b, blk + placed): continue
                    self.place(tree, x, y); k += 1
                if k: self.out("Jardin: %d arboles" % k)
        except Exception as e: self.out("exterior", n, "fallo:", str(e)[:160])

    def load_families(self):
        """Carga en el modelo cualquier .rfa que el usuario deje en Documentos/RevitMCP/familias (una vez por nombre de familia)."""
        DB, doc = self.DB, self.doc
        folder = os.path.join(os.path.expanduser("~"), "Documents", "RevitMCP", "familias")
        if not os.path.isdir(folder): return
        have = set(f.Name for f in DB.FilteredElementCollector(doc).OfClass(DB.Family).ToElements())
        n = 0
        for fn in os.listdir(folder):
            if not fn.lower().endswith(".rfa"): continue
            name = fn[:-4]
            if name in have: continue
            try:
                if doc.LoadFamily(os.path.join(folder, fn)): n += 1; self.out("familia cargada:", name)
            except Exception as e: self.out("familia NO cargada:", name, str(e)[:80])
        if n: self.dirty = True


def run(doc, uidoc, DB, opt_id, phase):
    log = []
    if phase == "init":
        path = os.path.join(os.path.expanduser("~"), "Documents", "RevitMCP", "Plano_10_Opciones.rvt")
        opts = DB.SaveAsOptions(); opts.OverwriteExistingFile = True
        doc.SaveAs(path, opts); log.append("Guardado como " + doc.PathName)
        t = quiet(DB.Transaction(doc, "MCP: vaciar modelo"), DB); t.Start()
        ids = List[DB.ElementId]()
        for cls in (DB.Wall, DB.Floor):
            for e in DB.FilteredElementCollector(doc).OfClass(cls).ToElements(): ids.Add(e.Id)
        for c in (DB.BuiltInCategory.OST_Doors, DB.BuiltInCategory.OST_Windows, DB.BuiltInCategory.OST_PlumbingFixtures, DB.BuiltInCategory.OST_Casework,
                  DB.BuiltInCategory.OST_ElectricalEquipment, DB.BuiltInCategory.OST_Furniture, DB.BuiltInCategory.OST_RoomTags, DB.BuiltInCategory.OST_Rooms,
                  DB.BuiltInCategory.OST_RoomSeparationLines, DB.BuiltInCategory.OST_StructuralColumns, DB.BuiltInCategory.OST_Columns, DB.BuiltInCategory.OST_TextNotes):
            for e in DB.FilteredElementCollector(doc).OfCategory(c).WhereElementIsNotElementType().ToElements(): ids.Add(e.Id)
        n = doc.Delete(List[DB.ElementId](set(ids))).Count
        t.Commit(); doc.Save(); log.append("Modelo vaciado: %d elementos" % n)
        return "\n".join(log)
    spec = load_spec(opt_id); ox, oy = offset_for(opt_id)
    original_doors = [list(d) for d in spec["doors"]]
    eng = Engine(doc, uidoc, DB, spec, ox, oy)
    eng.out("Opcion %02d %s en (%.0f, %.0f)" % (opt_id, spec["name"], ox, oy))
    # --- control de calidad del imantado: lo que se construye es lo que se valida
    for a, b in zip(original_doors, eng.spec["doors"]):
        if max(abs(a[i] - b[i]) for i in range(4)) > 0.02:
            eng.out("AVISO puerta movida por el motor respecto a la spec: %s -> %s (revisar spec o snap)" % ([round(v, 2) for v in a], [round(v, 2) for v in b]))
    # la spec tal y como se construye (puertas imantadas, entrada corrida) se guarda para validarla desde CPython:
    #   python3 plan_rules.py built      (IronPython no ejecuta bien el validador: bug de closures en generadores)
    try:
        built = dict(spec); built["doors"] = [list(d) for d in eng.spec["doors"]]; built["entry"] = list(eng.spec["entry"])
        bdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "built")
        if not os.path.exists(bdir): os.makedirs(bdir)
        fh = codecs.open(os.path.join(bdir, "op%02d.json" % opt_id), "w", "utf-8"); fh.write(json.dumps(built, ensure_ascii=False)); fh.close()
    except Exception as e: eng.out("aviso: no se pudo guardar la spec construida:", str(e))
    if phase == "structure":
        t = quiet(DB.Transaction(doc, "MCP op%02d: estructura" % opt_id), DB); t.Start()
        try:
            if eng.lvl2 is None:
                eng.lvl2 = DB.Level.Create(doc, eng.lvl1.Elevation + ft(3.0)); eng.lvl2.Name = "Nivel 3 (remate)"; eng.out("Nivel superior creado a +3.0")
            eng.load_families(); eng.clear_region(); eng.build_envelope(); eng.build_walls(); eng.build_doors(); eng.build_openings(); eng.build_windows(); eng.build_rooms(); eng.build_pool()
            del FAILS[:]; st = t.Commit()
            if st == DB.TransactionStatus.Committed: eng.out("COMMIT OK")
            else: eng.out("ROLLBACK POR FALLO DE REVIT:", str(st), " | ".join(FAILS) or "(sin mensaje)")
        except Exception as e:
            import traceback; t.RollBack(); eng.out("ROLLBACK", str(e), traceback.format_exc()[-1500:])
        if spec.get("level", "lvl1") == "lvl1":
            try: eng.build_stairs()
            except Exception as e: eng.out("AVISO escalera:", str(e)[:200])
        doc.Save()
    elif phase in ("furnish", "refurnish"):
        t = quiet(DB.Transaction(doc, "MCP op%02d: amueblado" % opt_id), DB); t.Start()
        try:
            if phase == "refurnish": eng.clear_region(only_furniture=True)
            eng.rebuild_registry(); eng.furnish()
            del FAILS[:]; st = t.Commit()
            if st == DB.TransactionStatus.Committed: doc.Save(); eng.out("COMMIT OK")
            else: eng.out("ROLLBACK POR FALLO DE REVIT:", str(st), " | ".join(FAILS) or "(sin mensaje)")
        except Exception as e:
            import traceback; t.RollBack(); eng.out("ROLLBACK", str(e), traceback.format_exc()[-1500:])
    return "\n".join(eng.log)
