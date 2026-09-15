# -*- coding: utf-8 -*-
"""Libreria propia de simbolos de mobiliario en planta para las laminas (presentacion.py).
Cada simbolo se dibuja en un lienzo local con el RESPALDO / CABECERO / FONDO hacia +Y (arriba del lienzo) y se gira segun la
orientacion real de la instancia en Revit. Estilos: 'claro' (relleno suave + linea oscura), 'oscuro' (relleno oscuro + linea clara),
'grafico' (solo linea clara)."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

# --- que lado de cada familia es el respaldo/cabecero respecto a FacingOrientation (medido en Revit con la geometria alta)
# +1: el respaldo esta hacia facing; -1: hacia -facing; 0: sin orientacion (simetrico)
BACK = {
    "Bed_": +1, "Cama": +1, "Bed Single": +1,
    "T70": +1, "Mood Sofa": +1, "sectional": +1, "102": +1, "105": +1, "Furniture_Sofas-Armchairs_Talenti_Cruise": +1,
    "Poltrona": +1, "Seating-LAMMHULTS": +1, "Furniture_Sofas-Armchairs_Talenti_Panama": +1, "M_Silla": -1, "Chair-Breuer": -1, "Silla comedor": +1,   # medido en Revit: la Breuer tiene el respaldo hacia -facing
    "17": +1, "06": +1,
    "ADBK_FURN_Wardrobe": -1, "AGRV_FURN_Wardrobe": -1,      # facing = frente abierto -> el fondo (respaldo) es -facing
    "34": +1, "TV - Ecran": -1,                              # TV: facing = pantalla hacia la habitacion -> respaldo = -facing
    "Bosch Refrigeration": +1, "Bosch FSR": +1, "Washer": 0,
    "Night_": 0, "Bed_Side": 0, "Table basse": 0, "Table ronde": 0, "HAY_CPH20": 0, "Mesa": 0, "Dining_Table": 0, "Kitchen_Island": 0,
    "Estantes": +1, "Bureau": +1, "M_Escritorio": +1,
}

PAL = {
    "claro": dict(line=(72, 70, 66), fabric=(226, 222, 214), fabric2=(214, 208, 198), pillow=(246, 244, 240), wood=(196, 168, 126), wood2=(176, 148, 108),
                  white=(248, 248, 246), glass=(214, 228, 232), metal=(200, 200, 198), dark=(60, 60, 60), leather=(150, 128, 104), shadow=0.35),
    "oscuro": dict(line=(214, 208, 196), fabric=(96, 92, 88), fabric2=(82, 78, 74), pillow=(150, 146, 140), wood=(92, 70, 50), wood2=(76, 58, 42),
                   white=(170, 170, 168), glass=(90, 110, 118), metal=(120, 120, 118), dark=(30, 30, 30), leather=(88, 72, 58), shadow=0.6),
    "grafico": dict(line=(232, 232, 232), fabric=None, fabric2=None, pillow=None, wood=None, wood2=None, white=None, glass=None, metal=None, dark=None, leather=None, shadow=0.0),
}


def back_sign(fam):
    for k, v in BACK.items():
        if fam.startswith(k): return v
    return 0


def kind_of(fam):
    f = fam
    if f.startswith(("Bed_", "Cama", "Bed Single")): return "bed"
    if f.startswith(("Night_", "Bed_Side")): return "nightstand"
    if f.startswith(("T70", "Mood Sofa", "sectional", "102", "105", "Furniture_Sofas-Armchairs_Talenti_Cruise")): return "sofa"
    if f.startswith(("Poltrona", "Seating-LAMMHULTS-ADDIT-Easy", "Furniture_Sofas-Armchairs_Talenti_Panama")): return "armchair"
    if f.startswith(("M_Silla", "Chair-Breuer", "Silla comedor")): return "chair"
    if f.startswith("Mesa-Comedor redonda con sillas"): return "round_table_chairs"
    if f.startswith(("Mesa-Comedor redonda", "Table ronde", "HAY_CPH20")): return "round_table"
    if f.startswith(("Mesa Comedor 6", "Dining_Table")): return "dining_table"
    if f.startswith("Table basse"): return "coffee_table"
    if f.startswith(("ADBK_FURN_Wardrobe", "AGRV_FURN_Wardrobe")): return "wardrobe"
    if f.startswith("34"): return "credenza"
    if f.startswith("TV - Ecran"): return "tv"
    if f.startswith("Washer"): return "washer"
    if f.startswith("Bosch Refrigeration"): return "fridge"
    if f.startswith("Bosch FSR"): return "cooktop"
    if f.startswith("Encimera"): return "counter"
    if f.startswith(("17", "06")): return "lounger"
    if f.startswith("Kitchen_Island"): return "island"
    if f.startswith(("Estantes", "Bureau", "M_Escritorio")): return "desk"
    return None


_TILE = {"img": None}
def _rr(d, box, r, fill, outline, w, soft=True, grain=3):
    """Rectangulo redondeado; con relleno se sombrea (luz arriba-izquierda, sombra interior abajo-derecha, grano) para que se lea como render."""
    if fill is None and outline is None: return
    tile = _TILE["img"]
    if fill is not None and soft and tile is not None:
        import numpy as np
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(tile.size[0], x1), min(tile.size[1], y1)
        if x1 - x0 > 2 and y1 - y0 > 2:
            m = Image.new("L", (x1 - x0, y1 - y0), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=max(1, int(r)), fill=255)
            h_, w_ = y1 - y0, x1 - x0
            yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32)
            g = 1.0 - 0.55 * (xx / max(1, w_ - 1)) - 0.55 * (yy / max(1, h_ - 1))          # luz arriba-izquierda
            # sombra interior en los bordes inferior y derecho
            edge = np.minimum(np.minimum(xx, w_ - 1 - xx), np.minimum(yy, h_ - 1 - yy)); eshadow = np.clip(1 - edge / max(2.0, 0.08 * min(w_, h_) + 2), 0, 1) * ((xx > w_ * 0.5) | (yy > h_ * 0.5))
            base = np.array(fill, np.float32)[None, None, :]
            arr = base * (0.86 + 0.28 * g)[:, :, None] * (1 - 0.18 * eshadow)[:, :, None]
            if grain: arr += np.random.RandomState(int(x0 * 7 + y0)).normal(0, grain, (h_, w_, 1))
            rgb = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            tile.paste(rgb, (x0, y0), m)
            if outline is not None: d.rounded_rectangle(box, radius=max(1, int(r)), fill=None, outline=outline, width=w)
            return
    d.rounded_rectangle(box, radius=max(1, int(r)), fill=fill, outline=outline, width=w)


def _shade(tile, box, strength=18):
    """Sombreado suave: el lado +Y (arriba) mas claro, el lado -Y mas oscuro. Solo si hay relleno."""
    x0, y0, x1, y1 = [int(v) for v in box]
    if x1 <= x0 or y1 <= y0: return
    import numpy as np
    a = np.array(tile).astype(np.int16)
    h = y1 - y0
    grad = np.linspace(strength, -strength, h)[:, None, None]
    sub = a[y0:y1, x0:x1, :3]
    a[y0:y1, x0:x1, :3] = np.clip(sub + grad, 0, 255)
    tile.paste(Image.fromarray(a.astype(np.uint8)))


def draw(kind, w, h, s, pal, lw, extra=None):
    """Devuelve un tile RGBA (w x h px) con el simbolo; respaldo hacia arriba (+Y)."""
    tile = Image.new("RGBA", (max(2, int(w)), max(2, int(h))), (0, 0, 0, 0)); d = ImageDraw.Draw(tile); _TILE["img"] = tile
    L = pal["line"]; W_, H_ = tile.size
    m = lw  # margen
    if kind == "bed":
        # cabecero arriba, colchon, dos almohadas, edredon con doblez
        hb = int(0.09 * s)
        _rr(d, [m, m, W_ - m, m + hb], 0.02 * s, pal["wood"], L, lw)                                   # cabecero
        _rr(d, [m + lw, m + hb, W_ - m - lw, H_ - m], 0.04 * s, pal["pillow"], L, lw)                   # colchon / sabana
        pw = (W_ - 2 * m - 0.24 * s) / 2.0 if W_ > 1.2 * s else (W_ - 2 * m - 0.12 * s)
        ph = int(0.40 * s); py = m + hb + int(0.10 * s)
        if W_ > 1.2 * s:
            for k in range(2):
                px = m + int(0.08 * s) + k * (pw + int(0.08 * s))
                _rr(d, [px, py, px + pw, py + ph], 0.08 * s, pal["pillow"], L, lw)
        else:
            px = m + int(0.06 * s); _rr(d, [px, py, px + pw, py + ph], 0.08 * s, pal["pillow"], L, lw)
        dy = py + ph + int(0.18 * s)
        _rr(d, [m + lw, dy, W_ - m - lw, H_ - m], 0.05 * s, pal["fabric"], L, lw)                        # edredon
        d.line([(m + lw, dy + int(0.16 * s)), (W_ - m - lw, dy + int(0.16 * s))], fill=L, width=lw)     # doblez
        if pal["fabric"]:
            # embozo (banda clara) y dos pliegues suaves
            _rr(d, [m + lw, dy, W_ - m - lw, dy + int(0.16 * s)], 0.03 * s, pal["pillow"], None, lw)
            for k, fy_ in enumerate((0.45, 0.72)):
                yk = dy + (H_ - m - dy) * fy_
                pts = [(m + lw + i, yk + 0.02 * s * math.sin(i / (0.25 * s) + k)) for i in range(0, W_ - 2 * m - 2 * lw, max(2, int(0.02 * s)))]
                if len(pts) > 1: d.line(pts, fill=tuple(max(0, c - 22) for c in pal["fabric"]), width=max(1, lw // 2))
    elif kind == "nightstand":
        _rr(d, [m, m, W_ - m, H_ - m], 0.03 * s, pal["wood"], L, lw)
        r = 0.09 * s; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pal["white"], outline=L, width=lw)                # lampara
    elif kind == "sofa":
        bk = int(0.22 * s); arm = int(0.18 * s)
        _rr(d, [m, m, W_ - m, H_ - m], 0.08 * s, pal["fabric2"], L, lw)                                  # cuerpo
        _rr(d, [m, m, W_ - m, m + bk], 0.06 * s, pal["fabric"], L, lw)                                    # respaldo
        _rr(d, [m, m, m + arm, H_ - m], 0.06 * s, pal["fabric"], L, lw); _rr(d, [W_ - m - arm, m, W_ - m, H_ - m], 0.06 * s, pal["fabric"], L, lw)   # brazos
        inner_w = W_ - 2 * m - 2 * arm; n = max(1, int(round(inner_w / (0.75 * s))))
        cw_ = inner_w / float(n)
        for k in range(n):                                                                               # cojines de asiento
            x0 = m + arm + k * cw_ + lw; x1 = m + arm + (k + 1) * cw_ - lw
            _rr(d, [x0, m + bk + lw, x1, H_ - m - lw], 0.05 * s, pal["fabric2"], L, lw)
        if pal["fabric2"]:
            for k in range(1, n):     # hendiduras entre cojines
                x = m + arm + k * cw_; d.line([(x, m + bk + lw), (x, H_ - m - lw)], fill=tuple(max(0, c - 30) for c in pal["fabric2"]), width=max(1, lw))
        # dos cojines decorativos
        for k in (0, n - 1):
            x0 = m + arm + k * cw_ + int(0.10 * s); x1 = x0 + int(0.32 * s)
            _rr(d, [x0, m + bk - int(0.02 * s), x1, m + bk + int(0.30 * s)], 0.04 * s, pal["pillow"], L, lw)
        if pal["fabric"]: _shade(tile, [m, m, W_ - m, H_ - m], 8)
    elif kind == "armchair":
        bk = int(0.16 * s); arm = int(0.14 * s)
        _rr(d, [m, m, W_ - m, H_ - m], 0.10 * s, pal["fabric2"], L, lw)
        _rr(d, [m, m, W_ - m, m + bk], 0.08 * s, pal["fabric"], L, lw)
        _rr(d, [m, m, m + arm, H_ - m], 0.06 * s, pal["fabric"], L, lw); _rr(d, [W_ - m - arm, m, W_ - m, H_ - m], 0.06 * s, pal["fabric"], L, lw)
        _rr(d, [m + arm + lw, m + bk + lw, W_ - m - arm - lw, H_ - m - lw], 0.05 * s, pal["fabric2"], L, lw)
    elif kind == "chair":
        bk = int(0.07 * s)
        _rr(d, [m, m + bk, W_ - m, H_ - m], 0.05 * s, pal["fabric"], L, lw)                              # asiento
        _rr(d, [m, m, W_ - m, m + bk + lw], 0.03 * s, pal["wood"], L, lw)                                  # respaldo
    elif kind in ("round_table", "round_table_chairs"):
        cx, cy = W_ / 2.0, H_ / 2.0
        if kind == "round_table_chairs":
            R = min(W_, H_) / 2.0 - m; r_t = R * 0.62
            # 4 sillas alrededor
            cw_, ch_ = 0.44 * s, 0.46 * s
            for ang in (90, 270, 0, 180):
                a = math.radians(ang); px, py = cx + math.cos(a) * (r_t + ch_ * 0.55), cy - math.sin(a) * (r_t + ch_ * 0.55)
                ct = draw("chair", cw_, ch_, s, pal, lw); ct = ct.rotate(ang - 90 + 180, expand=True)
                tile.paste(ct, (int(px - ct.size[0] / 2), int(py - ct.size[1] / 2)), ct)
            d = ImageDraw.Draw(tile)
            d.ellipse([cx - r_t, cy - r_t, cx + r_t, cy + r_t], fill=pal["wood"], outline=L, width=lw)
            d.ellipse([cx - r_t * 0.55, cy - r_t * 0.55, cx + r_t * 0.55, cy + r_t * 0.55], outline=L, width=max(1, lw // 2))
        else:
            r_t = min(W_, H_) / 2.0 - m
            d.ellipse([cx - r_t, cy - r_t, cx + r_t, cy + r_t], fill=pal["glass"] or None, outline=L, width=lw)
            d.ellipse([cx - r_t * 0.6, cy - r_t * 0.6, cx + r_t * 0.6, cy + r_t * 0.6], outline=L, width=max(1, lw // 2))
    elif kind == "dining_table":
        # mesa rectangular con 6 sillas (3 + 3) dentro de la caja
        cw_, ch_ = 0.44 * s, 0.46 * s
        tx0, ty0, tx1, ty1 = m + int(0.02 * s), m + ch_ * 0.8, W_ - m - int(0.02 * s), H_ - m - ch_ * 0.8
        for k in range(3):
            px = tx0 + (tx1 - tx0) * (k + 0.5) / 3.0
            ct = draw("chair", cw_, ch_, s, pal, lw)
            tile.paste(ct, (int(px - cw_ / 2), int(m)), ct)
            cb = ct.rotate(180); tile.paste(cb, (int(px - cw_ / 2), int(H_ - m - ch_)), cb)
        d = ImageDraw.Draw(tile)
        _rr(d, [tx0, ty0, tx1, ty1], 0.03 * s, pal["wood"], L, lw)
        d.line([(tx0 + int(0.1 * s), (ty0 + ty1) / 2), (tx1 - int(0.1 * s), (ty0 + ty1) / 2)], fill=pal["wood2"] or L, width=max(1, lw // 2))
        if pal["wood"]: _shade(tile, [tx0, ty0, tx1, ty1], 8)
    elif kind == "coffee_table":
        _rr(d, [m, m, W_ - m, H_ - m], 0.04 * s, pal["glass"], L, lw)
        d.line([(m + int(0.06 * s), H_ - m - int(0.06 * s)), (W_ - m - int(0.06 * s), m + int(0.06 * s))], fill=L, width=max(1, lw // 2))   # reflejo
    elif kind == "wardrobe":
        # fondo arriba (+Y); barra de colgar y perchas a lo largo
        _rr(d, [m, m, W_ - m, H_ - m], 0.01 * s, pal["wood"], L, lw)
        ry = m + (H_ - 2 * m) * 0.45
        d.line([(m + int(0.05 * s), ry), (W_ - m - int(0.05 * s), ry)], fill=L, width=lw)
        step = max(4, int(0.11 * s)); k = m + int(0.10 * s)
        while k < W_ - m - int(0.10 * s):
            d.line([(k, m + int(0.06 * s)), (k, H_ - m - int(0.06 * s))], fill=L, width=max(1, lw // 2))      # percha
            d.ellipse([k - 2, ry - 2, k + 2, ry + 2], fill=L)
            k += step
    elif kind == "credenza":
        _rr(d, [m, m, W_ - m, H_ - m], 0.01 * s, pal["wood"], L, lw)
        n = max(2, int(round(W_ / (0.5 * s))))
        for k in range(1, n):
            x = m + (W_ - 2 * m) * k / float(n); d.line([(x, m), (x, H_ - m)], fill=L, width=max(1, lw // 2))
    elif kind == "tv":
        _rr(d, [m, m, W_ - m, H_ - m], 0.01 * s, pal["dark"], L, lw)
    elif kind == "washer":
        _rr(d, [m, m, W_ - m, H_ - m], 0.02 * s, pal["white"], L, lw)
        cx, cy = W_ / 2.0, H_ / 2.0; r = min(W_, H_) * 0.32
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=L, width=lw)
        d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], outline=L, width=max(1, lw // 2))
        d.rectangle([m + int(0.06 * s), m + int(0.03 * s), W_ - m - int(0.06 * s), m + int(0.09 * s)], outline=L, width=max(1, lw // 2))
    elif kind == "fridge":
        _rr(d, [m, m, W_ - m, H_ - m], 0.02 * s, pal["metal"], L, lw)
        d.line([(W_ / 2.0, m), (W_ / 2.0, H_ - m)], fill=L, width=lw)                                     # dos puertas
        d.line([(m + int(0.05 * s), H_ - m - int(0.06 * s)), (W_ - m - int(0.05 * s), H_ - m - int(0.06 * s))], fill=L, width=max(1, lw // 2))
    elif kind == "cooktop":
        _rr(d, [m, m, W_ - m, H_ - m], 0.01 * s, pal["dark"], L, lw)
        r = min(W_, H_) * 0.16
        for fx_, fy_ in ((0.3, 0.3), (0.7, 0.3), (0.3, 0.7), (0.7, 0.7)):
            cx, cy = W_ * fx_, H_ * fy_
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=pal["metal"] or L, width=lw)
            d.ellipse([cx - r * 0.4, cy - r * 0.4, cx + r * 0.4, cy + r * 0.4], outline=pal["metal"] or L, width=max(1, lw // 2))
    elif kind == "island":
        _rr(d, [m, m, W_ - m, H_ - m], 0.02 * s, pal["white"], L, lw)
    elif kind == "lounger":
        # tumbona: cabecero (respaldo alzado) arriba, listones
        _rr(d, [m, m, W_ - m, H_ - m], 0.06 * s, pal["wood"], L, lw)
        hb = int(0.55 * s)
        _rr(d, [m + lw, m + lw, W_ - m - lw, m + hb], 0.05 * s, pal["fabric"], L, lw)
        y = m + hb + int(0.08 * s)
        while y < H_ - m - int(0.05 * s):
            d.line([(m + int(0.05 * s), y), (W_ - m - int(0.05 * s), y)], fill=L, width=max(1, lw // 2)); y += int(0.09 * s)
    elif kind == "desk":
        _rr(d, [m, m, W_ - m, H_ - m], 0.02 * s, pal["wood"], L, lw)
    else:
        return None
    return tile


RUG = {"claro": dict(fill=(222, 216, 204), border=(196, 188, 172)), "oscuro": dict(fill=(70, 66, 62), border=(96, 90, 84)), "grafico": None}
def rug(canvas, box, P, R, s, style, seed=0):
    """Alfombra bajo camas y grupos de estar: textil claro con borde y grano; en grafico no se dibuja."""
    pal = RUG.get(style)
    if not pal: return
    import numpy as np
    x0, y0, x1, y1 = R(*box); w_, h_ = x1 - x0, y1 - y0
    if w_ < 4 or h_ < 4: return
    arr = np.zeros((h_, w_, 3), np.float32) + np.array(pal["fill"], np.float32) + np.random.RandomState(seed).normal(0, 5, (h_, w_, 1))
    yy, xx = np.mgrid[0:h_, 0:w_]
    arr += ((xx // max(1, int(0.06 * s)) + yy // max(1, int(0.06 * s))) % 2)[:, :, None] * 3       # trama fina
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    canvas.paste(im, (x0, y0)); d = ImageDraw.Draw(canvas)
    b = int(0.08 * s)
    d.rectangle([x0 + b, y0 + b, x1 - b, y1 - b], outline=pal["border"], width=max(1, int(0.015 * s)))
    d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=pal["border"], width=max(1, int(0.012 * s)))


def place(canvas, kind, fam, bbox, facing, hand, P, s, style, extra=None):
    """Dibuja el simbolo de una instancia sobre el lienzo. bbox en metros (x0,y0,x1,y1), facing = FacingOrientation de Revit."""
    pal = PAL[style]; lw = max(1, int(0.018 * s))
    x0, y0, x1, y1 = bbox
    fx, fy = facing
    sign = back_sign(fam)
    # direccion del respaldo en el modelo
    if sign == 0: bx, by = 0.0, 1.0
    else: bx, by = fx * sign, fy * sign
    # tamano canonico: ancho = perpendicular al respaldo, fondo = a lo largo del respaldo
    along_y = abs(by) >= abs(bx)
    w_m = (x1 - x0) if along_y else (y1 - y0); h_m = (y1 - y0) if along_y else (x1 - x0)
    tile = draw(kind, w_m * s, h_m * s, s, pal, lw, extra)
    if tile is None: return False
    # girar: el respaldo del tile mira a +Y del lienzo (arriba). En el modelo debe mirar a (bx, by); en pantalla +Y es arriba.
    ang = math.degrees(math.atan2(by, bx)) - 90.0          # 0 si respaldo +Y; PIL rota en sentido antihorario (pantalla), ejes ya invertidos
    if abs(ang) > 0.5: tile = tile.rotate(ang, expand=True, resample=Image.BICUBIC)
    cx, cy = P((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    px, py = int(cx - tile.size[0] / 2.0), int(cy - tile.size[1] / 2.0)
    if pal["shadow"] > 0:
        alpha = tile.split()[3]
        sh = ImageChops.offset(alpha, int(0.05 * s), int(0.05 * s)).filter(ImageFilter.GaussianBlur(0.05 * s)).point(lambda v: int(v * pal["shadow"]))
        canvas.paste(Image.new("RGB", tile.size, (0, 0, 0)), (px, py), sh)
    canvas.paste(tile, (px, py), tile)
    return True


def draw_counter(canvas, d, rec, room, P, R, s, style):
    """Encimera en L: esquina en la esquina de la caja mas cercana al punto de insercion; patas de 0.6 de fondo con fregadero y salpicadero."""
    pal = PAL[style]; L = pal["line"]; lw = max(1, int(0.018 * s))
    x0, y0, x1, y1 = rec["bbox"]; pt = rec.get("pt", [x0, y1])
    dep = 0.60
    cx = x0 if abs(pt[0] - x0) <= abs(pt[0] - x1) else x1
    cy = y0 if abs(pt[1] - y0) <= abs(pt[1] - y1) else y1
    # pata 1: horizontal a lo largo de todo el ancho, pegada al borde cy; pata 2: vertical pegada al borde cx
    leg1 = [x0, cy - dep if cy == y1 else cy, x1, cy if cy == y1 else cy + dep]
    leg2 = [cx - dep if cx == x1 else cx, y0, cx if cx == x1 else cx + dep, y1]
    for box in (leg1, leg2):
        d.rectangle(R(*box), fill=pal["white"], outline=L, width=lw)
    # fregadero en la pata 1 a 'Ubicacion de fregadero' de la esquina (o al 45 % del ancho)
    u = rec.get("Ubicacion de fregadero"); w1 = x1 - x0
    sx = (cx + (u if cx == x0 else -u)) if u else (x0 + w1 * 0.45)
    sx = min(max(sx, x0 + 0.5), x1 - 0.5)
    sy = (leg1[1] + leg1[3]) / 2.0
    d.rounded_rectangle(R(sx - 0.28, sy - 0.20, sx + 0.28, sy + 0.20), radius=int(0.04 * s), fill=pal["metal"], outline=L, width=lw)
    d.rounded_rectangle(R(sx - 0.24, sy - 0.16, sx + 0.24, sy + 0.16), radius=int(0.03 * s), outline=L, width=max(1, lw // 2))
    r = 0.025 * s; gx, gy = P(sx, sy + (0.16 if cy == y1 else -0.16)); d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=L)      # grifo
    return True


# ---------------------------------------------------------------- vegetacion y agua (mismo lenguaje que el mobiliario)
VEG = {
    "claro": dict(fill=(152, 184, 122), fill2=(128, 164, 104), line=(58, 92, 50), rad=(92, 128, 72), trunk=(90, 64, 40), pot=(200, 190, 178), shadow=0.35),
    "oscuro": dict(fill=(54, 84, 50), fill2=(44, 70, 42), line=(150, 190, 130), rad=(110, 150, 96), trunk=(120, 90, 60), pot=(90, 84, 78), shadow=0.6),
    "grafico": dict(fill=None, fill2=None, line=(225, 225, 225), rad=(190, 190, 190), trunk=(225, 225, 225), pot=None, shadow=0.0),
}
WATER = {
    "claro": dict(base=(96, 168, 212), edge=(140, 196, 228), wave=(215, 238, 248), border=(70, 128, 168)),
    "oscuro": dict(base=(18, 78, 130), edge=(30, 104, 160), wave=(110, 190, 230), border=(90, 160, 200)),
    "grafico": dict(base=None, edge=None, wave=(210, 215, 220), border=(225, 225, 225)),
}


def _scallop(cx, cy, r, n=22, amp=0.12, phase=0.0):
    pts = []
    for k in range(n * 3):
        a = 2 * math.pi * k / (n * 3.0)
        rr = r * (1 - amp + amp * abs(math.sin(a * n / 2.0 + phase)))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def tree(canvas, cx, cy, r_px, s, style, seed=0):
    """Arbol en planta: copa festoneada con radios y tronco; sombra suave en claro/oscuro."""
    pal = VEG[style]; lw = max(1, int(0.02 * s))
    if pal["shadow"] > 0:
        sh = Image.new("L", canvas.size, 0); ImageDraw.Draw(sh).ellipse([cx - r_px * 0.95, cy - r_px * 0.95, cx + r_px * 0.95, cy + r_px * 0.95], fill=int(255 * pal["shadow"]))
        sh = ImageChops.offset(sh, int(0.18 * s), int(0.18 * s)).filter(ImageFilter.GaussianBlur(0.12 * s))
        canvas.paste(Image.new("RGB", canvas.size, (0, 0, 0)), (0, 0), sh)
    d = ImageDraw.Draw(canvas)
    outer = _scallop(cx, cy, r_px, 20, 0.10, seed)
    d.polygon(outer, fill=pal["fill"], outline=pal["line"])
    if pal["fill2"]:
        inner = _scallop(cx, cy, r_px * 0.62, 14, 0.12, seed + 1.3)
        d.polygon(inner, fill=pal["fill2"], outline=None)
    for k in range(12):                                                    # radios (ramas)
        a = 2 * math.pi * k / 12.0 + seed * 0.3
        d.line([(cx + r_px * 0.12 * math.cos(a), cy + r_px * 0.12 * math.sin(a)), (cx + r_px * 0.88 * math.cos(a), cy + r_px * 0.88 * math.sin(a))], fill=pal["rad"], width=max(1, lw // 2))
    d.line([(x, y) for x, y in _scallop(cx, cy, r_px * 0.62, 14, 0.12, seed + 1.3)] + [_scallop(cx, cy, r_px * 0.62, 14, 0.12, seed + 1.3)[0]], fill=pal["line"], width=max(1, lw // 2))
    d.line([(x, y) for x, y in outer] + [outer[0]], fill=pal["line"], width=lw)
    tr = max(2, int(0.07 * s)); d.ellipse([cx - tr, cy - tr, cx + tr, cy + tr], fill=pal["trunk"], outline=pal["line"])


def plant(canvas, cx, cy, r_px, s, style, seed=0):
    """Maceta: tiesto redondo y follaje festoneado."""
    pal = VEG[style]; lw = max(1, int(0.018 * s)); d = ImageDraw.Draw(canvas)
    d.ellipse([cx - r_px * 0.8, cy - r_px * 0.8, cx + r_px * 0.8, cy + r_px * 0.8], fill=pal["pot"], outline=pal["line"], width=lw)
    pts = _scallop(cx, cy, r_px * 0.72, 9, 0.22, seed)
    d.polygon(pts, fill=pal["fill"], outline=pal["line"])
    for k in range(6):
        a = 2 * math.pi * k / 6.0 + seed
        d.line([(cx, cy), (cx + r_px * 0.6 * math.cos(a), cy + r_px * 0.6 * math.sin(a))], fill=pal["rad"], width=max(1, lw // 2))


def water(canvas, box, s, style, rs):
    """Agua de piscina: base con borde mas claro y lineas de oleaje discontinuas; en grafico solo lineas."""
    pal = WATER[style]; x0, y0, x1, y1 = box; w_, h_ = x1 - x0, y1 - y0
    if pal["base"]:
        import numpy as np
        yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32)
        dx = np.minimum(xx, w_ - 1 - xx) / float(max(1, min(w_, h_)) / 2.0); dy = np.minimum(yy, h_ - 1 - yy) / float(max(1, min(w_, h_)) / 2.0)
        e = np.clip(np.minimum(dx, dy) * 2.2, 0, 1)[:, :, None]           # 1 en el centro, 0 en el borde
        arr = np.array(pal["edge"], np.float32)[None, None, :] * (1 - e) + np.array(pal["base"], np.float32)[None, None, :] * e
        canvas.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), (x0, y0))
    d = ImageDraw.Draw(canvas); lw = max(1, int(0.014 * s))
    step = 0.34 * s; y = y0 + step * 0.6; row = 0
    while y < y1 - step * 0.3:
        x = x0 + (0.25 * s if row % 2 else 0.05 * s)
        while x < x1 - 0.1 * s:
            L_ = min(0.55 * s, x1 - 0.05 * s - x)
            pts = [(x + k, y + 0.05 * s * math.sin((x + k) / (0.28 * s) + row)) for k in range(0, int(L_), max(2, int(0.02 * s)))]
            if len(pts) > 1: d.line(pts, fill=pal["wave"], width=lw)
            x += L_ + 0.35 * s
        y += step; row += 1
    d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=pal["border"], width=max(1, int(0.02 * s)))
