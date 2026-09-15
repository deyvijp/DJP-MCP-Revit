# -*- coding: utf-8 -*-
"""Regenera Plano_10_Opciones_comparativa.html a partir de specs.json + plan_rules (usa la cabecera/CSS del html existente).
Uso: python3 gen_comparativa.py"""
import json, sys, html, os, io
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import plan_rules
OUT = os.path.join(os.path.dirname(HERE), "Plano_10_Opciones_comparativa.html")
specs = json.load(io.open(os.path.join(HERE, "specs.json"), encoding="utf-8"))
S = 40; W, H = 12*S, 8*S; PAD = 14
def svg(o):
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Esquema en planta de la opción %d: %s" xmlns="http://www.w3.org/2000/svg">' % (W+2*PAD, H+2*PAD+18, o["id"], o["name"])]
    out.append('<g transform="translate(%d,%d)">' % (PAD, PAD))
    labels = {}
    for n, z, x0, y0, x1, y1 in o["rooms"]:
        X, Y, w, h = x0*S, (8-y1)*S, (x1-x0)*S, (y1-y0)*S
        out.append('<rect class="z-%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>' % (z, X, Y, w, h))
        if n not in labels or w*h > labels[n][0]: labels[n] = (w*h, X+w/2, Y+h/2, w, h)
    for n, z, x0, y0, x1, y1 in o["rooms"]:
        out.append('<rect class="wall" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>' % (x0*S, (8-y1)*S, (x1-x0)*S, (y1-y0)*S))
    for x1, y1, x2, y2 in o.get("open", []):
        out.append('<line class="open" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1*S, (8-y1)*S, x2*S, (8-y2)*S))
    out.append('<rect class="ext" x="0" y="0" width="%d" height="%d"/>' % (W, H))
    for x1, y1, x2, y2 in o["doors"]:
        out.append('<line class="door" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1*S, (8-y1)*S, x2*S, (8-y2)*S))
    ex, ey = o["entry"]
    if ey == 0: out.append('<path class="entry" d="M%.1f %.1f l-7 12 h14 z"/>' % (ex*S, H+2))
    else: out.append('<path class="entry" d="M%.1f %.1f l-12 -7 v14 z"/>' % (-2, (8-ey)*S))
    areas = {}
    for n, z, x0, y0, x1, y1 in o["rooms"]: areas[n] = areas.get(n, 0) + (x1-x0)*(y1-y0)
    for n, (a, cx, cy, w, h) in labels.items():
        fs = 9 if (w < 62 or h < 40) else 10.5
        if h < 30: out.append('<text class="lbl" x="%.1f" y="%.1f" font-size="%d" text-anchor="middle">%s · %.1f</text>' % (cx, cy+3, fs, html.escape(n), areas[n]))
        else:
            out.append('<text class="lbl" x="%.1f" y="%.1f" font-size="%d" text-anchor="middle">%s</text>' % (cx, cy-1, fs, html.escape(n)))
            out.append('<text class="area" x="%.1f" y="%.1f" font-size="%d" text-anchor="middle">%.1f m²</text>' % (cx, cy+10, fs-1, areas[n]))
    out.append('<g class="scale" transform="translate(0,%d)"><line x1="0" y1="8" x2="%d" y2="8"/><line x1="0" y1="4" x2="0" y2="12"/><line x1="%d" y1="4" x2="%d" y2="12"/><text x="%d" y="6" font-size="8" text-anchor="middle">2 m</text></g>' % (H+14, 2*S, 2*S, 2*S, S))
    out.append('<g class="north" transform="translate(%d,%d)"><path d="M0 -9 L4 3 L0 1 L-4 3 Z"/><text x="8" y="3" font-size="8">N</text></g>' % (W-14, H+22))
    out.append('</g></svg>')
    return "\n".join(out), areas
cards = []; rows = []
for o in specs:
    v = plan_rules.validate(o); sv, areas = svg(o)
    zones = {}
    for n, z, x0, y0, x1, y1 in o["rooms"]: zones[n] = z
    trs = "".join('<tr><td><span class="dot z-%s"></span>%s</td><td class="num">%.1f</td></tr>' % (zones[n], html.escape(n), a) for n, a in sorted(areas.items(), key=lambda kv: -kv[1]))
    circ = v["pct"].get("circulacion", 0)
    finds = "".join('<li class="%s">%s</li>' % (sev, html.escape(msg)) for sev, rule, msg in v["findings"]) or "<li>Sin observaciones del validador.</li>"
    dorms = sum(1 for n in areas if n.startswith("Dormitorio")); banos = sum(1 for n in areas if n.startswith("Ba"))
    tag = "%d dormitorios · %d baños" % (dorms, banos)
    rows.append((v["score"], o["id"], o["name"], tag, circ))
    cards.append('''
<article class="opt" id="opt-%(id)d">
  <header class="opt-head"><div class="opt-num">%(id)02d</div><div><h2>%(name)s</h2><p class="tag">%(tag)s</p></div>
    <div class="score" aria-label="Nota %(score)s sobre 10"><span class="score-n">%(score)s</span><span class="score-d">/10</span><i style="--v:%(pct)d%%"></i></div></header>
  <figure class="plan">%(svg)s<figcaption>Entrada en el triángulo rojo; huecos blancos son puertas (bisagra en la esquina de muro real); líneas discontinuas, pasos abiertos.</figcaption></figure>
  <div class="opt-body"><table class="areas"><caption>Superficies (m², a ejes)</caption><tbody>%(rows)s</tbody><tfoot><tr><td>Circulación</td><td class="num">%(circ).0f %%</td></tr></tfoot></table>
  <div class="pc"><h3>Validador</h3><ul class="finds">%(finds)s</ul></div></div>
</article>''' % dict(id=o["id"], name=html.escape(o["name"]), tag=tag, score=("%.1f" % v["score"]).rstrip("0").rstrip("."), pct=int(v["score"]*10), svg=sv, rows=trs, circ=circ, finds=finds))
rows.sort(reverse=True)
cmp_rows = "".join('<tr><td>%02d</td><td><a href="#opt-%d">%s</a></td><td>%s</td><td class="num">%.0f %%</td><td class="num"><b>%s</b></td></tr>' % (i, i, html.escape(n), t, c, ("%.1f" % s).rstrip("0").rstrip(".")) for s, i, n, t, c in rows)
tpl = io.open(OUT, encoding="utf-8").read()
head = tpl[:tpl.index('<div class="wrap">')]
brief = tpl[tpl.index('<div class="wrap">'):tpl.index('<section class="grid">')]
tail = tpl[tpl.index('<section class="compare">'):]
tail = tail[:tail.index('<tbody>') + 7] + cmp_rows + tail[tail.index('</tbody>'):]
page = head + brief + '<section class="grid">%s</section>\n' % "".join(cards) + tail
io.open(OUT, "w", encoding="utf-8").write(page); print("comparativa regenerada", len(page)//1024, "KB ->", OUT)
