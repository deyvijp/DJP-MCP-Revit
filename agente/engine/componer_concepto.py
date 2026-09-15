# -*- coding: utf-8 -*-
"""Lamina de concepto (CPython con PIL y numpy, fuera de Revit).

Referencia: "SMALL SPACE DESIGN / Modern compact tropical house" (CivilMix):
perspectiva exterior arriba, las plantas abajo lado a lado con su nombre,
paleta de materiales a la derecha con muestras y codigos, titulo y marca.
Todo lo que sale del modelo es exacto (vistas de Revit y colores de sus
materiales); el acabado a acuarela o foto de la perspectiva es un pase de IA
opcional, con su texto de instrucciones al lado.

    python3 componer_concepto.py salida.png --exterior ext.png --planta "PLANTA BAJA=n1.png" \\
        [--planta "PLANTA ALTA=n2.png"] [--paleta paleta.json] --titulo "CASA X" \\
        [--subtitulo "Vivienda de dos niveles"] [--marca "Pascore"]

paleta.json: [{"nombre": "Hormigon", "rgb": [200, 198, 192]}, ...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from componer_lamina3d import recortar_fondo

ANCHO, ALTO = 1800, 2250
PAPEL = (245, 242, 235)
TINTA = (40, 41, 43)
TENUE = (110, 108, 104)
LINEA = (190, 186, 178)
MARGEN = 80
COLUMNA = 300  # paleta a la derecha


def letra(tam, negrita=False):
    nombres = ["DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf"]
    for n in nombres:
        for base in ("/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/"):
            try:
                return ImageFont.truetype(base + n, tam)
            except Exception:
                pass
    for n in (("arialbd.ttf" if negrita else "arial.ttf"),):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + n, tam)
        except Exception:
            pass
    return ImageFont.load_default()


def encajar(im, ancho, alto):
    e = min(ancho / im.width, alto / im.height)
    return im.resize((max(1, int(im.width * e)), max(1, int(im.height * e))), Image.LANCZOS)


def sombra_suave(lienzo, pieza, x, y, fuerza=0.18):
    alfa = pieza.split()[3]
    sombra = Image.new("RGBA", pieza.size, (0, 0, 0, 0))
    sombra.paste(Image.new("RGBA", pieza.size, (0, 0, 0, int(255 * fuerza))), (0, 0), alfa)
    b = int(max(pieza.size) * 0.02) + 2
    capa = Image.new("RGBA", (pieza.width + 4 * b, pieza.height + 4 * b), (0, 0, 0, 0))
    capa.alpha_composite(sombra, (2 * b + b // 2, 2 * b + b))
    capa = capa.filter(ImageFilter.GaussianBlur(b))
    lienzo.alpha_composite(capa, (x - 2 * b, y - 2 * b))
    lienzo.alpha_composite(pieza, (x, y))


def componer(salida, exterior, plantas, paleta, titulo, subtitulo=None, marca=None):
    lienzo = Image.new("RGBA", (ANCHO, ALTO), PAPEL + (255,))
    d = ImageDraw.Draw(lienzo)
    d.text((MARGEN, MARGEN - 10), titulo.upper(), fill=TINTA, font=letra(76, True))
    if subtitulo:
        d.text((MARGEN, MARGEN + 82), subtitulo.upper(), fill=TENUE, font=letra(30))
    if marca:
        f = letra(40, True)
        w = d.textlength(marca, font=f)
        d.text((ANCHO - MARGEN - w, MARGEN), marca, fill=TINTA, font=f)

    arriba = MARGEN + 150
    util_w = ANCHO - 2 * MARGEN - COLUMNA - 30
    alto_ext = int((ALTO - arriba - MARGEN) * 0.50)
    if exterior:
        ext = encajar(recortar_fondo(exterior), util_w, alto_ext)
        sombra_suave(lienzo, ext, MARGEN + (util_w - ext.width) // 2, arriba + (alto_ext - ext.height) // 2)

    y_pl = arriba + alto_ext + 50
    alto_pl = ALTO - y_pl - MARGEN - 70
    n = max(1, len(plantas))
    hueco = 40
    ancho_pl = (util_w - hueco * (n - 1)) // n
    for i, (nombre, ruta) in enumerate(plantas):
        pl = encajar(recortar_fondo(ruta), ancho_pl, alto_pl)
        x = MARGEN + i * (ancho_pl + hueco)
        lienzo.alpha_composite(pl, (x + (ancho_pl - pl.width) // 2, y_pl + (alto_pl - pl.height) // 2))
        d.text((x, y_pl + alto_pl + 22), nombre.upper(), fill=TINTA, font=letra(30, True))

    # Paleta de materiales: muestras planas con nombre y codigo, como en la referencia.
    if paleta:
        x = ANCHO - MARGEN - COLUMNA + 30
        y = arriba + 40
        muestra = 110
        for m in paleta[:6]:
            r, g, b = m["rgb"]
            d.rectangle([x, y, x + COLUMNA - 30, y + muestra], fill=(r, g, b), outline=LINEA)
            y += muestra + 12
        y += 18
        d.text((x, y), "PALETA DE", fill=TINTA, font=letra(30, True))
        d.text((x, y + 36), "MATERIALES", fill=TINTA, font=letra(30, True))
        y += 92
        for m in paleta[:6]:
            r, g, b = m["rgb"]
            d.rectangle([x, y + 4, x + 26, y + 30], fill=(r, g, b), outline=LINEA)
            d.text((x + 38, y), m["nombre"][:18], fill=TINTA, font=letra(24))
            d.text((x + 38, y + 28), "#%02x%02x%02x" % (r, g, b), fill=TENUE, font=letra(20))
            y += 66
    lienzo.convert("RGB").save(salida)
    escribir_prompt(salida)
    return salida


def escribir_prompt(salida):
    texto = u"""PASE IA - lamina de concepto (perspectiva exterior)

Adjunta la imagen {nombre} y pide:

Convierte SOLO la perspectiva exterior de arriba en una ilustracion arquitectonica
de presentacion, estilo acuarela y tinta sobre papel crema (lineas finas, lavados
suaves, arboles y arbustos en acuarela, cielo casi blanco).

RESPETA EXACTAMENTE: la forma de la casa, cada muro, cada puerta y ventana, los
voladizos, la camara y el encuadre. NO toques las plantas de abajo, la paleta de
materiales, los textos ni el titulo: deben quedar identicos.

Puedes anadir: vegetacion baja junto a la casa, sombras suaves y 3 o 4 notas
tipo plano con linea de referencia (cubierta, lamas, voladizo) si ayudan.

Formato: el mismo tamano y composicion. Sin marcas de agua. Guarda el resultado
como {ia} y comparalo con la base: si algo de la casa cambio, se descarta.
""".format(nombre=os.path.basename(salida), ia=os.path.splitext(os.path.basename(salida))[0] + "_IA.png")
    with open(os.path.splitext(salida)[0] + "_PROMPT.txt", "w", encoding="utf-8") as f:
        f.write(texto)


if __name__ == "__main__":
    args = sys.argv[1:]
    def valor(nombre, varios=False):
        vals = [args[i + 1] for i, a in enumerate(args) if a == nombre and i + 1 < len(args)]
        return vals if varios else (vals[0] if vals else None)
    if not args or args[0].startswith("--"):
        print(__doc__)
        sys.exit(2)
    plantas = [tuple(p.split("=", 1)) for p in valor("--planta", True)]
    paleta = json.load(open(valor("--paleta"), encoding="utf-8")) if valor("--paleta") else []
    print(componer(args[0], valor("--exterior"), plantas, paleta, valor("--titulo") or "Proyecto",
                   valor("--subtitulo"), valor("--marca")))
