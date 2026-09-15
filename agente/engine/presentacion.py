# -*- coding: utf-8 -*-
"""Lamina de presentacion de una planta al estilo "render cenital arquitectonico":
   suelos, muros, agua, sombras y vegetacion generados aqui; el mobiliario real sale de una vista 3D cenital de Revit exportada
   SIN suelos (capa de mobiliario sobre fondo blanco). Dos estilos: 'claro' (muros blancos, madera clara, fondo gris perla,
   cotas finas) y 'oscuro' (marmol oscuro, agua luminosa, fondo carbon).
Uso: /usr/bin/python3 presentacion.py <capa_mobiliario.png> <built/opNN.json> <built/opNN_elems.json> "<titulo>" <salida.png> [claro|oscuro]
Calibracion: la caja de contenido del render (muros perimetrales) = cara exterior del muro (eje +- 0.115)."""
import sys, json, io, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np

FONT_DIR = "C:/Windows/Fonts/" if sys.platform == "win32" else "/mnt/c/Windows/Fonts/"
def font(name, size):
    for f in (name, "arial.ttf"):
        try: return ImageFont.truetype(FONT_DIR + f, int(size))
        except Exception: pass
    return ImageFont.load_default()

ACCENTS = {"teal": (0, 150, 140), "naranja": (235, 120, 30), "marron": (150, 118, 95), "blanco": (235, 232, 225), "dorado": (190, 160, 90)}
STYLES = {
    "grafico": dict(bg=(40, 44, 50), wall=(0, 150, 140), wall_edge=None, volumen=0.7, wall_in=(0, 150, 140), win=(230, 230, 230), door=(230, 230, 230),
                    txt=(240, 240, 240), dim=(200, 200, 200), title=(225, 225, 225), label_bg=None,
                    wood=(52, 56, 62), wood_seam=(52, 56, 62), stone=(52, 56, 62), stone_seam=(52, 56, 62), grass=(50, 62, 56),
                    pav=(48, 52, 58), water=(30, 90, 130), water_hi=(90, 170, 210), leaf=(118, 132, 118), shadow=150),
    "claro": dict(bg=(236, 236, 234), wall=(250, 250, 250), wall_edge=(120, 118, 114), volumen=1.0, wall_in=(246, 246, 246), win=(120, 170, 200), door=(60, 60, 60),
                  txt=(40, 40, 40), dim=(60, 60, 60), title=(35, 35, 35), label_bg=None,
                  wood=(204, 171, 122), wood_seam=(150, 118, 78), stone=(196, 194, 188), stone_seam=(160, 158, 152), grass=(118, 150, 82),
                  pav=(178, 176, 172), water=(72, 160, 205), water_hi=(190, 230, 245), leaf=(58, 108, 52), shadow=90),
    "oscuro": dict(bg=(38, 40, 44), wall=(24, 24, 26), wall_edge=(150, 140, 120), volumen=0.8, wall_in=(30, 30, 32), win=(150, 190, 215), door=(210, 200, 180),
                   txt=(235, 230, 220), dim=(200, 195, 185), title=(235, 230, 220), label_bg=None,
                   wood=(70, 56, 44), wood_seam=(45, 36, 28), stone=(58, 56, 54), stone_seam=(40, 39, 38), grass=(48, 70, 40),
                   pav=(52, 52, 54), water=(20, 120, 190), water_hi=(140, 220, 250), leaf=(60, 110, 55), shadow=140),
}

def main():
    render, spec_path, elems_path, title, out = sys.argv[1:6]
    mode = sys.argv[6] if len(sys.argv) > 6 else "claro"
    style = dict(STYLES[mode]); dark = mode in ("oscuro", "grafico"); grafico = mode == "grafico"
    if grafico and len(sys.argv) > 7:
        acc = ACCENTS.get(sys.argv[7], ACCENTS["teal"]); style["wall"] = acc; style["wall_in"] = acc
        if sys.argv[7] == "marron": style["bg"] = (92, 62, 44); style["wood"] = style["stone"] = style["pav"] = (74, 50, 36); style["wood_seam"] = style["stone_seam"] = (74, 50, 36); style["grass"] = (70, 60, 40)
        if sys.argv[7] == "naranja": style["bg"] = (46, 62, 84); style["wood"] = style["stone"] = style["pav"] = (40, 52, 70); style["wood_seam"] = style["stone_seam"] = (40, 52, 70); style["grass"] = (42, 60, 66)
    brand = sys.argv[8] if len(sys.argv) > 8 else u""
    spec = json.load(io.open(spec_path, encoding="utf-8"))
    elems = json.load(io.open(elems_path, encoding="utf-8")) if elems_path != "-" else {}
    W, H = spec.get("size", [12, 8]); rooms = spec["rooms"]; opens = spec.get("open", []); doors = spec.get("doors", [])
    im = Image.open(render).convert("RGB")
    # ---- calibracion con los muros del render (cara exterior del perimetro)
    full = np.array(im).astype(np.int16)
    # color de fondo del render = color mas frecuente (el blanco de la vista); la esquina no sirve porque el muro de cerca llega al borde
    q = (full[::4, ::4] // 8).reshape(-1, 3).astype(np.int64); keys = q[:, 0] * 4096 + q[:, 1] * 64 + q[:, 2]   # int64: en int16 desbordaba
    vals, cnt = np.unique(keys, return_counts=True); k = vals[cnt.argmax()]
    bgc = np.array([(k // 4096) * 8 + 4, ((k // 64) % 64) * 8 + 4, (k % 64) * 8 + 4], np.int16)
    diff = np.abs(full - bgc[None, None, :]).max(2)
    m = diff > 28
    ys, xs = np.where(m); x0p, x1p, y0p, y1p = xs.min(), xs.max(), ys.min(), ys.max()
    t = 0.115
    s = ((x1p - x0p) / float(W + 2 * t) + (y1p - y0p) / float(H + 2 * t)) / 2.0
    ML, MT, MR, MB = int(2.9 * s), int(2.6 * s), int(2.9 * s), int(4.3 * s)
    cw, ch = int((W + 2 * t) * s) + ML + MR, int((H + 2 * t) * s) + MT + MB
    def P(x, y): return (ML + (x + t) * s, MT + (H + t - y) * s)
    def R(x0, y0, x1, y1):
        ax, ay = P(x0, y1); bx, by = P(x1, y0); return [int(ax), int(ay), int(math.ceil(bx)), int(math.ceil(by))]
    rs = np.random.RandomState(11)
    canvas = Image.new("RGB", (cw, ch), style["bg"])
    noise = rs.normal(0, 4, (ch, cw, 1)).repeat(3, 2)
    canvas = Image.fromarray(np.clip(np.array(canvas).astype(np.int16) + noise, 0, 255).astype(np.uint8))
    zone = {}
    for r in rooms: zone.setdefault(r[0], r[1])
    def room_at(x, y):
        for r in rooms:
            if r[2] - 1e-6 <= x <= r[4] + 1e-6 and r[3] - 1e-6 <= y <= r[5] + 1e-6: return r
        return None
    built = [r for r in rooms if r[1] != "void"]
    # ---- sombra del volumen sobre el fondo
    sh = Image.new("L", (cw, ch), 0); dsh = ImageDraw.Draw(sh)
    for r in built: dsh.rectangle(R(r[2], r[3], r[4], r[5]), fill=style["shadow"])
    sh = ImageChops.offset(sh, int(0.35 * s), int(0.35 * s)).filter(ImageFilter.GaussianBlur(0.45 * s))
    canvas.paste(Image.new("RGB", (cw, ch), (0, 0, 0) if not dark else (5, 5, 8)), (0, 0), sh)
    # ---- suelos por estancia (texturas procedurales)
    def tex_wood(box, horizontal=True):
        x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
        arr = np.zeros((h_, w_, 3), np.float32) + np.array(style["wood"], np.float32)
        plank = max(4, int(0.14 * s)); L = max(10, int(1.2 * s))
        grain = rs.normal(0, 5, (h_, w_, 1)).repeat(3, 2)
        arr += grain
        if horizontal:
            for j in range(0, h_, plank):
                arr[j:j + plank] += rs.uniform(-12, 12)
                arr[j:j + 1] = style["wood_seam"]
                off = rs.randint(0, L)
                for i in range(off, w_, L): arr[j:j + plank, i:i + 1] = style["wood_seam"]
        else:
            for i in range(0, w_, plank):
                arr[:, i:i + plank] += rs.uniform(-12, 12)
                arr[:, i:i + 1] = style["wood_seam"]
                off = rs.randint(0, L)
                for j in range(off, h_, L): arr[j:j + 1, i:i + plank] = style["wood_seam"]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    def tex_stone(box, tile=0.6):
        x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
        arr = np.zeros((h_, w_, 3), np.float32) + np.array(style["stone"], np.float32)
        arr += rs.normal(0, 6, (h_, w_, 1)).repeat(3, 2)
        # vetas suaves (marmol) en el estilo oscuro
        if dark and not grafico:
            # vetas de marmol: lineas finas y sinuosas (no manchas: antes salian como elipses grises)
            yy, xx = np.mgrid[0:h_, 0:w_]
            v = np.sin(xx / (0.9 * s) + yy / (1.7 * s) + rs.uniform(0, 6)) * np.sin(yy / (0.5 * s) - xx / (2.3 * s))
            arr += (np.abs(v - 0.55) < 0.012)[:, :, None] * 22
        tp = max(6, int(tile * s))
        for j in range(0, h_, tp): arr[j:j + 1] = style["stone_seam"]
        for i in range(0, w_, tp): arr[:, i:i + 1] = style["stone_seam"]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    def tex_flat(box, col, sigma=6):
        x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
        arr = np.zeros((h_, w_, 3), np.float32) + np.array(col, np.float32) + rs.normal(0, sigma, (h_, w_, 1)).repeat(3, 2)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    def tex_grass(box):
        x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
        arr = np.zeros((h_, w_, 3), np.float32) + np.array(style["grass"], np.float32)
        n = rs.normal(0, 14, (h_, w_)); n = np.array(Image.fromarray(np.clip(n + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) - 128
        arr[:, :, 1] += n * 1.2; arr[:, :, 0] += n * 0.5; arr[:, :, 2] += n * 0.3
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    def tex_water(box):
        x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
        yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32) / s
        c = np.zeros((h_, w_), np.float32)
        for k in range(7):
            fx, fy, ph = rs.uniform(5.0, 11.0), rs.uniform(5.0, 11.0), rs.uniform(0, 6.28)
            c += np.abs(np.sin(xx * fx + np.sin(yy * fy * 0.6 + ph) * 1.1 + ph))
        c = c / 7.0; c = np.clip((c - 0.66) * 4.5, 0, 1) ** 1.6
        base = np.array(style["water"], np.float32); hi = np.array(style["water_hi"], np.float32)
        arr = base[None, None, :] * (1 - c[:, :, None]) + hi[None, None, :] * c[:, :, None]
        # fondo mas oscuro hacia el centro (profundidad)
        d2 = ((xx - xx.max() / 2) / max(xx.max(), 1)) ** 2 + ((yy - yy.max() / 2) / max(yy.max(), 1)) ** 2
        arr *= (1.0 - 0.25 * np.clip(1 - d2 * 4, 0, 1))[:, :, None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    for r in built:
        n, z = r[0], r[1]; box = R(r[2], r[3], r[4], r[5])
        if n.startswith(u"Piscina"): tex = None
        elif n.startswith(u"Jard"): tex = tex_grass(box)
        elif n.startswith(u"Marquesina"): tex = tex_flat(box, style["pav"], 5)
        elif z == "ext" or n.startswith((u"Baño", u"Medio", u"Lavadero", u"Cuarto")): tex = tex_stone(box, 0.6 if not dark else 0.9)
        elif n.startswith(u"Escalera"): tex = tex_flat(box, style["stone"], 4)
        else: tex = tex_wood(box, horizontal=(r[4] - r[2]) >= (r[5] - r[3]))
        if tex is None:
            import simbolos as _sb
            if grafico: canvas.paste(tex_flat(box, style["pav"], 4), (box[0], box[1]))
            _sb.water(canvas, box, s, mode, rs)
        else: canvas.paste(tex, (box[0], box[1]))
    d = ImageDraw.Draw(canvas)
    # ---- mobiliario real: capa de Revit (fondo blanco) con sombra suave
    layer = im.crop((x0p, y0p, x1p + 1, y1p + 1)).resize((int((W + 2 * t) * s), int((H + 2 * t) * s)))
    la = np.array(layer); mask = (np.abs(la.astype(np.int16) - bgc[None, None, :]).max(2) > 28)
    # el render no aporta muros ni carpinteria (se dibujan aqui): se borran de la mascara las bandas de muro (+5 cm) y las cajas de puertas y ventanas
    wm = Image.new("L", layer.size, 0); dw = ImageDraw.Draw(wm)
    def RL(x0, y0, x1, y1):      # rectangulo en coordenadas de la capa
        return [int((x0 + t) * s), int((H + t - y1) * s), int(math.ceil((x1 + t) * s)), int(math.ceil((H + t - y0) * s))]
    for x1_, y1_, x2_, y2_ in [(q[2], q[3], q[4], q[5]) for q in rooms]:
        pass
    for r_ in rooms:
        for (xa, ya, xb, yb) in ((r_[2], r_[3], r_[2], r_[5]), (r_[4], r_[3], r_[4], r_[5]), (r_[2], r_[3], r_[4], r_[3]), (r_[2], r_[5], r_[4], r_[5])):
            if xa == xb: dw.rectangle(RL(xa - 0.17, ya, xa + 0.17, yb), fill=255)
            else: dw.rectangle(RL(xa, ya - 0.17, xb, ya + 0.17), fill=255)
    for e_ in elems.get("doors", []) + elems.get("windows", []):
        bx0, by0, bx1, by1 = e_["bbox"]; dw.rectangle(RL(bx0 - 0.05, by0 - 0.05, bx1 + 0.05, by1 + 0.05), fill=255)
    for e_ in elems.get("plumbing", []):      # sanitarios: en 3D salen con cromo y sombras negras; se sustituyen por su simbolo 2D
        bx0, by0, bx1, by1 = e_["bbox"]; dw.rectangle(RL(bx0 - 0.03, by0 - 0.03, bx1 + 0.03, by1 + 0.03), fill=255)
    mask = mask & (np.array(wm) == 0)
    # caras cortadas de tabiques que el render pinta en amarillo saturado (no es mobiliario)
    yellow = (la[:, :, 0] > 200) & (la[:, :, 1] > 170) & (la[:, :, 2] < 90) & ((la[:, :, 0].astype(np.int16) - la[:, :, 2]) > 150)
    mask = mask & (~yellow)
    # el mobiliario con simbolo propio (simbolos.py) no se toma del render 3D: la capa 3D queda solo para familias sin simbolo
    import simbolos
    furn = elems.get("furniture", [])
    sym_boxes = [q["bbox"] for q in furn if simbolos.kind_of(q["fam"]) is not None or q["fam"].startswith(("3d_flower", "M_RPC", "CAR_"))]   # macetas/arboles/coches: manchas RPC, se dibujan aparte
    for bx0, by0, bx1, by1 in sym_boxes: dw.rectangle(RL(bx0 - 0.03, by0 - 0.03, bx1 + 0.03, by1 + 0.03), fill=255)
    # la escalera del render se sustituye por el dibujo de peldanos
    for st_ in elems.get("stairs", []):
        for q in st_["runs"] + st_["landings"]:
            bx0, by0, bx1, by1 = q["bbox"]; dw.rectangle(RL(bx0, by0, bx1, by1), fill=255)
    mask = mask & (np.array(wm) == 0)
    # las lineas de muros del render se tapan con los muros dibujados; la mascara sirve para mobiliario, sanitarios, escalera y carpinteria
    mk = Image.fromarray((mask * 255).astype(np.uint8))
    shadow = ImageChops.offset(mk, int(0.06 * s), int(0.06 * s)).filter(ImageFilter.GaussianBlur(0.07 * s)).point(lambda v: int(v * (0.45 if not dark else 0.7)))
    canvas.paste(Image.new("RGB", layer.size, (0, 0, 0)), (ML, MT), shadow)
    if grafico:
        # mobiliario como dibujo de lineas blancas (bordes del render) con relleno tenue
        g = layer.convert("L"); edges = g.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(3))
        edges = Image.fromarray(np.array(edges) * mask.astype(np.uint8))
        fill_col = tuple(min(255, c + 22) for c in style["wood"])
        canvas.paste(Image.new("RGB", layer.size, fill_col), (ML, MT), mk)
        canvas.paste(Image.new("RGB", layer.size, (225, 225, 225)), (ML, MT), edges)
    else:
        if dark:
            # en el estilo oscuro el mobiliario se oscurece un poco para integrarse
            la2 = np.clip(la.astype(np.float32) * 0.78 + 8, 0, 255).astype(np.uint8); layer = Image.fromarray(la2)
        canvas.paste(layer, (ML, MT), mk)
    # ---- libreria propia de simbolos de mobiliario (camas, sofas, mesas, armarios, cocina...) orientados con la instancia de Revit
    d = ImageDraw.Draw(canvas); n_sym = 0
    for i_, q in enumerate(furn):
        k_ = simbolos.kind_of(q["fam"]); bx0, by0, bx1, by1 = q["bbox"]
        if k_ == "bed":
            # alfombra bajo la cama: sobresale 0.5 a los lados y 0.7 a los pies (lado opuesto al cabecero)
            fx_, fy_ = q["facing"]; sg = simbolos.back_sign(q["fam"]); hx, hy = fx_ * sg, fy_ * sg
            ex0, ey0, ex1, ey1 = bx0 - 0.5, by0 - 0.5, bx1 + 0.5, by1 + 0.5
            if abs(hx) > 0.5: ex0, ex1 = (bx0 - 0.7, bx1 + 0.15) if hx > 0 else (bx0 - 0.15, bx1 + 0.7)
            else: ey0, ey1 = (by0 - 0.7, by1 + 0.15) if hy > 0 else (by0 - 0.15, by1 + 0.7)
            rm_ = room_at((bx0 + bx1) / 2.0, (by0 + by1) / 2.0)
            if rm_: ex0, ey0, ex1, ey1 = max(ex0, rm_[2] + 0.15), max(ey0, rm_[3] + 0.15), min(ex1, rm_[4] - 0.15), min(ey1, rm_[5] - 0.15)
            simbolos.rug(canvas, (ex0, ey0, ex1, ey1), P, R, s, mode, seed=i_)
        elif k_ == "sofa":
            # alfombra bajo sofa + mesa de centro mas cercana
            cts = [c_ for c_ in furn if simbolos.kind_of(c_["fam"]) == "coffee_table"]
            near = min(cts, key=lambda c_: math.hypot((c_["bbox"][0] + c_["bbox"][2]) / 2 - (bx0 + bx1) / 2, (c_["bbox"][1] + c_["bbox"][3]) / 2 - (by0 + by1) / 2)) if cts else None
            if near and math.hypot((near["bbox"][0] + near["bbox"][2]) / 2 - (bx0 + bx1) / 2, (near["bbox"][1] + near["bbox"][3]) / 2 - (by0 + by1) / 2) < 2.5:
                ux0, uy0, ux1, uy1 = min(bx0, near["bbox"][0]) - 0.35, min(by0, near["bbox"][1]) - 0.35, max(bx1, near["bbox"][2]) + 0.35, max(by1, near["bbox"][3]) + 0.35
                rm_ = room_at((bx0 + bx1) / 2.0, (by0 + by1) / 2.0)
                if rm_: ux0, uy0, ux1, uy1 = max(ux0, rm_[2] + 0.15), max(uy0, rm_[3] + 0.15), min(ux1, rm_[4] - 0.15), min(uy1, rm_[5] - 0.15)
                simbolos.rug(canvas, (ux0, uy0, ux1, uy1), P, R, s, mode, seed=i_ + 50)
    d = ImageDraw.Draw(canvas)
    for q in sorted(furn, key=lambda q: -(q["bbox"][2] - q["bbox"][0]) * (q["bbox"][3] - q["bbox"][1])):   # grandes primero, sillas encima
        k_ = simbolos.kind_of(q["fam"])
        if k_ is None: continue
        if k_ == "counter":
            if simbolos.draw_counter(canvas, d, q, None, P, R, s, mode): n_sym += 1
            d = ImageDraw.Draw(canvas); continue
        if simbolos.place(canvas, k_, q["fam"], q["bbox"], q["facing"], q.get("hand", [1, 0]), P, s, mode): n_sym += 1
    d = ImageDraw.Draw(canvas)
    # todo lo que no sea estancia construida (vacios, cerca del nivel de abajo vista desde arriba) vuelve al color de fondo
    keep = Image.new("L", (cw, ch), 0); dk = ImageDraw.Draw(keep)
    for r in built: dk.rectangle(R(r[2] - 0.13, r[3] - 0.13, r[4] + 0.13, r[5] + 0.13), fill=255)
    bgimg = Image.fromarray(np.clip(np.array(Image.new("RGB", (cw, ch), style["bg"])).astype(np.int16) + rs.normal(0, 4, (ch, cw, 1)).repeat(3, 2), 0, 255).astype(np.uint8))
    canvas.paste(bgimg, (0, 0), ImageChops.invert(keep))
    # y se vuelve a poner la sombra del volumen fuera de lo construido
    canvas.paste(Image.new("RGB", (cw, ch), (0, 0, 0) if not dark else (5, 5, 8)), (0, 0), Image.fromarray(np.array(sh) * (np.array(keep) == 0)))
    d = ImageDraw.Draw(canvas)
    d = ImageDraw.Draw(canvas)
    # ---- muros
    def in_seg(lst, o, c, lo, hi):
        for x1, y1, x2, y2 in lst:
            if o == "v" and abs(x1 - x2) < 1e-6 and abs(x1 - c) < 1e-6 and min(y1, y2) - 1e-6 <= lo and hi <= max(y1, y2) + 1e-6: return True
            if o == "h" and abs(y1 - y2) < 1e-6 and abs(y1 - c) < 1e-6 and min(x1, x2) - 1e-6 <= lo and hi <= max(x1, x2) + 1e-6: return True
        return False
    xs_ = sorted(set([0.0, W] + [r[2] for r in rooms] + [r[4] for r in rooms] + [v for q in opens + doors for v in (q[0], q[2])]))
    ys_ = sorted(set([0.0, H] + [r[3] for r in rooms] + [r[5] for r in rooms] + [v for q in opens + doors for v in (q[1], q[3])]))
    segs = []
    for c in xs_:
        for lo, hi in zip(ys_[:-1], ys_[1:]):
            mid = (lo + hi) / 2.0
            segs.append(("v", c, lo, hi, kind(room_at(c - 0.05, mid), room_at(c + 0.05, mid), in_seg(opens, "v", c, lo, hi), in_seg(doors, "v", c, lo, hi))))
    for c in ys_:
        for lo, hi in zip(xs_[:-1], xs_[1:]):
            mid = (lo + hi) / 2.0
            segs.append(("h", c, lo, hi, kind(room_at(mid, c - 0.05), room_at(mid, c + 0.05), in_seg(opens, "h", c, lo, hi), in_seg(doors, "h", c, lo, hi))))
    edge_w = max(1, int(0.018 * s))
    # muros como UNA sola forma: union de todos los tramos (cada uno prolongado medio espesor para cerrar las esquinas)
    # y un unico contorno alrededor de la union; asi no hay cortes en esquinas ni en encuentros en T
    wall_mask = Image.new("L", (cw, ch), 0); dwm = ImageDraw.Draw(wall_mask)
    for o, c, lo, hi, k in segs:
        if k is None or k == "rail": continue
        th = {"ext": 0.23, "int": 0.10, "fence": 0.23}[k]
        box = R(c - th / 2, lo - th / 2, c + th / 2, hi + th / 2) if o == "v" else R(lo - th / 2, c - th / 2, hi + th / 2, c + th / 2)
        dwm.rectangle(box, fill=255)
    for o, c, lo, hi, k in segs:
        if k != "rail": continue
        box = R(c - 0.025, lo, c + 0.025, hi) if o == "v" else R(lo, c - 0.025, hi, c + 0.025)
        d.rectangle(box, fill=style["wall_edge"] or style["win"])
    # ---- efecto de volumen de los muros (planta 3D): oclusion en la base, sombra proyectada abajo-derecha y canto inferior-derecho
    vol = style.get("volumen", 1.0)
    if vol > 0:
        ao = wall_mask.filter(ImageFilter.MaxFilter(2 * int(0.10 * s) + 1)).filter(ImageFilter.GaussianBlur(0.14 * s)).point(lambda v: int(v * 0.30 * vol))
        canvas.paste(Image.new("RGB", (cw, ch), (0, 0, 0)), (0, 0), ao)
        cast = ImageChops.offset(wall_mask, int(0.16 * s), int(0.16 * s)).filter(ImageFilter.GaussianBlur(0.07 * s)).point(lambda v: int(v * 0.42 * vol))
        canvas.paste(Image.new("RGB", (cw, ch), (0, 0, 0)), (0, 0), cast)
        lip = max(2, int(0.035 * s))
        wc = style["wall"]
        lip_col = tuple(max(0, int(c * 0.72)) for c in wc) if sum(wc) > 300 else tuple(min(255, int(c * 1.6 + 30)) for c in wc)
        canvas.paste(Image.new("RGB", (cw, ch), lip_col), (0, 0), ImageChops.offset(wall_mask, lip, lip))
    canvas.paste(Image.new("RGB", (cw, ch), style["wall"]), (0, 0), wall_mask)
    if vol > 0 and sum(style["wall"]) > 300:
        # cara superior con luz de arriba-izquierda: un velo blanco muy suave en el borde superior-izquierdo del muro
        hi = ImageChops.subtract(wall_mask, ImageChops.offset(wall_mask, max(1, lip // 2), max(1, lip // 2))).point(lambda v: int(v * 0.5))
        canvas.paste(Image.new("RGB", (cw, ch), (255, 255, 255)), (0, 0), hi)
    def draw_wall_outline():
        if not style["wall_edge"]: return
        er = wall_mask.filter(ImageFilter.MinFilter(2 * edge_w + 1))
        edge = ImageChops.subtract(wall_mask, er)
        canvas.paste(Image.new("RGB", (cw, ch), style["wall_edge"]), (0, 0), edge)
    # ---- sanitarios en simbolo 2D: capa HLR exportada de Revit (mismo encuadre que la capa 3D), calibrada por sus muros
    import os, glob as _glob
    sdir = os.path.dirname(os.path.abspath(render)); tag = "N2" if "N2" in os.path.basename(render) else "N1"
    sfiles = _glob.glob(os.path.join(sdir, "MCP_sanitarios_%s*.png" % tag))
    if sfiles and elems.get("plumbing"):
        sim = Image.open(sfiles[0]).convert("RGB"); sa = np.array(sim).astype(np.int16)
        sbg = np.median(sa[:30, :30].reshape(-1, 3), axis=0); sl = np.abs(sa - sbg[None, None, :]).max(2) > 40
        sys_, sxs_ = np.where(sl); sx0, sx1, sy0, sy1 = sxs_.min(), sxs_.max(), sys_.min(), sys_.max()
        # el contenido (muros perimetrales) cubre lo mismo que la capa 3D: se reescala a la caja del lienzo
        lines_img = Image.fromarray((sl * 255).astype(np.uint8)).crop((sx0, sy0, sx1 + 1, sy1 + 1)).resize((int((W + 2 * t) * s), int((H + 2 * t) * s)), Image.LANCZOS)
        fix_col = (56, 56, 56) if not dark else (225, 225, 225); fill_col = (248, 248, 246) if not dark else (172, 172, 174)
        for e_ in elems["plumbing"]:
            bx0, by0, bx1, by1 = e_["bbox"]
            # margen generoso (0.12): el trazo 2D de la familia sobresale de la caja 3D (el lavabo salia cortado)
            box = [int((bx0 - 0.12 + t) * s), int((H + t - by1 - 0.12) * s), int(math.ceil((bx1 + 0.12 + t) * s)), int(math.ceil((H + t - by0 + 0.12) * s))]
            piece = lines_img.crop(box).point(lambda v: 255 if v > 90 else 0)
            # quitar de la pieza las lineas de muro que entren en el margen (bandas de 0.3 m a lo largo de los muros de la estancia)
            rm_ = room_at((bx0 + bx1) / 2.0, (by0 + by1) / 2.0)
            if rm_ is not None:
                pd_ = ImageDraw.Draw(piece)
                for (xa, ya, xb, yb) in ((rm_[2], rm_[3], rm_[2], rm_[5]), (rm_[4], rm_[3], rm_[4], rm_[5]), (rm_[2], rm_[3], rm_[4], rm_[3]), (rm_[2], rm_[5], rm_[4], rm_[5])):
                    if xa == xb: rb = [int((xa - 0.16 + t) * s) - box[0], 0, int((xa + 0.16 + t) * s) - box[0], piece.size[1]]
                    else: rb = [0, int((H + t - ya - 0.16) * s) - box[1], piece.size[0], int((H + t - ya + 0.16) * s) - box[1]]
                    pd_.rectangle(rb, fill=0)
            # cuerpo = interior de las lineas cerradas: cierre morfologico (las lineas finas dejan huecos), relleno desde fuera, apertura
            kclose = max(3, int(0.05 * s) | 1)
            closed = piece.filter(ImageFilter.MaxFilter(kclose))
            bd = Image.new("L", (piece.size[0] + 2, piece.size[1] + 2), 255); bd.paste(closed, (1, 1))
            ImageDraw.floodfill(bd, (0, 0), 0); bd = bd.crop((1, 1, piece.size[0] + 1, piece.size[1] + 1)).filter(ImageFilter.MinFilter(kclose))
            px, py = ML + box[0], MT + box[1]
            canvas.paste(Image.new("RGB", bd.size, fill_col), (px, py), bd)
            canvas.paste(Image.new("RGB", piece.size, fix_col), (px, py), piece)
        d = ImageDraw.Draw(canvas)
    # ---- escaleras: descansos, peldanos y flecha de subida (el render no las muestra bien y a este nivel pueden quedar bajo la caja)
    tread_col = style["wall_edge"] or (200, 200, 200); stair_fill = tuple(min(255, c + 12) for c in style["stone"])
    for st_ in elems.get("stairs", []):
        if not (-3.5 <= st_.get("base_z", 0) <= 0.5): continue     # solo la escalera que arranca en este nivel o llega a el
        for q in st_["landings"]:
            bx0, by0, bx1, by1 = q["bbox"]; d.rectangle(R(bx0, by0, bx1, by1), fill=stair_fill, outline=tread_col, width=edge_w)
        for q in st_["runs"]:
            bx0, by0, bx1, by1 = q["bbox"]; n_ = max(2, int(q.get("risers") or 9))
            d.rectangle(R(bx0, by0, bx1, by1), fill=stair_fill, outline=tread_col, width=edge_w)
            p0, p1 = q.get("p0"), q.get("p1")
            along_y = (abs(p1[1] - p0[1]) >= abs(p1[0] - p0[0])) if (p0 and p1) else ((by1 - by0) >= (bx1 - bx0))
            if along_y:
                for k in range(1, n_):
                    yk = by0 + (by1 - by0) * k / float(n_); d.line([P(bx0, yk), P(bx1, yk)], fill=tread_col, width=edge_w)
            else:
                for k in range(1, n_):
                    xk = bx0 + (bx1 - bx0) * k / float(n_); d.line([P(xk, by0), P(xk, by1)], fill=tread_col, width=edge_w)
            if p0 and p1:
                # flecha de subida por el eje del tramo
                a0, a1 = P(*p0), P(*p1)
                d.line([a0, a1], fill=tread_col, width=edge_w)
                ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0]); L_ = 0.18 * s
                d.polygon([a1, (a1[0] - L_ * math.cos(ang - 0.4), a1[1] - L_ * math.sin(ang - 0.4)), (a1[0] - L_ * math.cos(ang + 0.4), a1[1] - L_ * math.sin(ang + 0.4))], fill=tread_col)
    # ---- ventanas: doble linea de vidrio
    win_lines = []
    for w in elems.get("windows", []):
        if "pt" in w:
            x, y = w["pt"]; fx, fy = w["facing"]; ax, ay = -fy, fx        # eje del muro
            bx0, by0, bx1, by1 = w["bbox"]; wdt = (bx1 - bx0) if abs(fx) < 0.5 else (by1 - by0)   # ancho real = caja a lo largo del muro (el parametro de tipo no es fiable)
            xa, ya, xb, yb = x - ax * wdt / 2.0, y - ay * wdt / 2.0, x + ax * wdt / 2.0, y + ay * wdt / 2.0
        else:
            bx0, by0, bx1, by1 = w["bbox"]
            if bx1 - bx0 > by1 - by0: xa, ya, xb, yb = bx0, (by0 + by1) / 2.0, bx1, (by0 + by1) / 2.0; fx, fy = 0.0, 1.0
            else: xa, ya, xb, yb = (bx0 + bx1) / 2.0, by0, (bx0 + bx1) / 2.0, by1; fx, fy = 1.0, 0.0
        # hueco en el muro (color de muro, sin borde) y tres lineas: dos caras de vidrio y el eje
        if abs(fx) < 0.5: d.rectangle(R(min(xa, xb), ya - 0.115, max(xa, xb), ya + 0.115), fill=style["wall"])
        else: d.rectangle(R(xa - 0.115, min(ya, yb), xa + 0.115, max(ya, yb)), fill=style["wall"])
        win_lines.append((xa, ya, xb, yb, fx, fy))
    # correderas: vano abierto entre una estancia interior y una exterior -> puerta corredera de vidrio (dos hojas desfasadas)
    slide_lines = []
    for x1_, y1_, x2_, y2_ in opens:
        mx, my = (x1_ + x2_) / 2.0, (y1_ + y2_) / 2.0
        vert = abs(x1_ - x2_) < 1e-6
        a_, b_ = (room_at(mx - 0.05, my), room_at(mx + 0.05, my)) if vert else (room_at(mx, my - 0.05), room_at(mx, my + 0.05))
        if a_ is None or b_ is None: continue
        if not ((a_[1] == "ext") != (b_[1] == "ext")): continue
        L_ = abs(y2_ - y1_) if vert else abs(x2_ - x1_)
        lo_, hi_ = (min(y1_, y2_), max(y1_, y2_)) if vert else (min(x1_, x2_), max(x1_, x2_))
        c_ = x1_ if vert else y1_
        if vert: d.rectangle(R(c_ - 0.115, lo_, c_ + 0.115, hi_), fill=style["wall"])
        else: d.rectangle(R(lo_, c_ - 0.115, hi_, c_ + 0.115), fill=style["wall"])
        slide_lines.append((vert, c_, lo_, hi_, L_))
    # contorno unico de los muros (despues de abrir ventanas y correderas), y encima el vidrio
    draw_wall_outline(); d = ImageDraw.Draw(canvas)
    for xa, ya, xb, yb, fx, fy in win_lines:
        for off in (-0.06, 0.0, 0.06):
            d.line([P(xa + fx * off, ya + fy * off), P(xb + fx * off, yb + fy * off)], fill=style["win"], width=edge_w if off else max(1, edge_w // 2 + 1))
        for (qx, qy) in ((xa, ya), (xb, yb)):
            d.line([P(qx - fx * 0.115, qy - fy * 0.115), P(qx + fx * 0.115, qy + fy * 0.115)], fill=style["wall_edge"] or style["win"], width=edge_w)
    if not grafico:
        cur_col = (150, 148, 144) if not dark else (170, 165, 155)
        for xa, ya, xb, yb, fx, fy in win_lines:
            mx, my = (xa + xb) / 2.0, (ya + yb) / 2.0
            rin = room_at(mx - fx * 0.3, my - fy * 0.3) or room_at(mx + fx * 0.3, my + fy * 0.3)
            if rin is None or rin[1] not in ("privado", "social"): continue
            sgn = -1 if room_at(mx - fx * 0.3, my - fy * 0.3) is rin else 1        # hacia dentro de la estancia
            off = 0.13; L_ = math.hypot(xb - xa, yb - ya); ax_, ay_ = (xb - xa) / L_, (yb - ya) / L_
            pts = []
            for k in range(0, int(L_ * s) + 1, max(2, int(0.015 * s))):
                t_ = k / float(s); wv = 0.04 * math.sin(t_ / 0.07)
                px_, py_ = xa + ax_ * t_ + fx * sgn * (off + wv), ya + ay_ * t_ + fy * sgn * (off + wv)
                pts.append(P(px_, py_))
            if len(pts) > 1: d.line(pts, fill=cur_col, width=max(1, int(0.014 * s)))
    for vert, c_, lo_, hi_, L_ in slide_lines:
        for off, (p0, p1) in ((-0.045, (lo_, lo_ + L_ * 0.52)), (0.045, (hi_ - L_ * 0.52, hi_))):
            if vert: d.line([P(c_ + off, p0), P(c_ + off, p1)], fill=style["win"], width=max(2, int(0.03 * s)))
            else: d.line([P(p0, c_ + off), P(p1, c_ + off)], fill=style["win"], width=max(2, int(0.03 * s)))
    # ---- puertas: hoja + arco
    for dr in elems.get("doors", []):
        x, y = dr["pt"]; wdt = dr["width"]; fx, fy = dr["facing"]; hx, hy = dr["hand"]
        bx, by = x - hx * wdt / 2.0, y - hy * wdt / 2.0
        ex, ey = bx + fx * wdt, by + fy * wdt
        d.line([P(bx, by), P(ex, ey)], fill=style["door"], width=max(2, int(0.04 * s)))
        a0 = math.degrees(math.atan2(-fy, fx)); a1 = math.degrees(math.atan2(-hy, hx))
        cx, cy = P(bx, by); rad = wdt * s
        lo_a, hi_a = sorted([a0, a1])
        if hi_a - lo_a > 180: lo_a, hi_a = hi_a, lo_a + 360
        d.arc([cx - rad, cy - rad, cx + rad, cy + rad], lo_a, hi_a, fill=style["door"], width=edge_w)
    occ = Image.new("L", (cw, ch), 0); occ.paste(mk, (ML, MT)); docc = ImageDraw.Draw(occ)
    for q in furn: docc.rectangle(R(*q["bbox"]), fill=255)
    for q in elems.get("plumbing", []): docc.rectangle(R(*q["bbox"]), fill=255)
    for st_ in elems.get("stairs", []):
        for q in st_["runs"]: docc.rectangle(R(*q["bbox"]), fill=255)      # la etiqueta de la escalera va al descanso, no sobre los peldanos
    # ---- coches, arboles y plantas
    # coches: sprite del dibujo en planta de la familia de Revit (assets/car_top_*.png, frente hacia +Y), escalado a la caja real
    import os
    adir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    car_lines = Image.open(os.path.join(adir, "car_top_lines.png")).convert("L") if os.path.exists(os.path.join(adir, "car_top_lines.png")) else None
    car_body = Image.open(os.path.join(adir, "car_top_body.png")).convert("L") if car_lines else None
    for c in elems.get("cars", []):
        bx0, by0, bx1, by1 = c["bbox"]; fx, fy = c["facing"]
        docc.rectangle(R(*c["bbox"]), fill=255)
        if car_lines is None: continue
        long_y = (by1 - by0) >= (bx1 - bx0)
        Lm = (by1 - by0) if long_y else (bx1 - bx0)
        sc = (Lm * s) / car_lines.size[1]
        ln = car_lines.resize((max(1, int(car_lines.size[0] * sc)), max(1, int(car_lines.size[1] * sc))), Image.LANCZOS)
        bd = car_body.resize(ln.size, Image.LANCZOS)
        # orientar: el sprite mira a +Y; facing dice hacia donde mira el coche
        ang = {(0, 1): 0, (0, -1): 180, (1, 0): -90, (-1, 0): 90}[(int(round(fx)), int(round(fy)))]
        if ang: ln = ln.rotate(ang, expand=True); bd = bd.rotate(ang, expand=True)
        cx, cy = P((bx0 + bx1) / 2.0, (by0 + by1) / 2.0); px, py = int(cx - ln.size[0] / 2), int(cy - ln.size[1] / 2)
        shp = ImageChops.offset(bd, int(0.06 * s), int(0.06 * s)).filter(ImageFilter.GaussianBlur(0.06 * s)).point(lambda v: int(v * 0.5))
        canvas.paste(Image.new("RGB", bd.size, (0, 0, 0)), (px, py), shp)
        body_col = (236, 236, 234) if not dark else ((66, 66, 68) if not grafico else None)
        if body_col: canvas.paste(Image.new("RGB", bd.size, body_col), (px, py), bd)
        line_col = (55, 55, 55) if not dark else (215, 215, 215)
        canvas.paste(Image.new("RGB", ln.size, line_col), (px, py), ln)
    d = ImageDraw.Draw(canvas)
    import simbolos as _sb
    for i_, tr in enumerate(elems.get("trees", [])):
        cx, cy = P(*tr["pt"]); rad = tr["r"] * s
        docc.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=255)
        _sb.tree(canvas, cx, cy, rad, s, mode, seed=i_ * 0.7)
    for i_, pl in enumerate(elems.get("plants", [])):
        bx0, by0, bx1, by1 = pl["bbox"]; cx, cy = P((bx0 + bx1) / 2.0, (by0 + by1) / 2.0); rr = 0.36 * s
        docc.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
        _sb.plant(canvas, cx, cy, rr, s, mode, seed=i_ * 0.9)
    d = ImageDraw.Draw(canvas)
    # ---- etiquetas: nombre en versalitas + medidas en cm
    fs = max(11, int(0.22 * s)); fn = font("arialbd.ttf", fs); fd = font("arial.ttf", fs * 0.85); fn_base, fd_base = fn, fd
    seen = set()
    for r in sorted(rooms, key=lambda q: -(q[4] - q[2]) * (q[5] - q[3])):
        n = r[0]
        if n in seen or r[1] == "void": continue
        seen.add(n)
        lab = n.upper(); dims = u"" if grafico else u"%d X %d" % (round((r[4] - r[2]) * 100), round((r[5] - r[3]) * 100))
        narrow = (r[4] - r[2]) < 1.3 and (r[5] - r[3]) > (r[4] - r[2])
        # tamano: que el nombre quepa en la pieza (piezas pequenas -> letra menor)
        avail = ((r[5] - r[3]) if narrow else (r[4] - r[2])) - 0.3
        fn_r, fd_r = fn, fd
        if d.textlength(lab, font=fn) > avail * s:
            k_ = max(0.55, avail * s / max(1.0, d.textlength(lab, font=fn))); fn_r = font("arialbd.ttf", fs * k_); fd_r = font("arial.ttf", fs * 0.85 * k_)
        # posicion: rejilla dentro de la pieza, la que menos mobiliario pisa y mas cerca del centro
        tw_ = max(d.textlength(lab, font=fn_r), d.textlength(dims, font=fd_r)) + 0.1 * s; th_ = fs * 2.4
        if narrow: tw_, th_ = th_, tw_
        occ_a = np.array(occ); best = None
        cx0, cy0 = P((r[2] + r[4]) / 2.0, (r[3] + r[5]) / 2.0)
        mg = 0.5 if min(r[4] - r[2], r[5] - r[3]) >= 2.0 else 0.3
        for gy in np.arange(r[3] + mg, r[5] - mg + 1e-6, 0.2):
            for gx in np.arange(r[2] + mg, r[4] - mg + 1e-6, 0.2):
                px, py = P(gx, gy)
                x0_, y0_, x1_, y1_ = int(px - tw_ / 2), int(py - th_ / 2), int(px + tw_ / 2), int(py + th_ / 2)
                if x0_ < P(r[2], 0)[0] or x1_ > P(r[4], 0)[0] or y0_ < P(0, r[5])[1] or y1_ > P(0, r[3])[1]: continue
                hit = occ_a[y0_:y1_, x0_:x1_].mean() / 255.0
                score = hit * 10 + math.hypot(px - cx0, py - cy0) / s * 0.4
                if best is None or score < best[0]: best = (score, px, py)
        cx, cy = (best[1], best[2]) if best else (cx0, cy0)
        fn, fd = fn_r, fd_r
        if narrow:
            tmp = Image.new("RGBA", (int(d.textlength(lab, font=fn)) + 8, fs * 2 + 10), (0, 0, 0, 0)); dt = ImageDraw.Draw(tmp)
            dt.text((tmp.size[0] / 2, fs * 0.6), lab, font=fn, fill=style["txt"], anchor="mm"); dt.text((tmp.size[0] / 2, fs * 1.6), dims, font=fd, fill=style["txt"], anchor="mm")
            tmp = tmp.rotate(90, expand=True); canvas.paste(tmp, (int(cx - tmp.size[0] / 2), int(cy - tmp.size[1] / 2)), tmp); d = ImageDraw.Draw(canvas)
        else:
            halo = (255, 255, 255) if not dark else (20, 20, 22)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                d.text((cx + dx, cy - fs * 0.55 + dy), lab, font=fn, fill=halo, anchor="mm"); d.text((cx + dx, cy + fs * 0.6 + dy), dims, font=fd, fill=halo, anchor="mm")
            d.text((cx, cy - fs * 0.55), lab, font=fn, fill=style["txt"], anchor="mm"); d.text((cx, cy + fs * 0.6), dims, font=fd, fill=style["txt"], anchor="mm")
        fn, fd = fn_base, fd_base
    # ---- cotas arquitectonicas (linea fina, ticks oblicuos, texto pequeno)
    fdim = font("arial.ttf", max(11, int(0.21 * s))); lw = max(1, int(0.012 * s)); tk = int(0.1 * s)
    def dim_h(y, a, b, text, above=True):
        (ax, _), (bx, _) = P(a, 0), P(b, 0)
        d.line([(ax, y), (bx, y)], fill=style["dim"], width=lw)
        for x in (ax, bx):
            d.line([(x - tk, y + tk), (x + tk, y - tk)], fill=style["dim"], width=lw); d.line([(x, y - tk * 1.5), (x, y + tk * 1.5)], fill=style["dim"], width=lw)
        d.text(((ax + bx) / 2, y - tk * 1.4 if above else y + tk * 1.4), text, font=fdim, fill=style["dim"], anchor="ms" if above else "mt")
    def dim_v(x, a, b, text, left=True):
        (_, ay), (_, by) = P(0, a), P(0, b)
        d.line([(x, ay), (x, by)], fill=style["dim"], width=lw)
        for y in (ay, by):
            d.line([(x - tk, y + tk), (x + tk, y - tk)], fill=style["dim"], width=lw); d.line([(x - tk * 1.5, y), (x + tk * 1.5, y)], fill=style["dim"], width=lw)
        tmp = Image.new("RGBA", (int(d.textlength(text, font=fdim)) + 6, fdim.size + 6), (0, 0, 0, 0)); ImageDraw.Draw(tmp).text((tmp.size[0] / 2, tmp.size[1] / 2), text, font=fdim, fill=style["dim"], anchor="mm")
        tmp = tmp.rotate(90, expand=True); px = x - tk * 1.4 - tmp.size[0] if left else x + tk * 1.4
        canvas.paste(tmp, (int(px), int((ay + by) / 2 - tmp.size[1] / 2)), tmp)
    def cuts(side):
        if side == "N": return sorted(set([0.0, W] + [v for r in built if abs(r[5] - H) < 1e-6 for v in (r[2], r[4])]))
        if side == "S": return sorted(set([0.0, W] + [v for r in built if abs(r[3]) < 1e-6 for v in (r[2], r[4])]))
        if side == "W": return sorted(set([0.0, H] + [v for r in built if abs(r[2]) < 1e-6 for v in (r[3], r[5])]))
        return sorted(set([0.0, H] + [v for r in built if abs(r[4] - W) < 1e-6 for v in (r[3], r[5])]))
    if grafico:
        fb1 = font("arialbd.ttf", max(20, int(0.5 * s))); fb2 = font("arial.ttf", max(14, int(0.26 * s)))
        lines = (brand or u"ESTUDIO").split("|")
        d.text((cw - int(0.9 * s), ch - int(1.5 * s)), lines[0].strip().upper(), font=fb1, fill=style["title"], anchor="rs")
        if len(lines) > 1: d.text((cw - int(0.9 * s), ch - int(1.05 * s)), u" | ".join(l.strip() for l in lines[1:]), font=fb2, fill=style["dim"], anchor="rs")
        d.text((int(0.9 * s), int(1.1 * s)), title.upper(), font=fb2, fill=style["dim"], anchor="ls")
        canvas.save(out, quality=95); print("lamina", out, canvas.size); return
    yN = P(0, H)[1] - int(0.7 * s); yS = P(0, 0)[1] + int(0.7 * s); xW = P(0, 0)[0] - int(0.7 * s); xE = P(W, 0)[0] + int(0.7 * s)
    for a_, b_ in zip(cuts("N")[:-1], cuts("N")[1:]):
        if b_ - a_ >= 0.7: dim_h(yN, a_, b_, "%.2f" % (b_ - a_))
    dim_h(yN - int(0.55 * s), 0, W, "%.2f" % W)
    for a_, b_ in zip(cuts("S")[:-1], cuts("S")[1:]):
        if b_ - a_ >= 0.7: dim_h(yS, a_, b_, "%.2f" % (b_ - a_), above=False)
    dim_h(yS + int(0.55 * s), 0, W, "%.2f" % W, above=False)
    for a_, b_ in zip(cuts("W")[:-1], cuts("W")[1:]):
        if b_ - a_ >= 0.7: dim_v(xW, a_, b_, "%.2f" % (b_ - a_))
    dim_v(xW - int(0.55 * s), 0, H, "%.2f" % H)
    for a_, b_ in zip(cuts("E")[:-1], cuts("E")[1:]):
        if b_ - a_ >= 0.7: dim_v(xE, a_, b_, "%.2f" % (b_ - a_), left=False)
    dim_v(xE + int(0.55 * s), 0, H, "%.2f" % H, left=False)
    # ---- titulo (serif) y area techada
    area = sum((r[4] - r[2]) * (r[5] - r[3]) for r in rooms if r[1] not in ("void", "ext"))
    ft1 = font("times.ttf", max(24, int(0.55 * s))); ft2 = font("times.ttf", max(20, int(0.42 * s)))
    d.text((cw / 2, ch - int(1.65 * s)), title.upper(), font=ft1, fill=style["title"], anchor="ms")
    d.text((cw / 2, ch - int(1.0 * s)), u"ÁREA TECHADA - %.0f m²" % area, font=ft2, fill=style["title"], anchor="ms")
    canvas.save(out, quality=95); print("lamina", out, canvas.size, "simbolos", n_sym)

def kind(a, b, is_open, is_door):
    if is_door: return None
    za, zb = (a[1] if a else None), (b[1] if b else None)
    na, nb = (a[0] if a else ""), (b[0] if b else "")
    if a is None and b is None: return None
    if a is None or b is None:
        z = zb if a is None else za
        return "fence" if z == "ext" else (None if z == "void" else "ext")
    if na == nb: return None
    if is_open: return "rail" if (za == "void" or zb == "void") else None
    if za == "void" and zb == "void": return None
    if za == "void" or zb == "void": return "rail" if (za == "ext" or zb == "ext") else "ext"
    if za == "ext" and zb == "ext": return "ext" if (na.startswith(u"Cuarto") or nb.startswith(u"Cuarto")) else None
    if za == "ext" or zb == "ext": return "ext"
    return "int"

if __name__ == "__main__":
    main()
