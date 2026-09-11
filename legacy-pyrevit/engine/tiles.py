# -*- coding: utf-8 -*-
"""Recorta la exportacion de la vista Nivel 1 (5 x 2 opciones) en op01..op10.png y guarda la vista general.
Uso: python3 tiles.py <export.png> [carpeta_salida]"""
import sys, os
from PIL import Image; import numpy as np
f = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "."
im = Image.open(f); a = np.array(im.convert('L'))
col = (a > 150).sum(0); row = (a > 150).sum(1)
def spans(v, thr):
    on = v > thr; res = []; start = None
    for i, x in enumerate(on):
        if x and start is None: start = i
        if not x and start is not None: res.append((start, i)); start = None
    if start is not None: res.append((start, len(on)))
    return res
def merge(sp, gap):
    o = []
    for s in sp:
        if o and s[0] - o[-1][1] < gap: o[-1] = (o[-1][0], s[1])
        else: o.append(s)
    return o
cs = merge([s for s in spans(col, a.shape[0] * 0.02) if s[1] - s[0] > 60], 80)
rs = merge([s for s in spans(row, a.shape[1] * 0.02) if s[1] - s[0] > 60], 80)
k = 0
for (y0, y1) in rs:
    for (x0, x1) in cs:
        k += 1; label = int((y1 - y0) * 0.16)
        im.crop((x0 - 12, y0 - label, x1 + 12, y1 + 12)).save(os.path.join(out, 'op%02d.png' % k))
im.crop((cs[0][0]-20, rs[0][0]-int((rs[0][1]-rs[0][0])*0.16), cs[-1][1]+20, rs[-1][1]+20)).save(r'/mnt/c/Users/deyvi/Documents/RevitMCP/Plano_10_Opciones.png')
print("tiles", k, "cols", len(cs), "rows", len(rs))
