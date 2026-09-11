#!/usr/bin/env python3
"""Agente de Pascore: el cerebro que hay detras del panel de chat de Revit.

El panel del plugin no sabe nada de modelos de lenguaje. Manda texto aqui y
pinta lo que se le devuelva. Toda la inteligencia vive en este proceso, en
Python, que es donde conviene tenerla: se cambia sin recompilar el plugin, sin
reiniciar Revit y sin tocar la API de Autodesk.

Eso tambien es lo que permite que cada cliente use el modelo que quiera. El
proveedor se elige por variable de entorno; el plugin ni se entera.

Solo biblioteca estandar, a proposito: el agente tiene que arrancar en el
equipo del cliente sin pedirle que instale nada.

    PASCORE_MODELO      anthropic | openai | deepseek
    PASCORE_MODELO_ID   identificador concreto del modelo (opcional)
    ANTHROPIC_API_KEY / OPENAI_API_KEY / DEEPSEEK_API_KEY
    PASCORE_PUERTO      por defecto 8765
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUERTO = int(os.environ.get("PASCORE_PUERTO", "8765"))

# Cada proveedor: endpoint, variable de la clave y modelo por defecto.
PROVEEDORES = {
    "anthropic": {
        "url": "https://api.anthropic.com/v1/messages",
        "clave": "ANTHROPIC_API_KEY",
        "modelo": "claude-sonnet-5",
    },
    "openai": {
        "url": "https://api.openai.com/v1/chat/completions",
        "clave": "OPENAI_API_KEY",
        "modelo": "gpt-4o",
    },
    "deepseek": {
        "url": "https://api.deepseek.com/chat/completions",
        "clave": "DEEPSEEK_API_KEY",
        "modelo": "deepseek-chat",
    },
}

INSTRUCCIONES = (
    "Eres Pascore, el asistente de un estudio de arquitectura dominicano que "
    "trabaja en Revit. Respondes en espanol, breve y concreto. Conoces los "
    "reglamentos del MOPC y las convenciones de dibujo del estudio. Cuando una "
    "peticion exija tocar el modelo, di primero que vas a hacer y en que orden."
)

# Historial por sesion. El panel manda un identificador por conversacion.
_sesiones: dict[str, list[dict]] = {}
_candado = threading.Lock()


def cargar_env_del_usuario() -> None:
    """Lee Documents/RevitMCP/.env si existe. Es donde el estudio guarda las claves."""
    ruta = os.path.join(os.path.expanduser("~"), "Documents", "RevitMCP", ".env")
    if not os.path.isfile(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def configuracion() -> tuple[str | None, dict | None, str | None]:
    """Devuelve (proveedor, datos, clave) o (None, None, None) si falta algo."""
    nombre = (os.environ.get("PASCORE_MODELO") or "").strip().lower()
    if nombre not in PROVEEDORES:
        # Sin eleccion explicita: se usa el primero que tenga clave puesta.
        for cand, datos in PROVEEDORES.items():
            if os.environ.get(datos["clave"]):
                nombre = cand
                break
    if nombre not in PROVEEDORES:
        return None, None, None
    datos = PROVEEDORES[nombre]
    clave = os.environ.get(datos["clave"])
    return (nombre, datos, clave) if clave else (nombre, datos, None)


def sin_configurar(proveedor: str | None) -> str:
    if proveedor:
        variable = PROVEEDORES[proveedor]["clave"]
        return (
            f"Estoy en pie, pero me falta la clave de {proveedor}.\n\n"
            f"Pon {variable} en el entorno o en Documents\\RevitMCP\\.env y reinicia el agente."
        )
    return (
        "Estoy en pie, pero no tengo ningun modelo configurado.\n\n"
        "Elige uno con PASCORE_MODELO (anthropic, openai o deepseek) y pon su clave "
        "en el entorno o en Documents\\RevitMCP\\.env. Despues reinicia el agente."
    )


def pedir_al_modelo(proveedor: str, datos: dict, clave: str, historial: list[dict]) -> str:
    modelo = os.environ.get("PASCORE_MODELO_ID") or datos["modelo"]

    if proveedor == "anthropic":
        cuerpo = {
            "model": modelo,
            "max_tokens": 2048,
            "system": INSTRUCCIONES,
            "messages": historial,
        }
        cabeceras = {
            "content-type": "application/json",
            "x-api-key": clave,
            "anthropic-version": "2023-06-01",
        }
    else:
        cuerpo = {
            "model": modelo,
            "messages": [{"role": "system", "content": INSTRUCCIONES}] + historial,
        }
        cabeceras = {
            "content-type": "application/json",
            "authorization": f"Bearer {clave}",
        }

    peticion = urllib.request.Request(
        datos["url"], data=json.dumps(cuerpo).encode("utf-8"), headers=cabeceras, method="POST"
    )
    with urllib.request.urlopen(peticion, timeout=120) as r:
        respuesta = json.loads(r.read().decode("utf-8"))

    if proveedor == "anthropic":
        partes = [b.get("text", "") for b in respuesta.get("content", []) if b.get("type") == "text"]
        return "\n".join(p for p in partes if p).strip()
    return (respuesta["choices"][0]["message"]["content"] or "").strip()


class Manejador(BaseHTTPRequestHandler):
    server_version = "PascoreAgente/0.1"

    def _responder(self, codigo: int, datos: dict) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self) -> None:  # noqa: N802  (lo impone BaseHTTPRequestHandler)
        if self.path.rstrip("/") != "/salud":
            self._responder(404, {"error": "ruta desconocida"})
            return
        proveedor, _, clave = configuracion()
        self._responder(200, {
            "ok": True,
            "proveedor": proveedor,
            "modelo_listo": bool(clave),
            "version": self.server_version,
        })

    def do_POST(self) -> None:  # noqa: N802
        if self.path.rstrip("/") != "/chat":
            self._responder(404, {"error": "ruta desconocida"})
            return

        largo = int(self.headers.get("content-length") or 0)
        try:
            entrada = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
        except json.JSONDecodeError:
            self._responder(400, {"error": "el cuerpo no es JSON"})
            return

        mensaje = (entrada.get("message") or "").strip()
        sesion = entrada.get("session") or "suelta"
        if not mensaje:
            self._responder(400, {"error": "mensaje vacio"})
            return

        proveedor, datos, clave = configuracion()
        if not clave or not datos or not proveedor:
            self._responder(200, {"reply": sin_configurar(proveedor)})
            return

        with _candado:
            historial = _sesiones.setdefault(sesion, [])
            historial.append({"role": "user", "content": mensaje})
            # Se recorta para no crecer sin limite en sesiones largas.
            copia = historial[-20:]

        try:
            texto = pedir_al_modelo(proveedor, datos, clave, copia)
        except urllib.error.HTTPError as ex:
            detalle = ex.read().decode("utf-8", "replace")[:300]
            self._responder(200, {"error": f"{proveedor} devolvio {ex.code}. {detalle}"})
            return
        except Exception as ex:  # red caida, DNS, timeout...
            self._responder(200, {"error": f"No pude hablar con {proveedor}: {ex}"})
            return

        with _candado:
            _sesiones[sesion].append({"role": "assistant", "content": texto})

        self._responder(200, {"reply": texto})

    def log_message(self, formato: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), formato % args))


def main() -> None:
    cargar_env_del_usuario()
    proveedor, _, clave = configuracion()
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    estado = f"{proveedor} listo" if clave else f"sin clave ({proveedor or 'sin proveedor'})"
    print(f"Agente Pascore escuchando en http://127.0.0.1:{PUERTO}  ·  modelo: {estado}", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAgente detenido.", flush=True)


if __name__ == "__main__":
    main()
