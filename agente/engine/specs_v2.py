# -*- coding: utf-8 -*-
"""Diez opciones v2: 3 dormitorios, 2 banos, lavadero junto a cocina, entrada a vestibulo/sala, un comedor, puertas en esquina.
python3 specs_v2.py -> comprueba geometria (solapes, huecos, cobertura 96) y escribe specs.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
S, D, H, B, C, P, V, X = "social", "privado", "humedo", "humedo", "circ", "circ", "serv", "ext"

OPTS = [
 dict(id=1, file="Op01_Vestibulo_Central", name="Vestíbulo central", entry=[5.3, 0],
  rooms=[["Sala-Comedor",S,0,0,4.6,4.6],["Dormitorio 3",D,0,4.6,4.6,8],["Vestíbulo",C,4.6,0,6.0,3.6],["Cocina",H,6.0,0,9.0,3.6],["Lavadero",V,9.0,0,12,1.6],["Baño suite",B,9.0,1.6,12,3.6],
         ["Pasillo",C,4.6,3.6,9.0,4.6],["Pasillo",C,4.6,4.6,6.3,5.6],["Baño 2",B,4.6,5.6,6.3,8],["Dormitorio 2",D,6.3,4.6,9.0,8],["Dormitorio 1",D,9.0,3.6,12,8]],
  doors=[[6.0,0.6,6.0,1.5],[9.0,0.5,9.0,1.3],[10.0,3.6,10.7,3.6],[4.6,4.7,4.6,5.5],[4.8,5.6,5.5,5.6],[6.5,4.6,7.3,4.6],[9.0,3.7,9.0,4.5]],
  open=[[4.6,0,4.6,3.6],[4.6,3.6,6.0,3.6]]),
 dict(id=2, file="Op02_Pasillo_L", name="Pasillo en L", entry=[5.4, 0],
  rooms=[["Sala-Comedor",S,0,0,4.8,4.6],["Dormitorio 3",D,0,4.6,4.8,8],["Vestíbulo",C,4.8,0,6.3,2.4],["Pasillo",C,4.8,2.4,6.3,5.8],["Baño 2",B,4.8,5.8,6.3,8],
         ["Cocina",H,6.3,0,12,2.3],["Lavadero",V,6.3,2.3,8.0,3.9],["Pasillo",C,6.3,3.9,8.0,6.1],["Baño 1",B,6.3,6.1,8.0,8],["Dormitorio 1",D,8.0,2.3,12,5.3],["Dormitorio 2",D,8.0,5.3,12,8]],
  doors=[[6.3,0.6,6.3,1.5],[6.5,2.3,7.2,2.3],[4.8,4.7,4.8,5.5],[5.0,5.8,5.7,5.8],[6.5,6.1,7.2,6.1],[8.0,4.3,8.0,5.1],[8.0,5.3,8.0,6.1]],
  open=[[4.8,0,4.8,2.4],[4.8,2.4,6.3,2.4]]),
 dict(id=3, file="Op03_Bandas", name="Bandas: día al sur, noche al norte", entry=[2.6, 0],
  rooms=[["Sala",S,0,0,4.4,3.8],["Comedor",S,4.4,0,7.2,3.8],["Cocina",H,7.2,0,10.2,3.8],["Lavadero",V,10.2,0,12,3.8],
         ["Pasillo",C,3.2,3.8,9.3,5.0],["Dormitorio 1",D,0,3.8,3.2,8],["Baño 1",B,3.2,5.0,4.7,8],["Baño 2",B,4.7,5.0,6.2,8],["Dormitorio 2",D,6.2,5.0,9.3,8],["Dormitorio 3",D,9.3,3.8,12,8]],
  doors=[[3.2,4.0,3.2,4.8],[3.4,5.0,4.1,5.0],[4.9,5.0,5.6,5.0],[6.4,5.0,7.2,5.0],[9.3,4.0,9.3,4.8],[10.2,0.6,10.2,1.4],[7.2,1.0,7.2,1.9]],
  open=[[4.4,0,4.4,3.8],[3.2,3.8,7.2,3.8]]),
 dict(id=4, file="Op04_Tres_Modulos", name="Tres módulos de 4 m", entry=[4.7, 0], columns=[[0,4,8,12],[0,4.6,8]],
  rooms=[["Sala",S,0,0,4,4.4],["Dormitorio 3",D,0,4.4,4,8],["Recibidor",C,4,0,5.4,3.0],["Comedor",S,5.4,0,8,3.0],["Pasillo",C,4,3.0,8,4.4],["Pasillo",C,4,4.4,5.5,5.4],
         ["Baño 1",B,4,5.4,5.5,8],["Clóset",D,5.5,4.4,6.8,6.2],["Pasillo",C,6.8,4.4,8,6.2],["Baño 2",B,5.5,6.2,8,8],["Cocina",H,8,0,10.8,2.3],["Lavadero",V,10.8,0,12,2.3],["Dormitorio 1",D,8,2.3,12,5.3],["Dormitorio 2",D,8,5.3,12,8]],
  doors=[[4,4.5,4,5.3],[4.2,5.4,4.9,5.4],[5.7,4.4,6.4,4.4],[7.0,6.2,7.7,6.2],[8,3.1,8,3.9],[8,5.3,8,6.1],[10.8,0.5,10.8,1.3]],
  open=[[4,0,4,3.0],[5.4,0,5.4,3.0],[4,3.0,5.4,3.0],[8,0,8,2.3]]),
 dict(id=5, file="Op05_Sala_Abierta", name="Sala abierta con suite", entry=[2.3, 0],
  rooms=[["Sala-Comedor",S,0,0,4.6,4.6],["Dormitorio 3",D,0,4.6,4.6,8],["Cocina",H,4.6,0,7.4,3.6],["Lavadero",V,7.4,0,9.0,1.6],["Baño 2",B,7.4,1.6,9.0,3.6],
         ["Pasillo",C,4.6,3.6,9.0,4.6],["Pasillo",C,4.6,4.6,6.1,5.6],["Clóset",D,4.6,5.6,6.1,8],["Dormitorio 2",D,6.1,4.6,9.0,8],["Vestidor",D,9.0,0,12,1.6],["Baño suite",B,9.0,1.6,12,3.2],["Dormitorio 1",D,9.0,3.2,12,8]],
  doors=[[7.4,0.5,7.4,1.3],[7.6,3.6,8.3,3.6],[4.6,4.7,4.6,5.5],[4.8,5.6,5.5,5.6],[6.3,4.6,7.1,4.6],[9.0,3.7,9.0,4.5],[10.0,3.2,10.7,3.2],[10.0,1.6,10.8,1.6]],
  open=[[4.6,0,4.6,3.6],[4.6,3.6,4.6,4.6]]),
 dict(id=6, file="Op06_Dormitorios_Este", name="Dormitorios al este", entry=[5.4, 0],
  rooms=[["Sala-Comedor",S,0,0,4.8,4.8],["Dormitorio 3",D,0,4.8,4.8,8],["Vestíbulo",C,4.8,0,7.5,1.6],["Baño 2",B,4.8,1.6,6.3,3.8],["Pasillo",C,4.8,3.8,6.3,5.8],["Baño 1",B,4.8,5.8,6.3,8],
         ["Pasillo",C,6.3,1.6,7.5,8],["Cocina",H,7.5,0,10.4,2.3],["Lavadero",V,10.4,0,12,2.3],["Dormitorio 1",D,7.5,2.3,12,5.3],["Dormitorio 2",D,7.5,5.3,12,8]],
  doors=[[7.5,0.4,7.5,1.3],[10.4,0.5,10.4,1.3],[6.3,2.0,6.3,2.7],[4.8,4.9,4.8,5.7],[5.0,5.8,5.7,5.8],[7.5,2.5,7.5,3.3],[7.5,5.5,7.5,6.3]],
  open=[[4.8,0,4.8,1.6],[6.3,1.6,7.5,1.6]]),
 dict(id=7, file="Op07_Villa_Lateral", name="Villa con entrada lateral", entry=[0, 2.0],
  rooms=[["Sala",S,0,0,4.4,4.0],["Comedor-Cocina",H,0,4.0,3.0,8],["Lavadero",V,3.0,4.0,4.4,5.8],["Despensa",V,3.0,5.8,4.4,8],["Baño 1",B,4.4,0,6.2,3.0],["Baño 2",B,6.2,0,8.0,3.0],
         ["Pasillo",C,4.4,3.0,8.0,5.0],["Dormitorio 3",D,4.4,5.0,8.0,8],["Dormitorio 1",D,8.0,0,12,3.8],["Dormitorio 2",D,8.0,3.8,12,8]],
  doors=[[4.6,3.0,5.3,3.0],[6.4,3.0,7.1,3.0],[4.6,5.0,5.4,5.0],[8.0,3.0,8.0,3.8],[8.0,4.1,8.0,4.9],[3.0,4.6,3.0,5.3],[3.0,6.4,3.0,7.1]],
  open=[[0,4.0,3.0,4.0],[4.4,3.0,4.4,4.0]]),
 dict(id=8, file="Op08_Galeria", name="Galería frontal", entry=[2.5, 0],
  rooms=[["Galería",X,0,0,4.8,1.8],["Sala",S,0,1.8,4.8,5.2],["Dormitorio 3",D,0,5.2,4.8,8],["Cocina-Comedor",H,4.8,0,7.0,3.2],["Pasillo",C,4.8,3.2,7.0,4.4],["Pasillo",C,4.8,4.4,6.0,6.0],["Clóset",D,6.0,4.4,7.0,6.0],
         ["Baño 1",B,4.8,6.0,6.5,8],["Baño 2",B,6.5,6.0,8.4,8],["Pasillo",C,7.0,3.2,8.4,6.0],["Lavadero",V,7.0,0,8.4,3.2],["Dormitorio 1",D,8.4,1.8,12,5.2],["Dormitorio 2",D,8.4,5.2,12,8],["Vestidor",D,8.4,0,12,1.8]],
  doors=[[2.0,1.8,3.0,1.8],[7.0,0.5,7.0,1.2],[4.8,5.2,4.8,6.0],[6.0,4.8,6.0,5.6],[5.0,6.0,5.7,6.0],[7.2,6.0,7.9,6.0],[8.4,3.4,8.4,4.2],[8.4,5.2,8.4,6.0],[10.0,1.8,10.8,1.8]],
  open=[[4.8,1.8,4.8,3.2],[4.8,3.2,4.8,4.4]]),
 dict(id=9, file="Op09_Nucleo_Central", name="Núcleo húmedo central", entry=[5.3, 0],
  rooms=[["Sala-Comedor",S,0,0,4.6,4.8],["Dormitorio 3",D,0,4.8,4.6,8],["Vestíbulo",C,4.6,0,6.0,3.4],["Cocina",H,6.0,0,8.6,3.4],["Lavadero",V,8.6,0,12,1.5],["Dormitorio 1",D,8.6,1.5,12,5.3],["Dormitorio 2",D,8.6,5.3,12,8],
         ["Pasillo",C,4.6,3.4,8.6,4.6],["Pasillo",C,4.6,4.6,6.1,5.8],["Baño 2",B,4.6,5.8,6.1,8],["Baño 1",B,6.1,4.6,7.6,6.8],["Pasillo",C,7.6,4.6,8.6,6.8],["Clóset",D,6.1,6.8,8.6,8]],
  doors=[[6.0,0.6,6.0,1.5],[8.6,0.4,8.6,1.2],[8.6,3.6,8.6,4.4],[8.6,5.3,8.6,6.1],[4.6,4.9,4.6,5.7],[4.8,5.8,5.5,5.8],[6.3,4.6,7.0,4.6],[7.8,6.8,8.5,6.8]],
  open=[[4.6,0,4.6,3.4],[4.6,3.4,6.0,3.4]]),
 dict(id=10, file="Op10_Home_Office", name="Home office", entry=[5.3, 0],
  rooms=[["Sala-Comedor",S,0,0,4.6,4.6],["Dormitorio 3",D,0,4.6,4.6,8],["Vestíbulo",C,4.6,0,6.0,3.6],["Estudio",D,6.0,0,7.7,2.8],["Clóset",D,6.0,2.8,7.7,3.6],["Cocina",H,7.7,0,10.2,3.6],["Lavadero",V,10.2,0,12,1.6],["Baño suite",B,10.2,1.6,12,3.6],
         ["Pasillo",C,4.6,3.6,9.0,4.6],["Pasillo",C,4.6,4.6,6.3,5.6],["Baño 2",B,4.6,5.6,6.3,8],["Dormitorio 2",D,6.3,4.6,9.0,8],["Dormitorio 1",D,9.0,3.6,12,8]],
  doors=[[6.0,0.6,6.0,1.4],[6.2,3.6,6.9,3.6],[7.9,3.6,8.7,3.6],[10.2,0.5,10.2,1.3],[10.6,3.6,11.3,3.6],[4.6,4.7,4.6,5.5],[4.8,5.6,5.5,5.6],[6.5,4.6,7.3,4.6],[9.0,3.7,9.0,4.5]],
  open=[[4.6,0,4.6,3.6],[4.6,3.6,6.0,3.6]]),
]


def check():
    bad = []
    for o in OPTS:
        rs = o["rooms"]; tot = 0
        for i, a in enumerate(rs):
            if not (0 <= a[2] < a[4] <= 12 and 0 <= a[3] < a[5] <= 8): bad.append("fuera op%d %s" % (o["id"], a[0]))
            tot += (a[4] - a[2]) * (a[5] - a[3])
            for b in rs[i + 1:]:
                if a[2] < b[4] - 1e-9 and b[2] < a[4] - 1e-9 and a[3] < b[5] - 1e-9 and b[3] < a[5] - 1e-9: bad.append("solape op%d %s/%s" % (o["id"], a[0], b[0]))
        if abs(tot - 96) > 0.05:
            # localizar huecos en malla de 0.1
            holes = []
            for ix in range(120):
                for iy in range(80):
                    x, y = ix / 10.0 + 0.05, iy / 10.0 + 0.05
                    if not any(r[2] <= x <= r[4] and r[3] <= y <= r[5] for r in rs): holes.append((round(x, 2), round(y, 2)))
            hx = sorted(set(h[0] for h in holes)); hy = sorted(set(h[1] for h in holes))
            bad.append("cobertura op%d = %.2f | huecos x %s..%s y %s..%s (%d celdas)" % (o["id"], tot, hx[:1], hx[-1:], hy[:1], hy[-1:], len(holes)))
    return bad


if __name__ == "__main__":
    bad = check()
    if bad: print("\n".join(bad)); sys.exit(1)
    json.dump(OPTS, open(os.path.join(HERE, "specs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("specs.json escrito: %d opciones" % len(OPTS))
