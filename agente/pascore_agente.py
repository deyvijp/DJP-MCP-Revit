#!/usr/bin/env python3
"""Agente de Pascore: el cerebro que hay detras del panel de chat de Revit.

El panel del plugin no sabe nada de modelos de lenguaje. Manda texto aqui y
pinta lo que se le devuelva. Toda la inteligencia vive en este proceso, en
Python, que es donde conviene tenerla: se cambia sin recompilar el plugin, sin
reiniciar Revit y sin tocar la API de Autodesk.

Eso tambien es lo que permite que cada cliente use el modelo que quiera. El
agente es quien guarda la configuracion y quien custodia la clave; el plugin
solo le pregunta y le manda cambios. Asi la clave nunca pasa por el DLL ni
queda en un archivo que Revit escriba.

Solo biblioteca estandar, a proposito: el agente tiene que arrancar en el
equipo del cliente sin pedirle que instale nada.

Configuracion: %APPDATA%\\Pascore\\config.json (en Windows la clave va cifrada
con DPAPI, atada a la cuenta del usuario). Las variables de entorno siguen
funcionando como respaldo para desarrollo.

    PASCORE_PUERTO      por defecto 8765
"""

from __future__ import annotations

import base64
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "PascoreAgente/0.4"
PUERTO = int(os.environ.get("PASCORE_PUERTO", "8765"))

# Catalogo que ve el usuario en el desplegable de Revit. El campo "modelos" es
# una sugerencia, no una carcel: la casilla admite escribir cualquier otro id.
PROVEEDORES = {
    # --- cuenta de Pascore: el cliente paga aqui y no gestiona ninguna clave ---
    "pascore": {
        "titulo": "Cuenta Pascore",
        "formato": "openai",
        "url": "",                      # la pone PASCORE_SERVIDOR
        "credencial": "Token de tu cuenta Pascore",
        "modelos": ["pascore-estudio", "pascore-pro"],
        "nota": "Inicias sesion en Pascore y nosotros ponemos el modelo. Sin claves. Todavia no disponible: el servidor esta en construccion.",
    },
    # --- clave propia del estudio: funciona hoy, paga al proveedor ---
    "anthropic": {
        "titulo": "Claude (Anthropic)",
        "formato": "anthropic",
        "url": "https://api.anthropic.com/v1/messages",
        "variable": "ANTHROPIC_API_KEY",
        "credencial": "Clave de API de Anthropic",
        "modelos": [
            "claude-opus-5",
            "claude-sonnet-5",
            "claude-fable-5-1",
            "claude-haiku-4-5-20251001",
        ],
        "nota": "Clave de console.anthropic.com. No sirve la suscripcion de Claude Pro.",
    },
    "openai": {
        "titulo": "ChatGPT (OpenAI)",
        "formato": "openai",
        "url": "https://api.openai.com/v1/chat/completions",
        "variable": "OPENAI_API_KEY",
        "credencial": "Clave de API de OpenAI",
        "modelos": ["gpt-4o", "gpt-4o-mini", "o3"],
        "nota": "Clave de platform.openai.com. No sirve la suscripcion de ChatGPT Plus.",
    },
    "gemini": {
        "titulo": "Gemini (Google)",
        "formato": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/models",
        "variable": "GEMINI_API_KEY",
        "credencial": "Clave de API de Google AI Studio",
        "modelos": ["gemini-2.5-pro", "gemini-2.5-flash"],
        "nota": "Clave de aistudio.google.com. Tiene capa gratuita con limites.",
    },
    "deepseek": {
        "titulo": "DeepSeek",
        "formato": "openai",
        "url": "https://api.deepseek.com/chat/completions",
        "variable": "DEEPSEEK_API_KEY",
        "credencial": "Clave de API de DeepSeek",
        "modelos": ["deepseek-chat", "deepseek-reasoner"],
        "nota": "Clave de platform.deepseek.com.",
    },
    # --- en la propia maquina: sin cuenta, sin coste, sin salir a internet ---
    "ollama": {
        "titulo": "Modelo local (Ollama)",
        "formato": "ollama",
        "url": "http://127.0.0.1:11434/api/chat",
        "variable": "",
        "credencial": "",
        "modelos": ["qwen2.5-coder", "llama3.1", "mistral"],
        "nota": "Corre en tu equipo. No necesita cuenta ni clave, pero hay que instalar Ollama.",
    },
}

# El servidor de Pascore se puede apuntar a otro sitio en desarrollo.
SERVIDOR_PASCORE = os.environ.get("PASCORE_SERVIDOR", "https://api.pascore.app/v1/chat/completions")
AUTH_PASCORE = os.environ.get("PASCORE_AUTH", "https://api.pascore.app/oauth")
CLIENTE_ID = os.environ.get("PASCORE_CLIENTE_ID", "pascore-revit")


def url_de(proveedor: str) -> str:
    if proveedor == "pascore":
        return SERVIDOR_PASCORE
    return PROVEEDORES[proveedor]["url"]


INSTRUCCIONES = (
    "Eres Pascore, el asistente de un estudio de arquitectura dominicano que "
    "trabaja en Revit. Respondes en espanol, breve y concreto. Conoces los "
    "reglamentos del MOPC y las convenciones de dibujo del estudio. Cuando una "
    "peticion exija tocar el modelo, di primero que vas a hacer y en que orden."
)

_sesiones: dict[str, list[dict]] = {}
_candado = threading.Lock()

# Estado del inicio de sesion en curso (device flow).
_login: dict = {"estado": "inactivo"}
_login_candado = threading.Lock()


# --------------------------------------------------------------------------
# Guardado de la clave
# --------------------------------------------------------------------------

def carpeta_config() -> str:
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "Pascore")


def ruta_config() -> str:
    return os.path.join(carpeta_config(), "config.json")


def _dpapi(proteger: bool, datos: bytes) -> bytes | None:
    """Cifra o descifra con DPAPI. Devuelve None si no estamos en Windows."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("pb", ctypes.POINTER(ctypes.c_char))]

    def entrada(b: bytes) -> Blob:
        buf = ctypes.create_string_buffer(b, len(b))
        return Blob(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))

    dentro = entrada(datos)
    fuera = Blob()
    crypt = ctypes.windll.crypt32
    fn = crypt.CryptProtectData if proteger else crypt.CryptUnprotectData
    ok = fn(ctypes.byref(dentro), None, None, None, None, 0, ctypes.byref(fuera))
    if not ok:
        return None
    try:
        return ctypes.string_at(fuera.pb, fuera.cb)
    finally:
        ctypes.windll.kernel32.LocalFree(fuera.pb)


def guardar_config(proveedor: str, modelo: str, clave: str | None) -> None:
    """Escribe la configuracion. La clave se cifra con la cuenta del usuario."""
    datos: dict = {"proveedor": proveedor, "modelo": modelo}

    if clave:
        cifrada = _dpapi(True, clave.encode("utf-8"))
        if cifrada is not None:
            datos["clave_cifrada"] = base64.b64encode(cifrada).decode("ascii")
        else:
            # Fuera de Windows no hay DPAPI. Se guarda en claro y se avisa,
            # nunca en silencio.
            datos["clave_en_claro"] = clave
            datos["aviso"] = "Sin DPAPI: la clave esta guardada sin cifrar."
    else:
        anterior = leer_config()
        for k in ("clave_cifrada", "clave_en_claro"):
            if k in anterior:
                datos[k] = anterior[k]

    os.makedirs(carpeta_config(), exist_ok=True)
    ruta = ruta_config()
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    if os.name == "nt":
        # Solo el usuario: nadie mas de la maquina deberia poder leerlo.
        os.system('icacls "%s" /inheritance:r /grant:r "%%USERNAME%%:F" >nul 2>&1' % ruta)


def leer_config() -> dict:
    try:
        with open(ruta_config(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def clave_guardada(datos: dict) -> str | None:
    if "clave_cifrada" in datos:
        crudo = base64.b64decode(datos["clave_cifrada"])
        descifrada = _dpapi(False, crudo)
        return descifrada.decode("utf-8") if descifrada else None
    return datos.get("clave_en_claro")


def cargar_env_del_usuario() -> None:
    """Lee Documents/RevitMCP/.env si existe. Respaldo para desarrollo."""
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


def necesita_clave(proveedor: str | None) -> bool:
    """Ollama corre en la propia maquina: no hay nada que autenticar."""
    return bool(proveedor) and proveedor != "ollama"


def configuracion() -> tuple[str | None, str | None, str | None]:
    """(proveedor, modelo, clave). Manda el archivo; el entorno es respaldo."""
    datos = leer_config()
    proveedor = datos.get("proveedor")
    modelo = datos.get("modelo")
    clave = clave_guardada(datos)

    if proveedor not in PROVEEDORES:
        proveedor = (os.environ.get("PASCORE_MODELO") or "").strip().lower() or None
    if proveedor not in PROVEEDORES:
        for cand, d in PROVEEDORES.items():
            if d.get("variable") and os.environ.get(d["variable"]):
                proveedor = cand
                break
    if proveedor not in PROVEEDORES:
        return None, None, None

    if not clave and PROVEEDORES[proveedor].get("variable"):
        clave = os.environ.get(PROVEEDORES[proveedor]["variable"])
    if not modelo:
        modelo = os.environ.get("PASCORE_MODELO_ID") or PROVEEDORES[proveedor]["modelos"][0]
    return proveedor, modelo, clave


def sin_configurar(proveedor: str | None) -> str:
    if proveedor:
        return (
            f"Estoy en pie, pero me falta la clave de {PROVEEDORES[proveedor]['titulo']}.\n\n"
            "Abrela desde Pascore › Configurar en la cinta de Revit."
        )
    return (
        "Estoy en pie, pero no tengo ningun modelo configurado.\n\n"
        "Eligelo desde Pascore › Configurar en la cinta de Revit."
    )


# --------------------------------------------------------------------------
# Llamada al modelo
# --------------------------------------------------------------------------

def pedir_al_modelo(proveedor: str, modelo: str, clave: str, historial: list[dict],
                    max_tokens: int = 2048) -> str:
    """Una sola puerta para cuatro formatos de API distintos."""
    datos = PROVEEDORES[proveedor]
    formato = datos["formato"]
    url = url_de(proveedor)

    if formato == "anthropic":
        cuerpo = {
            "model": modelo,
            "max_tokens": max_tokens,
            "system": INSTRUCCIONES,
            "messages": historial,
        }
        cabeceras = {
            "content-type": "application/json",
            "x-api-key": clave,
            "anthropic-version": "2023-06-01",
        }

    elif formato == "gemini":
        # Gemini nombra "model" lo que los demas llaman "assistant", y la clave
        # va en la propia URL.
        contenidos = [
            {"role": "model" if m["role"] == "assistant" else "user",
             "parts": [{"text": m["content"]}]}
            for m in historial
        ]
        cuerpo = {
            "system_instruction": {"parts": [{"text": INSTRUCCIONES}]},
            "contents": contenidos,
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        url = f"{url}/{modelo}:generateContent?key={clave}"
        cabeceras = {"content-type": "application/json"}

    elif formato == "ollama":
        cuerpo = {
            "model": modelo,
            "messages": [{"role": "system", "content": INSTRUCCIONES}] + historial,
            "stream": False,
        }
        cabeceras = {"content-type": "application/json"}

    else:  # openai y compatibles: tambien el servidor de Pascore
        cuerpo = {
            "model": modelo,
            "messages": [{"role": "system", "content": INSTRUCCIONES}] + historial,
        }
        cabeceras = {"content-type": "application/json"}
        if clave:
            cabeceras["authorization"] = f"Bearer {clave}"

    peticion = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode("utf-8"), headers=cabeceras, method="POST"
    )
    with urllib.request.urlopen(peticion, timeout=180) as r:
        respuesta = json.loads(r.read().decode("utf-8"))

    if formato == "anthropic":
        partes = [b.get("text", "") for b in respuesta.get("content", []) if b.get("type") == "text"]
        return "\n".join(p for p in partes if p).strip()
    if formato == "gemini":
        candidatos = respuesta.get("candidates") or []
        if not candidatos:
            return ""
        partes = candidatos[0].get("content", {}).get("parts", [])
        return "\n".join(p.get("text", "") for p in partes).strip()
    if formato == "ollama":
        return (respuesta.get("message", {}).get("content") or "").strip()
    return (respuesta["choices"][0]["message"]["content"] or "").strip()


# --------------------------------------------------------------------------
# Inicio de sesion en Pascore (OAuth 2.0 Device Authorization Grant)
#
# Es el flujo de los CLI: el agente pide un codigo, el usuario abre el
# navegador, se identifica una vez y el agente recoge el token solo. Nadie
# teclea una clave de API ni la deja escrita en ningun sitio.
# --------------------------------------------------------------------------

def _post_json(url: str, datos: dict, timeout: int = 20) -> tuple[int, dict]:
    peticion = urllib.request.Request(
        url,
        data=json.dumps(datos).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as ex:
        try:
            return ex.code, json.loads(ex.read().decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return ex.code, {}


def _sondear_token(codigo_dispositivo: str, intervalo: int, caduca_en: int) -> None:
    """Hilo que pregunta por el token hasta que el usuario termine o expire."""
    import time

    limite = time.time() + caduca_en
    espera = max(intervalo, 2)

    while time.time() < limite:
        time.sleep(espera)
        try:
            codigo, cuerpo = _post_json(f"{AUTH_PASCORE}/device/token", {
                "client_id": CLIENTE_ID,
                "device_code": codigo_dispositivo,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            })
        except Exception as ex:
            with _login_candado:
                _login.update({"estado": "error", "detalle": f"No pude hablar con Pascore: {ex}"})
            return

        error = cuerpo.get("error")
        if codigo == 200 and cuerpo.get("access_token"):
            datos = leer_config()
            guardar_config("pascore", datos.get("modelo") or PROVEEDORES["pascore"]["modelos"][0],
                           cuerpo["access_token"])
            with _login_candado:
                _login.update({"estado": "listo", "detalle": "Sesion iniciada."})
            return
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            espera += 5
            continue
        with _login_candado:
            _login.update({"estado": "error", "detalle": error or f"respuesta {codigo}"})
        return

    with _login_candado:
        _login.update({"estado": "error", "detalle": "El codigo caduco antes de completar la sesion."})


def iniciar_login() -> dict:
    try:
        codigo, cuerpo = _post_json(f"{AUTH_PASCORE}/device/code", {"client_id": CLIENTE_ID})
    except Exception as ex:
        return {"ok": False, "detalle": f"No pude contactar con Pascore ({AUTH_PASCORE}): {ex}"}

    if codigo != 200 or not cuerpo.get("device_code"):
        return {"ok": False, "detalle": f"Pascore respondio {codigo}. {cuerpo.get('error', '')}".strip()}

    with _login_candado:
        _login.update({"estado": "esperando", "detalle": "Esperando a que confirmes en el navegador."})

    hilo = threading.Thread(
        target=_sondear_token,
        args=(cuerpo["device_code"], int(cuerpo.get("interval", 5)), int(cuerpo.get("expires_in", 600))),
        daemon=True,
    )
    hilo.start()

    return {
        "ok": True,
        "codigo": cuerpo.get("user_code", ""),
        "url": cuerpo.get("verification_uri_complete") or cuerpo.get("verification_uri", ""),
        "caduca_en": int(cuerpo.get("expires_in", 600)),
    }


# --------------------------------------------------------------------------
# Servidor
# --------------------------------------------------------------------------

class Manejador(BaseHTTPRequestHandler):
    server_version = VERSION

    def _responder(self, codigo: int, datos: dict) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _cuerpo(self) -> dict | None:
        largo = int(self.headers.get("content-length") or 0)
        try:
            return json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return None

    def _estado(self) -> dict:
        proveedor, modelo, clave = configuracion()
        return {
            "ok": True,
            "version": VERSION,
            "proveedor": proveedor,
            "titulo": PROVEEDORES[proveedor]["titulo"] if proveedor else None,
            "modelo": modelo,
            "clave_puesta": bool(clave) or (proveedor is not None and not necesita_clave(proveedor)),
            "necesita_clave": necesita_clave(proveedor),
            "cifrada": bool(leer_config().get("clave_cifrada")),
        }

    def do_GET(self) -> None:  # noqa: N802
        ruta = self.path.rstrip("/") or "/"
        if ruta == "/salud":
            self._responder(200, self._estado())
        elif ruta == "/config":
            self._responder(200, self._estado())
        elif ruta == "/login/estado":
            with _login_candado:
                self._responder(200, dict(_login))
        elif ruta == "/proveedores":
            self._responder(200, {
                "proveedores": [
                    {
                        "id": k,
                        "titulo": v["titulo"],
                        "modelos": v["modelos"],
                        "credencial": v.get("credencial", ""),
                        "nota": v.get("nota", ""),
                    }
                    for k, v in PROVEEDORES.items()
                ]
            })
        else:
            self._responder(404, {"error": "ruta desconocida"})

    def do_POST(self) -> None:  # noqa: N802
        ruta = self.path.rstrip("/") or "/"
        entrada = self._cuerpo()
        if entrada is None:
            self._responder(400, {"error": "el cuerpo no es JSON"})
            return

        if ruta == "/login/iniciar":
            self._responder(200, iniciar_login())
        elif ruta == "/config":
            self._guardar(entrada)
        elif ruta == "/probar":
            self._probar(entrada)
        elif ruta == "/chat":
            self._chat(entrada)
        else:
            self._responder(404, {"error": "ruta desconocida"})

    def _guardar(self, entrada: dict) -> None:
        proveedor = (entrada.get("proveedor") or "").strip().lower()
        if proveedor not in PROVEEDORES:
            self._responder(400, {"error": f"proveedor desconocido: {proveedor}"})
            return
        modelo = (entrada.get("modelo") or "").strip() or PROVEEDORES[proveedor]["modelos"][0]
        clave = (entrada.get("clave") or "").strip() or None
        try:
            guardar_config(proveedor, modelo, clave)
        except OSError as ex:
            self._responder(500, {"error": f"no pude guardar la configuracion: {ex}"})
            return
        # Cambiar de modelo empieza conversacion nueva: el historial de uno
        # no siempre vale para otro.
        with _candado:
            _sesiones.clear()
        self._responder(200, self._estado())

    def _probar(self, entrada: dict) -> None:
        """Gasta un token contra el proveedor para confirmar que la clave sirve."""
        proveedor = (entrada.get("proveedor") or "").strip().lower()
        modelo = (entrada.get("modelo") or "").strip()
        clave = (entrada.get("clave") or "").strip()

        if proveedor not in PROVEEDORES:
            self._responder(400, {"error": "proveedor desconocido"})
            return
        if not clave:
            # Sin clave nueva se prueba la ya guardada.
            _, _, clave = configuracion()
        if not clave and necesita_clave(proveedor):
            self._responder(200, {"ok": False, "detalle": "No hay ninguna clave que probar."})
            return
        if not modelo:
            modelo = PROVEEDORES[proveedor]["modelos"][0]

        try:
            texto = pedir_al_modelo(proveedor, modelo, clave, [{"role": "user", "content": "di ok"}],
                                    max_tokens=16)
            self._responder(200, {"ok": True, "detalle": f"Respondio: {texto[:60] or 'sin texto'}"})
        except urllib.error.HTTPError as ex:
            detalle = ex.read().decode("utf-8", "replace")[:200]
            self._responder(200, {"ok": False, "detalle": f"{ex.code} — {detalle}"})
        except Exception as ex:
            self._responder(200, {"ok": False, "detalle": str(ex)[:200]})

    def _chat(self, entrada: dict) -> None:
        mensaje = (entrada.get("message") or "").strip()
        sesion = entrada.get("session") or "suelta"
        if not mensaje:
            self._responder(400, {"error": "mensaje vacio"})
            return

        proveedor, modelo, clave = configuracion()
        if not proveedor or not modelo or (necesita_clave(proveedor) and not clave):
            self._responder(200, {"reply": sin_configurar(proveedor)})
            return

        with _candado:
            historial = _sesiones.setdefault(sesion, [])
            historial.append({"role": "user", "content": mensaje})
            copia = historial[-20:]

        try:
            texto = pedir_al_modelo(proveedor, modelo, clave, copia)
        except urllib.error.HTTPError as ex:
            detalle = ex.read().decode("utf-8", "replace")[:300]
            self._responder(200, {"error": f"{proveedor} devolvio {ex.code}. {detalle}"})
            return
        except Exception as ex:
            self._responder(200, {"error": f"No pude hablar con {proveedor}: {ex}"})
            return

        with _candado:
            _sesiones[sesion].append({"role": "assistant", "content": texto})
        self._responder(200, {"reply": texto, "modelo": modelo})

    def log_message(self, formato: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), formato % args))


def main() -> None:
    cargar_env_del_usuario()
    proveedor, modelo, clave = configuracion()
    estado = f"{proveedor}/{modelo}" if clave else f"sin clave ({proveedor or 'sin proveedor'})"
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    print(f"Agente Pascore en http://127.0.0.1:{PUERTO}  ·  {estado}", flush=True)
    print(f"configuracion: {ruta_config()}", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAgente detenido.", flush=True)


if __name__ == "__main__":
    main()
