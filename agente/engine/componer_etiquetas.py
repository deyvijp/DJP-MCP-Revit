# -*- coding: utf-8 -*-
"""Rotulos de estancia sobre una planta 3D (CPython con PIL, fuera de Revit).

Referencia: planta 3D nocturna con etiquetas en pastilla oscura (BATHROOM,
KITCHEN, LIVING ROOM...). Los rotulos los pone Pascore por coordenadas del
modelo (vistas3d.rotulos), no la IA: salen legibles y en su sitio. Se aplican
sobre la base de Revit y otra vez, igual, sobre el resultado del pase de IA.

    python3 componer_etiquetas.py planta.png rotulos.json salida.png [--claro] [--ia]

Sin --ia deja ademas salida_base.png (sin rotulos) y salida_PROMPT.txt para el pase
de IA; con --ia la entrada ya es el render de la IA y solo pone los rotulos.

rotulos.json: [{"nombre": "SALA", "u": 0.42, "v": 0.63}, ...]  (u, v de 0 a 1)
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def letra(tam):
    for ruta in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf",
                 "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(ruta, tam)
        except Exception:
            pass
    return ImageFont.load_default()


def poner(entrada, rotulos, salida, claro=False, base_ia=False):
    im = Image.open(entrada).convert("RGBA")
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    tam = max(14, int(im.width * 0.016))
    f = letra(tam)
    fondo = (250, 248, 244, 225) if claro else (58, 44, 34, 215)
    borde = (120, 110, 100, 255) if claro else (196, 160, 112, 255)
    tinta = (40, 36, 32, 255) if claro else (246, 238, 226, 255)
    ocupado = []
    for r in rotulos:
        texto = r["nombre"].upper()
        x, y = r["u"] * im.width, r["v"] * im.height
        if not (0 <= x <= im.width and 0 <= y <= im.height):
            continue
        w = d.textlength(texto, font=f)
        pad_x, pad_y = tam * 0.9, tam * 0.45
        caja = [x - w / 2 - pad_x, y - tam / 2 - pad_y, x + w / 2 + pad_x, y + tam / 2 + pad_y]
        # Si pisa otro rotulo, se baja lo justo.
        for o in ocupado:
            if not (caja[2] < o[0] or caja[0] > o[2] or caja[3] < o[1] or caja[1] > o[3]):
                desp = o[3] - caja[1] + 6
                caja = [caja[0], caja[1] + desp, caja[2], caja[3] + desp]
        ocupado.append(caja)
        d.rounded_rectangle(caja, radius=tam * 0.5, fill=fondo, outline=borde, width=max(1, tam // 10))
        d.text(((caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2), texto, fill=tinta, font=f, anchor="mm")
    Image.alpha_composite(im, capa).convert("RGB").save(salida)
    if not base_ia:
        guardar_base_y_prompt(entrada, salida)
    return salida


def guardar_base_y_prompt(entrada, salida):
    """El pase de IA va sobre la planta SIN rotulos (la IA deforma el texto); luego se
    vuelve a correr este script sobre el resultado para poner los mismos rotulos."""
    raiz = os.path.splitext(salida)[0]
    base = raiz + "_base.png"
    Image.open(entrada).convert("RGB").save(base)
    ia = os.path.basename(raiz) + "_base_IA.png"
    texto = u"""PASE IA - planta 3D con rotulos (paso 1 de 2)

Adjunta la imagen {base} (la planta SIN rotulos) y pide:

Convierte esta planta 3D vista desde arriba en un render fotorrealista nocturno de
interiorismo: suelo de madera clara, paredes blancas calidas, alfombras, textiles
claros, plantas de interior, lamparas y apliques encendidos con luz calida de 3000 K,
sombras suaves, fondo negro.

RESPETA EXACTAMENTE: cada muro, puerta y ventana; cada mueble, cama, sofa, mesa,
encimera y sanitario en su posicion, tamano y orientacion; la camara y el encuadre.
No escribas ningun texto ni rotulo. No muevas ni anadas muebles.

Guarda el resultado como {ia}.

Paso 2 (Pascore): python3 componer_etiquetas.py {ia} <rotulos.json> {final} --ia
pone los mismos rotulos, en su sitio, sobre el render.
""".format(base=os.path.basename(base), ia=ia, final=os.path.basename(raiz) + "_IA.png")
    with open(raiz + "_PROMPT.txt", "w", encoding="utf-8") as f:
        f.write(texto)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 3:
        print(__doc__)
        sys.exit(2)
    print(poner(args[0], json.load(open(args[1], encoding="utf-8")), args[2], "--claro" in sys.argv,
                "--ia" in sys.argv))
