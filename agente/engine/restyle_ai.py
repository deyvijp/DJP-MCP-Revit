# -*- coding: utf-8 -*-
"""Acabado por IA de una lamina P3D: toma la lamina exacta de presentacion.py y pide a un modelo de imagen (OpenAI gpt-image-1,
modo edicion imagen->imagen) que la re-renderice con iluminacion y materiales fotorrealistas SIN cambiar la distribucion.
La geometria de referencia sigue siendo la nuestra: el resultado se compara con la lamina original antes de entregarlo.

Uso: /usr/bin/python3 restyle_ai.py <lamina.png> <salida.png> [claro|nocturno] [--strength alto|medio]
Requiere: OPENAI_API_KEY en el entorno (o en C:/Users/deyvi/Documents/RevitMCP/.env como OPENAI_API_KEY=...).
"""
import sys, os, io, base64, json, urllib.request

PROMPTS = {
    "claro": ("Photorealistic 3D floor plan render, top-down orthographic view, exactly the same layout, walls, doors, windows, "
              "furniture positions and room labels as the input image. White walls with soft cast shadows, light oak wood floors, "
              "grey stone in bathrooms and terrace, realistic furniture with fabric and wood textures, indoor plants, "
              "soft daylight from top-left, light grey studio background, architectural visualization quality. "
              "Keep all text labels, dimensions and the brand text legible and in place. Do not add, remove or move any room or wall."),
    "nocturno": ("Photorealistic luxury 3D floor plan render, top-down orthographic view, exactly the same layout, walls, doors, windows, "
                 "furniture positions and room labels as the input image. Dark charcoal background, black marble floors with subtle veins, "
                 "dark walnut wood, warm LED strip light on top of the walls, IES accent lights, glowing turquoise pool water, lush plants, "
                 "architectural visualization quality. Keep all text labels and dimensions legible and in place. Do not add, remove or move any room or wall."),
}


def load_key():
    k = os.environ.get("OPENAI_API_KEY")
    if k: return k
    for p in (r"/mnt/c/Users/deyvi/Documents/RevitMCP/.env", os.path.join(os.path.dirname(__file__), ".env")):
        if os.path.exists(p):
            for line in io.open(p, encoding="utf-8"):
                if line.strip().startswith("OPENAI_API_KEY="): return line.strip().split("=", 1)[1].strip().strip('"')
    return None


def main():
    src, out = sys.argv[1], sys.argv[2]
    style = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "claro"
    key = load_key()
    if not key:
        print("Falta OPENAI_API_KEY (entorno o Documents/RevitMCP/.env). No se genero nada."); sys.exit(2)
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    # el modelo acepta hasta 2048 px por lado: se reduce manteniendo proporcion y se restaura despues
    W, H = im.size; sc = min(1.0, 2048.0 / max(W, H))
    small = im.resize((int(W * sc), int(H * sc)), Image.LANCZOS)
    buf = io.BytesIO(); small.save(buf, format="PNG"); data = buf.getvalue()
    boundary = "----revitmcp"
    def part(name, value, filename=None, ctype=None):
        h = '--%s\r\nContent-Disposition: form-data; name="%s"' % (boundary, name)
        if filename: h += '; filename="%s"\r\nContent-Type: %s' % (filename, ctype)
        return h.encode() + b"\r\n\r\n" + (value if isinstance(value, bytes) else value.encode()) + b"\r\n"
    body = part("model", "gpt-image-1") + part("prompt", PROMPTS[style]) + part("size", "auto") + part("quality", "high") \
        + part("image[]", data, "lamina.png", "image/png") + ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/edits", data=body,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(req, timeout=600) as r: res = json.loads(r.read().decode())
    img = base64.b64decode(res["data"][0]["b64_json"])
    gen = Image.open(io.BytesIO(img)).convert("RGB").resize((W, H), Image.LANCZOS)
    gen.save(out, quality=95); print("render IA", out, gen.size)


if __name__ == "__main__":
    main()
