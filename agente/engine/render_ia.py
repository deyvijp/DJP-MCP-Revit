# -*- coding: utf-8 -*-
"""Acabado fotorrealista de una lamina o vista con la suscripcion de ChatGPT
(Codex genera imagenes con su herramienta interna), sin clave de API.

    python3 render_ia.py <base.png> <salida.png> [--estilo nocturno|dia|acuarela|maqueta] [--nota "..."]

La base de Revit manda: el prompt exige conservar muros, huecos, muebles y camara.
El resultado se revisa siempre contra la base (superponer al 50 %); si algo se
movio, se descarta. Si el archivo de salida termina en _IA.png y existe un
rotulos.json al lado de la base, los rotulos se ponen despues con
componer_etiquetas.py --ia (la IA no escribe textos).
"""
import os
import shutil
import subprocess
import sys
import tempfile

ESTILOS = {
    "nocturno": ("render fotorrealista nocturno: fondo negro, luz calida de 3000 K, apliques y lamparas "
                 "encendidas, suelo de madera clara, paredes blancas calidas, textiles claros, plantas de interior"),
    "dia": "render fotorrealista de dia: luz natural suave, sombras suaves, fondo claro liso, materiales reales",
    "acuarela": ("ilustracion arquitectonica a acuarela y tinta sobre papel crema: lineas finas, lavados suaves, "
                 "vegetacion en acuarela, cielo casi blanco"),
    "maqueta": ("maqueta 3D de presentacion inmobiliaria, fotorrealista, fondo gris carbon liso, luz calida, "
                "paredes blancas, madera natural, cesped y arbustos bajos"),
}

PROMPT = u"""Usa tu herramienta de generacion de imagenes (imagegen) en modo edicion sobre la imagen adjunta y
guarda el resultado EXACTAMENTE en: {salida}

Convierte la imagen en: {estilo}.

RESPETA EXACTAMENTE, sin mover, quitar ni anadir nada: la forma del edificio, cada muro, cada puerta y cada
ventana en su posicion y tamano; cada mueble, cama, sofa, mesa, encimera y sanitario en su posicion,
tamano y orientacion; la camara, el encuadre y las proporciones. No escribas textos ni rotulos.
{nota}
Al terminar responde solo con la ruta del archivo guardado."""


def codex():
    for nombre in ("codex", "codex.exe", "codex.cmd"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for ruta in (os.path.expanduser("~/.nvm/versions/node/v22.22.1/bin/codex"), os.path.expanduser("~/.local/bin/codex"),
                 os.path.expandvars(r"%USERPROFILE%\.codex\bin\codex.exe")):
        if os.path.isfile(ruta):
            return ruta
    return None


def render(base, salida, estilo="nocturno", nota=""):
    exe = codex()
    if exe is None:
        raise RuntimeError("No encuentro Codex: instálalo y entra con tu cuenta de ChatGPT (/instalar codex en el chat).")
    salida = os.path.abspath(salida)
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    carpeta = tempfile.mkdtemp(prefix="pascore_render_")
    prompt = PROMPT.format(salida=salida, estilo=ESTILOS.get(estilo, estilo), nota=("Ademas: " + nota) if nota else "")
    args = [exe, "exec", "--skip-git-repo-check", "-C", carpeta,
            "-c", 'approval_policy="never"', "-c", 'sandbox_mode="danger-full-access"',
            "-i", os.path.abspath(base), "-o", os.path.join(carpeta, "ultimo.txt"), prompt]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    if not os.path.isfile(salida):
        # Codex a veces deja la imagen en su carpeta y solo dice la ruta.
        texto = (r.stdout or "") + open(os.path.join(carpeta, "ultimo.txt"), encoding="utf-8").read() \
            if os.path.isfile(os.path.join(carpeta, "ultimo.txt")) else (r.stdout or "")
        for palabra in texto.split():
            p = palabra.strip("`'\"()., ")
            if p.lower().endswith(".png") and os.path.isfile(p):
                shutil.copy(p, salida)
                break
    shutil.rmtree(carpeta, ignore_errors=True)
    if not os.path.isfile(salida):
        raise RuntimeError("Codex no entregó la imagen. " + ((r.stderr or "")[-300:]))
    return salida


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    estilo = a[a.index("--estilo") + 1] if "--estilo" in a else "nocturno"
    nota = a[a.index("--nota") + 1] if "--nota" in a else ""
    print(render(a[0], a[1], estilo, nota))
