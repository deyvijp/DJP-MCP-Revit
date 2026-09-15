# -*- coding: utf-8 -*-
"""Lamina 3D tipo Pinterest (CPython con PIL y numpy, fuera de Revit).

Toma las dos vistas exactas de Revit exportadas en blanco (exterior 3D y
planta 3D con la misma camara), les quita el fondo, las apila sobre un fondo
liso oscuro con sombra suave y escribe junto a la lamina el texto para el pase
de IA (Gemini/ChatGPT por chat, o por API si hay clave). La lamina base es la
fuente de verdad: el pase IA solo pone materiales y luz, y se revisa contra ella.

    python3 componer_lamina3d.py exterior.png planta.png salida.png [--nocturna|--dia] [--titulo "Casa X"]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONDO = {"nocturna": (43, 45, 49), "dia": (236, 234, 229)}
ANCHO, ALTO = 1600, 2400
MARGEN = 90
UMBRAL_BLANCO = 246


def recortar_fondo(ruta):
    """Fondo blanco conectado al borde -> transparente. Los blancos interiores
    (muros, techos) no se tocan porque no tocan el borde de la imagen."""
    im = Image.open(ruta).convert("RGB")
    a = np.asarray(im)
    blanco = (a >= UMBRAL_BLANCO).all(axis=2)
    # copy(): la imagen hecha con fromarray comparte memoria con numpy y el
    # relleno no escribe en ella (el fondo quedaba sin quitar).
    marca = Image.fromarray(np.where(blanco, 255, 0).astype(np.uint8), "L").copy()
    alto, ancho = blanco.shape
    for x, y in ((0, 0), (ancho - 1, 0), (0, alto - 1), (ancho - 1, alto - 1)):
        if marca.getpixel((x, y)) == 255:
            ImageDraw.floodfill(marca, (x, y), 128)
    fondo = np.asarray(marca) == 128
    alfa = np.where(fondo, 0, 255).astype(np.uint8)
    rgba = np.dstack([a, alfa])
    ys, xs = np.nonzero(alfa)
    if len(xs) == 0:
        raise ValueError("La vista esta vacia: " + ruta)
    caja = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return Image.fromarray(rgba, "RGBA").crop(caja)


def con_sombra(pieza, fondo_rgb, fuerza):
    """Sombra de contacto suave bajo la pieza (la maqueta 'flota' sobre el fondo)."""
    alfa = pieza.split()[3]
    sombra = Image.new("RGBA", pieza.size, (0, 0, 0, 0))
    negro = Image.new("RGBA", pieza.size, (0, 0, 0, int(255 * fuerza)))
    sombra.paste(negro, (0, 0), alfa)
    borde = int(max(pieza.size) * 0.03)
    lienzo = Image.new("RGBA", (pieza.width + borde * 4, pieza.height + borde * 4), fondo_rgb + (0,))
    lienzo.alpha_composite(sombra, (borde * 2 + borde // 2, borde * 2 + borde))
    lienzo = lienzo.filter(ImageFilter.GaussianBlur(borde * 0.9))
    lienzo.alpha_composite(pieza, (borde * 2, borde * 2))
    return lienzo, borde * 2


def componer(exterior, planta, salida, modo="nocturna", titulo=None):
    fondo = FONDO[modo]
    arriba = recortar_fondo(exterior)
    abajo = recortar_fondo(planta)
    lienzo = Image.new("RGBA", (ANCHO, ALTO), fondo + (255,))
    util_ancho = ANCHO - 2 * MARGEN
    alto_titulo = 110 if titulo else 0
    util_alto = ALTO - 2 * MARGEN - alto_titulo
    # Reparto vertical en proporcion a la altura de cada pieza a igual ancho.
    ha = arriba.height * util_ancho / arriba.width
    hb = abajo.height * util_ancho / abajo.width
    escala = min(1.0, (util_alto - 60) / (ha + hb))
    y = MARGEN + alto_titulo
    for pieza, h in ((arriba, ha), (abajo, hb)):
        w = int(util_ancho * escala)
        pieza = pieza.resize((w, int(h * escala)), Image.LANCZOS)
        con, desfase = con_sombra(pieza, fondo, 0.55 if modo == "nocturna" else 0.25)
        x = (ANCHO - w) // 2 - desfase
        lienzo.alpha_composite(con, (x, int(y) - desfase))
        y += h * escala + 60
    if titulo:
        dibujo = ImageDraw.Draw(lienzo)
        letra = None
        for ruta in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
            try:
                letra = ImageFont.truetype(ruta, 46)
                break
            except Exception:
                pass
        if letra is None:
            letra = ImageFont.load_default()
        tinta = (236, 237, 239) if modo == "nocturna" else (40, 42, 46)
        dibujo.text((MARGEN, MARGEN), titulo, fill=tinta, font=letra)
    lienzo.convert("RGB").save(salida)
    escribir_prompt(salida, modo)
    return salida


def escribir_prompt(salida, modo):
    luz = ("noche: cielo oscuro, fondo gris carbon liso, luz calida 3000 K, apliques de pared encendidos, "
           "luz interior calida por las ventanas, lamparas de mesa encendidas"
           if modo == "nocturna" else
           "dia: luz natural suave de media manana, sombras suaves, fondo claro liso")
    texto = u"""PASE IA - lamina 3D (exterior arriba, planta 3D abajo)

Adjunta la imagen {nombre} y pide:

Convierte esta lamina en un render arquitectonico fotorrealista, estilo maqueta
3D de presentacion inmobiliaria, con {luz}.

RESPETA EXACTAMENTE (no muevas, no quites, no anadas):
- la forma de la casa, cada muro, su altura y su posicion;
- cada puerta y cada ventana: posicion, ancho y tipo;
- cada mueble, cama, sofa, mesa, sanitario y encimera: posicion, tamano y orientacion;
- la camara, el encuadre y las proporciones de las dos vistas.

PUEDES MEJORAR: materiales (paredes blancas lisas, madera natural en suelos y
revestimientos, piedra gris en exteriores), texturas textiles, cesped y arbustos
bajos junto a la casa, iluminacion y sombras suaves.

Formato: vertical 2:3, misma composicion (exterior arriba, planta 3D abajo),
sin textos, sin marcas de agua. No muevas ni anadas elementos.

Guarda el resultado como {ia} y revisalo contra la base superponiendolas al 50 %:
si algo se movio o aparecio, se descarta.
""".format(nombre=os.path.basename(salida), luz=luz,
           ia=os.path.splitext(os.path.basename(salida))[0] + "_IA.png")
    with open(os.path.splitext(salida)[0] + "_PROMPT.txt", "w", encoding="utf-8") as f:
        f.write(texto)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    modo = "dia" if "--dia" in sys.argv else "nocturna"
    titulo = None
    if "--titulo" in sys.argv:
        titulo = sys.argv[sys.argv.index("--titulo") + 1]
        args = [a for a in args if a != titulo]
    if len(args) != 3:
        print(__doc__)
        sys.exit(2)
    print(componer(args[0], args[1], args[2], modo, titulo))
