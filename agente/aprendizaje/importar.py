# -*- coding: utf-8 -*-
"""Importa los historiales que nos envían los arquitectos (Python 3, fuera de Revit).

En su equipo escriben «exportar historial» en el chat de Pascore y nos mandan el
.zip (Documentos\\Pascore\\historial\\Pascore_historial_<equipo>_<fecha>.zip).
Aquí:

    python3 importar.py <carpeta con los .zip> [salida]

deja en `salida` (por defecto ./entrenamiento):
  corpus.jsonl   un mensaje por línea, sin repetidos entre exportaciones
  revisar.md     las correcciones del usuario (lo que Pascore hizo mal y cómo lo
                 quería) con la respuesta de Pascore que corrigen, para revisarlas

Nada de esto entra solo en Pascore: lo que valga se contrasta con el reglamento
y pasa, revisado, a conocimiento/*.md o a las reglas del motor con su prueba.
"""
import json
import os
import re
import sys
import zipfile

# Frases con las que alguien corrige o enseña (del uso real del estudio).
CORRECCION = re.compile(
    r"\b(no est[aá] bien|est[aá] mal|mal hecho|corrige|corr[ií]gelo|arregla|no qued[oó]|"
    r"no se ve|f[ií]jate|recuerda|debe(s|r[ií]a)?|deber[ií]as|tiene que|tienes que|falta|faltan|"
    r"no (es|son) as[ií]|as[ií] no|error|equivocad|en mi oficina|nosotros (usamos|hacemos|ponemos)|"
    r"siempre (va|van|se)|nunca (va|van|se))\b", re.I)


def _conversaciones(z):
    """[(sesion, [mensajes])] de un .zip exportado."""
    salida = []
    for nombre in z.namelist():
        if not nombre.startswith("conversacion") or not nombre.endswith(".json"):
            continue
        try:
            datos = json.loads(z.read(nombre).decode("utf-8-sig"))
        except ValueError:
            continue
        for c in (datos if isinstance(datos, list) else [datos]):
            if isinstance(c, dict) and isinstance(c.get("mensajes"), list):
                salida.append((c.get("sesion") or "?", c["mensajes"]))
    return salida


def importar(carpeta, salida):
    os.makedirs(salida, exist_ok=True)
    vistos, filas, correcciones = set(), [], []
    zips = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(".zip"))
    for nombre in zips:
        with zipfile.ZipFile(os.path.join(carpeta, nombre)) as z:
            try:
                man = json.loads(z.read("manifiesto.json").decode("utf-8"))
            except (KeyError, ValueError):
                man = {}
            for sesion, mensajes in _conversaciones(z):
                anterior = None
                for m in mensajes:
                    texto = (m.get("texto") or "").strip()
                    quien = m.get("quien") or "?"
                    clave = (man.get("equipo"), sesion, m.get("hora"), quien, texto[:200])
                    if not texto or clave in vistos:
                        anterior = m if quien != "Tú" else anterior
                        continue
                    vistos.add(clave)
                    fila = {"equipo": man.get("equipo"), "pais": man.get("pais"), "version": man.get("version"),
                            "sesion": sesion, "hora": m.get("hora"), "quien": quien, "texto": texto}
                    filas.append(fila)
                    if quien == "Tú" and CORRECCION.search(texto) and not texto.startswith("/"):
                        correcciones.append((fila, (anterior or {}).get("texto", "")))
                    if quien != "Tú":
                        anterior = m
    with open(os.path.join(salida, "corpus.jsonl"), "w", encoding="utf-8") as f:
        for fila in filas:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    with open(os.path.join(salida, "revisar.md"), "w", encoding="utf-8") as f:
        f.write("# Correcciones para revisar\n\n%d historiales, %d mensajes, %d correcciones.\n\n"
                % (len(zips), len(filas), len(correcciones)))
        f.write("Cada una: contrastar con el reglamento y, si vale, pasarla a conocimiento/*.md o a una "
                "regla del motor con su prueba. No se aplica nada sin revisar.\n")
        for i, (fila, antes) in enumerate(correcciones, 1):
            f.write("\n## %d. Equipo %s · %s · %s\n\n" % (i, fila["equipo"], fila["pais"], fila["hora"]))
            if antes:
                f.write("**Pascore dijo:** %s\n\n" % antes.replace("\n", " ")[:600])
            f.write("**El usuario corrigió:** %s\n\n- [ ] Revisado  - [ ] Pasado a conocimiento o regla\n"
                    % fila["texto"].replace("\n", " "))
    return {"historiales": len(zips), "mensajes": len(filas), "correcciones": len(correcciones)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    r = importar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "entrenamiento")
    print("%(historiales)d historiales, %(mensajes)d mensajes, %(correcciones)d correcciones para revisar" % r)
