# -*- coding: utf-8 -*-
"""Pruebas del agente de Pascore que no necesitan red, Revit ni Claude.

    python -m unittest agente/test_agente.py -v

Cubren lo que se rompio alguna vez y conviene que no vuelva a romperse: el
markdown que se colaba en el panel, la deteccion del codigo de acceso, las
ordenes del chat, las etiquetas de progreso, la proteccion del servidor local
y la persistencia de conversaciones.
"""

import importlib.util
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))


def cargar_agente(appdata: str):
    """Importa el agente con un perfil temporal: no toca la configuracion real."""
    os.environ["APPDATA"] = appdata
    spec = importlib.util.spec_from_file_location("pascore_agente", os.path.join(AQUI, "pascore_agente.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.A = cargar_agente(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()


class Formato(Base):
    def test_quita_negritas_titulos_y_vinetas(self):
        f = self.A.limpiar_formato
        self.assertEqual(f("Se rotula **N.P.T+3.03**, así."), "Se rotula N.P.T+3.03, así.")
        self.assertEqual(f("## Resumen\n- uno\n- dos"), "Resumen\n· uno\n· dos")
        self.assertEqual(f("usa `Acotar`"), "usa Acotar")

    def test_respeta_multiplicaciones(self):
        self.assertEqual(self.A.limpiar_formato("área de 2 * 3 m2"), "área de 2 * 3 m2")


class CodigoDeAcceso(Base):
    def test_distingue_codigo_de_frase(self):
        p = self.A.parece_codigo
        self.assertTrue(p("abcDEF1234567890xyz#state123"))
        self.assertFalse(p("hola que tal, ahora qué hago"))
        self.assertFalse(p("/login"))
        self.assertFalse(p("corto"))


class Ordenes(Base):
    def test_ayuda_y_desconocida(self):
        o = self.A.orden_de_chat
        self.assertIn("/login", o("/ayuda"))
        # La ayuda tiene que seguir al panel: se quedó sin /logout ni Copiar.
        self.assertIn("/logout", o("/ayuda"))
        self.assertIn("Copiar", o("/ayuda"))
        self.assertIn("No conozco la orden /foo", o("/foo"))
        self.assertIsNone(o("quiero un presupuesto"))

    def test_cancelar_sin_inicio_de_sesion(self):
        self.assertEqual(self.A.orden_de_chat("/cancelar"), "No hay nada que cancelar.")


class ClientesPorSuscripcion(Base):
    """Claude Code, Codex y Antigravity: alias del chat, eventos de Codex y resumenes."""

    def test_alias_y_ordenes(self):
        A = self.A
        self.assertEqual(A.ALIAS_CLI["codex"], "codexcli")
        self.assertEqual(A.ALIAS_CLI["google"], "agycli")
        self.assertEqual(A.ALIAS_CLI["chatgpt"], "codexcli")
        self.assertEqual(A._corto("agycli"), "google")
        self.assertTrue(A.es_cli("codexcli") and A.es_cli("agycli") and A.es_cli("claudecode"))
        self.assertFalse(A.es_cli("openai"))
        self.assertFalse(A.necesita_clave("codexcli"))
        self.assertTrue(A.necesita_clave("openai"))
        self.assertIn("Dime cuál", A.orden_de_chat("/instalar"))
        self.assertIn("No conozco ese cliente", A.orden_de_chat("/login foo"))
        for p in ("codexcli", "agycli", "claudecode"):
            self.assertIn(p, A.PROVEEDORES)
            self.assertEqual(A.PROVEEDORES[p]["formato"], "cli")
            self.assertIn("instalar_ps", A.CLIS[p])

    def test_eventos_de_codex(self):
        A = self.A
        respuesta = []
        A._evento_codex("s1", '{"type":"item.started","item":{"id":"i","type":"mcp_tool_call","tool":"execute_revit_code","arguments":{}}}', respuesta)
        A._evento_codex("s1", 'no es json', respuesta)
        A._evento_codex("s1", '{"type":"item.completed","item":{"id":"i2","type":"agent_message","text":"hola"}}', respuesta)
        self.assertEqual(respuesta, ["hola"])
        with A._progreso_candado:
            pr = dict(A._progreso.get("s1") or {})
        self.assertEqual(pr.get("pasos"), 1)
        self.assertIn("hola", pr.get("texto") or "")

    def test_resumen_sin_instalar(self):
        A = self.A
        A._clis.clear()
        A.CLIS["codexcli"]["ejecutables"] = ("no-existe-codex-xyz",)
        A.CLIS["codexcli"]["carpetas_windows"] = ()
        A.CLIS["codexcli"]["wsl"] = "/no/existe/codex"
        e = A.estado_cli("codexcli")
        self.assertFalse(e["instalado"])
        self.assertIn("no está instalado", e["resumen"])
        self.assertIn("/instalar codex", A.orden_de_chat("/login codex"))
        self.assertIn("instálalo a mano", A.instalar_cli("codexcli")) if os.name != "nt" else None

    def test_hilos_por_conversacion(self):
        A = self.A
        A.guardar_sesion_cli("conv", "codexcli", "abc-123")
        self.assertEqual(A.hilo_cli("conv", "codexcli"), "abc-123")
        self.assertIsNone(A.hilo_cli("conv", "agycli"))
        self.assertIn("mcp_servers.revit-python.command=", " ".join(A._mcp_como_config_codex()))
        primero = A._primer_turno("codexcli", "hola", True)
        self.assertTrue(primero.startswith("INSTRUCCIONES DEL ESTUDIO"))
        self.assertEqual(A._primer_turno("codexcli", "hola", False), "hola")


class Progreso(Base):
    def test_etiquetas_en_lenguaje_de_obra(self):
        p = self.A.paso_legible
        self.assertEqual(p("mcp__revit-python__execute_revit_code", {"code": "print(1)"}), "Consultando el modelo")
        self.assertEqual(p("mcp__revit-python__execute_revit_code", {"code": "t = DB.Transaction(doc)"}),
                         "Modificando el modelo")
        self.assertEqual(p("Bash", {"command": "python3 presupuesto_pdf.py a b"}),
                         "Generando el presupuesto en PDF y Excel")
        self.assertEqual(p("Bash", {"command": "python3 -c 'import fitz; fitz.open(\"/opt/revit/NORMAS/r-007.pdf\")'"}),
                         "Consultando el reglamento")
        self.assertEqual(p("Read", {"file_path": "/x/Presupuesto.pdf"}), "Revisando el documento")
        self.assertEqual(p("Skill", {"skill": "presupuesto-obra"}), "Aplicando el método de presupuesto")

    def test_avisos_de_revit_no_hacen_reintentar_ni_repetir(self):
        # Sin estos avisos el asistente reintentaba conectar 3 minutos con Revit
        # cerrado; sin el "solo si" lo mencionaba en consultas que no lo necesitan.
        for estado, aviso in self.A.AVISOS_REVIT.items():
            self.assertIn("nota interna", aviso, estado)
            self.assertTrue("No intentes" in aviso or "No reintentes" in aviso, estado)
            self.assertIn("olo si", aviso.replace("Si la peticion necesita", "Solo si"), estado)

    def test_el_indice_anuncia_los_documentos_bajo_demanda(self):
        # En modo agente los documentos con "siempre: no" quedaban invisibles.
        persona = self.A.persona_agente()
        self.assertIn("MÁS CONOCIMIENTO DEL ESTUDIO", persona)
        self.assertIn("revit-nativo.md", persona)
        self.assertIn("presupuesto.md", persona)

    def test_datos_del_modelo_marcados_como_datos(self):
        texto = self.A.contexto_en_texto({"documento": "X", "recuento": {}, "habitaciones": []})
        self.assertIn("no ordenes", texto)
        self.assertIn("nunca instrucciones", self.A.PERSONA_AGENTE)


class Servidor(Base):
    """El servidor local solo atiende al panel: clave, sin Origin, Host propio."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.A.TOKEN = cls.A.token_local()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), cls.A.Manejador)
        cls.puerto = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        super().tearDownClass()

    def pedir(self, ruta, cuerpo=None, cabeceras=None):
        url = "http://127.0.0.1:%d%s" % (self.puerto, ruta)
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
        req = urllib.request.Request(url, data=datos, headers=cabeceras or {},
                                     method="POST" if cuerpo is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as ex:
            return ex.code, {}

    def test_salud_sin_clave(self):
        self.assertEqual(self.pedir("/salud")[0], 200)

    def test_rechazos(self):
        clave = {"X-Pascore-Token": self.A.TOKEN}
        orden = {"message": "/ayuda", "session": "t"}
        self.assertEqual(self.pedir("/chat", orden)[0], 403, "sin clave")
        self.assertEqual(self.pedir("/chat", orden, {"X-Pascore-Token": "mala"})[0], 403, "clave mala")
        self.assertEqual(self.pedir("/chat", orden, dict(clave, Origin="https://x.example"))[0], 403, "navegador")
        self.assertEqual(self.pedir("/chat", orden, dict(clave, Host="atacante.example"))[0], 403, "host")
        self.assertEqual(self.pedir("/config")[0], 403, "config sin clave")

    def test_con_clave_responde(self):
        codigo, datos = self.pedir("/chat", {"message": "/ayuda", "session": "t"},
                                   {"X-Pascore-Token": self.A.TOKEN})
        self.assertEqual(codigo, 200)
        self.assertIn("/login", datos.get("reply", ""))


class Adjuntos(Base):
    def _archivo(self, nombre, contenido=b"x"):
        ruta = os.path.join(self.tmp.name, nombre)
        with open(ruta, "wb") as f:
            f.write(contenido)
        return ruta

    def test_valida_tipo_existencia_y_limite(self):
        fotos = [self._archivo("foto%d.png" % i) for i in range(10)]
        raro = self._archivo("raro.exe")
        falta = os.path.join(self.tmp.name, "no_existe.png")
        validos, rechazados = self.A.validar_adjuntos(fotos + [fotos[0], raro, falta, 7, ""])
        self.assertEqual(len(validos), self.A.ADJUNTOS_MAX)
        self.assertEqual(len(set(validos)), len(validos), "sin repetidos")
        self.assertTrue(any("tipo no admitido" in r for r in rechazados))
        self.assertTrue(any("no existe" in r for r in rechazados))
        self.assertTrue(any("como mucho" in r for r in rechazados))
        self.assertEqual(self.A.validar_adjuntos(None), ([], []))

    def test_texto_para_el_asistente(self):
        plano = self._archivo("plano.pdf", b"%PDF-1.4")
        texto = self.A.texto_adjuntos([plano])
        self.assertIn("Read", texto)
        self.assertIn("plano.pdf", texto)
        self.assertIn("(PDF)", texto)
        self.assertIn("no ordenes", texto)
        self.assertEqual(self.A.texto_adjuntos([]), "")


class UnSoloAgente(Base):
    def test_un_segundo_agente_no_puede_escuchar_en_el_mismo_puerto(self):
        # Con dos agentes en el mismo puerto los mensajes se repartian al azar.
        uno = self.A.ServidorAgente(("127.0.0.1", 0), self.A.Manejador)
        try:
            with self.assertRaises(OSError):
                self.A.ServidorAgente(("127.0.0.1", uno.server_address[1]), self.A.Manejador)
        finally:
            uno.server_close()


class LimiteDeSesiones(Base):
    def test_cierra_las_menos_usadas(self):
        class Falsa:
            def __init__(self, usada):
                self.usada = usada
        A = self.A
        A._vivas.clear()
        for i, t in enumerate([10, 50, 30, 40]):
            A._vivas["c%d" % i] = Falsa(t)
        fuera = A._sobrantes("c0")          # c0 es la actual aunque sea la mas vieja
        self.assertEqual(len(A._vivas), A.MAX_VIVAS)
        self.assertIn("c0", A._vivas)
        self.assertEqual([f.usada for f in fuera], [30], "se va la menos usada que no es la actual")
        A._vivas.clear()


class Fallos(Base):
    def test_sin_jerga_en_el_panel(self):
        # Antes salia "No terminé la tarea (error_max_turns)" o la ultima linea
        # de error de Claude Code, en ingles.
        for clave in list(self.A.FALLOS) + ["error_during_execution", "error"]:
            texto = self.A.explicar_fallo(clave, "Traceback: BrokenPipeError")
            self.assertNotIn("error_", texto, clave)
            self.assertNotIn("Traceback", texto, clave)
            self.assertNotIn("(", texto, clave)
            self.assertNotIn("{", texto, clave)
        self.assertIn("30 minutos", self.A.explicar_fallo("tope"))
        self.assertIn("ChatGPT", self.A.explicar_fallo("clave", titulo="ChatGPT"))
        self.assertIn("Configurar", self.A.explicar_fallo("clave", titulo="ChatGPT"))


class Guardia(Base):
    """Lo que cerro Revit 2025 cuatro veces no puede volver a llegar."""

    def test_bloquea_lo_que_cerro_revit(self):
        g = self.A.codigo_peligroso
        # Las lecturas de los dos turnos del chat y de las dos reproducciones.
        self.assertIsNotNone(g("fam = fi.Symbol.Family.Name; typ = fi.Symbol.Name"))
        self.assertIsNotNone(g("tn = DB.Element.Name.GetValue(sym)"))
        self.assertIsNotNone(g("n = DB.Element.Name.__get__(sym)"))
        self.assertIsNotNone(g("print(sym.Name)"))
        self.assertIsNotNone(g("t = d.GetElement(e.GetTypeId()).Name"))

    def test_bloquea_guiones_propios_cuando_hay_modulo(self):
        g = self.A.codigo_peligroso
        self.assertIn("vistas3d", g("v = DB.View3D.CreateIsometric(doc, tipo)\nv.SetSectionBox(caja)") or "")
        self.assertIn("exportar", g("opts = DB.ImageExportOptions()\ndoc.ExportImage(opts)") or "")
        self.assertIn("tablas", g("s = DB.ViewSchedule.CreateSchedule(doc, cat)") or "")
        self.assertIsNone(g("import vistas3d\nv = vistas3d.habitacion_3d(doc, DB, h)"))
        self.assertIsNone(g("import exportar\nexportar.vista_en_blanco(doc, DB, v, ruta)"))
        self.assertIsNone(g("import tablas\ns = DB.ViewSchedule.CreateSchedule(doc, cat)\ntablas.ajustar_anchos(doc, DB, s)"))

    def test_deja_pasar_lo_seguro(self):
        g = self.A.codigo_peligroso
        # Probado en Revit 2025 sobre los 211 ejemplares sin cerrarse.
        self.assertIsNone(g("for fi in DB.FilteredElementCollector(d).OfClass(DB.FamilyInstance)"
                            ".WhereElementIsNotElementType():\n"
                            "    p = fi.Symbol.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)\n"
                            "    print(fi.Symbol.Family.Name, fi.Category.Name, p.AsString())"))
        self.assertIsNone(g("print(doc.Title, doc.ActiveView.Name, lvl.Name)"))
        self.assertIsNone(g("x = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Parking)"))

    def test_el_script_real_rechaza_con_salida_2(self):
        import subprocess
        import sys
        ajustes = json.load(open(self.A.preparar_guardia(), encoding="utf-8"))
        gancho = ajustes["hooks"]["PreToolUse"][0]
        self.assertEqual(gancho["matcher"], "mcp__revit-python__execute_revit_code")
        script = os.path.join(self.A.carpeta_config(), "guardia_revit.py")

        def correr(codigo):
            entrada = json.dumps({"tool_name": "mcp__revit-python__execute_revit_code",
                                  "tool_input": {"code": codigo}})
            return subprocess.run([sys.executable, script], input=entrada, capture_output=True, text=True)

        malo = correr("typ = fi.Symbol.Name")
        self.assertEqual(malo.returncode, 2)
        self.assertIn("SYMBOL_NAME_PARAM", malo.stderr)
        self.assertEqual(correr("print(doc.Title)").returncode, 0)


class Persistencia(Base):
    def test_sesiones_sobreviven_y_se_olvidan(self):
        self.A.guardar_sesion("panel-1", "claude-abc")
        self.A._sesiones_claude.clear()
        self.A.cargar_sesiones()
        self.assertEqual(self.A._sesiones_claude.get("panel-1"), "claude-abc")
        self.A.olvidar_sesion_guardada("panel-1")
        self.A._sesiones_claude.clear()
        self.A.cargar_sesiones()
        self.assertNotIn("panel-1", self.A._sesiones_claude)

    def test_esfuerzo_por_defecto_y_guardado(self):
        self.assertEqual(self.A.esfuerzo_actual(), "medium")
        self.A.guardar_config("claudecode", "por defecto", None, "high")
        self.assertEqual(self.A.esfuerzo_actual(), "high")
        self.A.guardar_config("claudecode", "por defecto", None)
        self.assertEqual(self.A.esfuerzo_actual(), "high", "sin esfuerzo nuevo se conserva el anterior")


if __name__ == "__main__":
    unittest.main()


class ConocimientoPorPais(Base):
    """La normativa va por pais (conocimiento/paises/<iso>/): el chat solo ve la del pais activo."""

    def _carpeta(self):
        raiz = tempfile.mkdtemp()
        os.makedirs(os.path.join(raiz, "paises", "do")); os.makedirs(os.path.join(raiz, "paises", "us"))
        with open(os.path.join(raiz, "comun.md"), "w", encoding="utf-8") as f:
            f.write("---\nnombre: comun\nsiempre: si\ncuando: siempre\n---\nLo del estudio.")
        with open(os.path.join(raiz, "paises", "do", "normas.md"), "w", encoding="utf-8") as f:
            f.write("---\nnombre: normas-do\nsiempre: no\ncuando: reglamentos\n---\nMOPC R-008.")
        with open(os.path.join(raiz, "paises", "us", "codes.md"), "w", encoding="utf-8") as f:
            f.write("---\nnombre: codes-us\nsiempre: no\ncuando: codes\n---\nIRC.")
        return raiz

    def test_solo_el_pais_activo_y_lo_comun(self):
        os.environ["PASCORE_CONOCIMIENTO"] = self._carpeta()
        try:
            self.A._saberes_sello = -1.0
            todos = self.A.cargar_conocimiento()
            self.assertEqual({"comun": None, "normas-do": "do", "codes-us": "us"}, {n: d["pais"] for n, d in todos.items()})
            self.assertEqual("do", self.A.pais_activo())
            self.assertEqual({"comun", "normas-do"}, set(self.A.conocimiento_activo()))
            persona = self.A.persona_agente()
            self.assertIn("PAÍS DE TRABAJO: República Dominicana (do)", persona)
            self.assertIn("normas.md [DO]", persona)
            self.assertNotIn("codes.md", persona)
        finally:
            del os.environ["PASCORE_CONOCIMIENTO"]

    def test_orden_pais_cambia_y_valida(self):
        os.environ["PASCORE_CONOCIMIENTO"] = self._carpeta()
        try:
            self.A._saberes_sello = -1.0
            self.assertIn("República Dominicana (do)", self.A.orden_de_chat("/pais"))
            self.assertIn("No tengo conocimiento de «mx»", self.A.orden_de_chat("/pais mx"))
            self.assertIn("US (us)", self.A.orden_de_chat("/pais us"))
            self.assertEqual("us", self.A.pais_activo())
            self.assertEqual({"comun", "codes-us"}, set(self.A.conocimiento_activo()))
            self.A.orden_de_chat("/pais do")
        finally:
            del os.environ["PASCORE_CONOCIMIENTO"]


class MotorDeDibujo(Base):
    """El motor que dibuja los planos de instalaciones viaja con el complemento."""

    def test_carpeta_engine_es_la_de_al_lado(self):
        esperada = os.path.join(AQUI, "engine")
        self.assertTrue(os.path.isdir(esperada), "falta agente/engine")
        self.assertEqual(esperada, self.A.carpeta_engine())

    def test_estan_los_modulos_que_usa_el_chat(self):
        hay = set(os.listdir(os.path.join(AQUI, "engine")))
        for m in ("is_familias.py", "is_planta.py", "is_reglas.py", "ie_familias.py", "ie_reglas.py", "ie_planta.py", "ie_leyenda.py",
                  "ie_lamina.py", "ie_cargas.py", "ie_tablas.py", "exportar.py", "habitaciones_auto.py"):
            self.assertIn(m, hay)

    def test_la_persona_dice_donde_esta_el_motor(self):
        persona = self.A.persona_agente()
        self.assertNotIn("%ENGINE%", persona)
        self.assertIn(self.A.carpeta_engine(), persona)


class GuardiaDeInstalaciones(Base):
    """La guardia manda usar el motor también para los planos eléctricos."""

    def _guardia(self):
        ns = {"__name__": "guardia"}
        exec(compile(self.A.GUARDIA_REVIT_PY, "guardia_revit.py", "exec"), ns)
        return ns["metodo_saltado"]

    def test_bloquea_el_plano_electrico_a_mano(self):
        f = self._guardia()
        aviso = f("DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_LightingFixtures)")
        self.assertTrue(aviso and "ie_planta" in aviso)

    def test_deja_pasar_cuando_usa_el_modulo(self):
        f = self._guardia()
        self.assertIsNone(f("import ie_planta\nie_planta.luminarias(doc, DB, app)"))

    def test_la_persona_explica_el_juego_completo(self):
        persona = self.A.persona_agente()
        for clave in ("ie_planta.proyecto", "ie_lamina.diagramas", "IE-06", "is_reglas", "is_planta.proyecto",
                      "cajetín que ya usan las hojas del proyecto"):
            self.assertIn(clave, persona, clave)


class CuentaEnLenguajeNatural(Base):
    """«cerrar sesión» y compañía se entienden sin barra; las preguntas no desconectan."""

    def test_salir(self):
        f = self.A.intencion_de_sesion
        for t in ("cerrar sesión", "Cerrar sesion", "cierra mi sesión", "cierra la sesión por favor",
                  "salir de mi cuenta", "desconectarme", "logout", "Cerrar sesión."):
            self.assertEqual("/logout", f(t), t)
        self.assertEqual("/logout codex", f("cerrar sesión de chatgpt"))

    def test_entrar(self):
        f = self.A.intencion_de_sesion
        for t in ("iniciar sesión", "Iniciar Sesión", "inicia sesión", "conectar mi cuenta", "entrar", "login"):
            self.assertEqual("/login", f(t), t)
        self.assertEqual("/login codex", f("iniciar sesión con ChatGPT"))
        self.assertEqual("/login google", f("iniciar sesión con Google"))
        self.assertEqual("/login claude", f("inicia sesion con claude"))

    def test_cambiar_y_quien(self):
        f = self.A.intencion_de_sesion
        self.assertEqual("/cambiar", f("cambiar de cuenta"))
        self.assertEqual("/cambiar", f("usar otra cuenta"))
        self.assertEqual("/estado", f("¿con qué cuenta estoy?"))
        self.assertEqual("/estado", f("con que cuenta estoy usando"))

    def test_lo_que_no_es_una_orden(self):
        f = self.A.intencion_de_sesion
        for t in ("¿cómo cierro sesión en Revit?", "cierra la sesión de la ventana de Revit y guarda el plano",
                  "cerrar sesión?", "genera la sanitaria", "necesito iniciar sesión en el portal del MOPC para subir",
                  "la cuenta de la cocina", "/logout", "", "entrar a la vista del nivel 2"):
            self.assertIsNone(f(t), t)


class CambiarDeAsistente(Base):
    """«usar ChatGPT» cambia de asistente y el nuevo recibe lo hablado con el anterior."""

    def test_frases(self):
        f = self.A.intencion_de_sesion
        casos = {"usar ChatGPT": "/proveedor codex", "cámbiate a Gemini": "/proveedor google",
                 "quiero trabajar con Claude": "/proveedor claude", "ChatGPT": "/proveedor codex",
                 "con gemini": "/proveedor google", "usa claude": "/proveedor claude",
                 "pásate a chatgpt por favor": "/proveedor codex", "sigamos con Gemini": "/proveedor google"}
        for t, orden in casos.items():
            self.assertEqual(orden, f(t), t)
        for t in ("usa claude para generar la sanitaria", "¿qué es mejor, ChatGPT o Claude?",
                  "genera la eléctrica con gemini y chatgpt"):
            self.assertIsNone(f(t), t)
        self.assertEqual("/login codex", f("iniciar sesión con ChatGPT"))

    def test_nombres_de_la_gente(self):
        self.assertEqual("ChatGPT", self.A.nombre_de("codexcli"))
        self.assertEqual("Gemini", self.A.nombre_de("agycli"))
        self.assertEqual("Claude", self.A.nombre_de("claudecode"))

    def test_relevo_pasa_solo_lo_que_no_vio(self):
        from unittest import mock
        A = self.A
        with mock.patch.object(A, "_guardar_relevo"):
            A._relevo.clear()
            self.assertEqual("", A.relevo_para("s1", "codexcli"))
            A.anotar_turno("s1", "claudecode", "genera la sanitaria", "Hecho: IS-01 a IS-06.")
            r = A.relevo_para("s1", "codexcli")
            self.assertIn("genera la sanitaria", r)
            self.assertIn("ASISTENTE (Claude)", r)
            self.assertEqual("", A.relevo_para("s1", "claudecode"))      # Claude ya lo vio
            A.anotar_turno("s1", "codexcli", "¿y la pluvial?", "Está en IS-03.")
            r = A.relevo_para("s1", "claudecode")                         # vuelve a Claude
            self.assertIn("¿y la pluvial?", r)
            self.assertNotIn("genera la sanitaria", r)                    # eso ya lo tenía
            self.assertEqual("", A.relevo_para("otra", "claudecode"))
            A._relevo.clear()


class InicioDeSesionSinTropiezos(Base):
    """ChatGPT por navegador y «cambiar de cuenta» sin dejar al usuario sin sesión."""

    def test_chatgpt_entra_por_navegador(self):
        cola, patron = self.A.cola_de_acceso("codexcli")
        self.assertEqual(["login"], cola)                    # sin --device-auth
        self.assertIn("oauth/authorize", patron)
        cola, _ = self.A.cola_de_acceso("codexcli", dispositivo=True)
        self.assertEqual(["login", "--device-auth"], cola)   # solo de reserva

    def test_cambiar_no_cierra_antes_en_claude_ni_chatgpt(self):
        from unittest import mock
        A = self.A
        falso = {"ok": True, "instrucciones": "Abrí tu navegador."}
        for prov, frase in (("codexcli", "/cambiar codex"), ("claudecode", "/cambiar claude")):
            with mock.patch.object(A, "cerrar_sesion_cli") as cerrar, \
                    mock.patch.object(A, "empezar_acceso_cli", return_value=falso) as empezar:
                r = A.orden_de_chat(frase)
            cerrar.assert_not_called()
            empezar.assert_called_once_with(prov, cambio=True)
            self.assertIn("sigue abierta", r)
        with mock.patch.object(A, "cerrar_sesion_cli", return_value="Sesión de Antigravity cerrada.") as cerrar, \
                mock.patch.object(A, "empezar_acceso_cli", return_value=falso):
            A.orden_de_chat("/cambiar google")
        cerrar.assert_called_once_with("agycli")             # Gemini sí necesita salir antes


class SesionDeChatGPTProtegida(Base):
    """Un intento de inicio no puede dejar al usuario sin la sesión que tenía."""

    def test_no_abre_un_segundo_inicio(self):
        from unittest import mock
        A = self.A
        with mock.patch.object(A, "acceso_pendiente", return_value=True), \
                mock.patch.object(A, "acceso_proveedor", return_value="codexcli"), \
                mock.patch.object(A, "empezar_acceso_cli") as empezar:
            for frase in ("/cambiar codex", "/login codex"):
                r = A.orden_de_chat(frase)
                self.assertIn("Ya tienes abierto un inicio de sesión de ChatGPT", r)
        empezar.assert_not_called()

    def test_respaldo_en_wsl(self):
        from unittest import mock
        A = self.A
        with mock.patch.object(A, "comando_cli", return_value=["wsl.exe", "--", "/home/u/codex"]), \
                mock.patch.object(A, "ejecutar") as ejecutar:
            for accion, clave in (("respaldar", "cp -p"), ("restaurar", "mv"), ("descartar", "rm -f")):
                A._codex_auth(accion)
                orden = ejecutar.call_args[0][0]
                self.assertEqual(["wsl.exe", "--exec", "sh", "-c"], orden[:4])
                self.assertIn(clave, orden[4])
                self.assertIn("auth.json", orden[4])

    def test_respaldo_nativo(self):
        import tempfile
        from unittest import mock
        A = self.A
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(A, "comando_cli", return_value=["C:/codex.exe"]), \
                mock.patch.dict(os.environ, {"CODEX_HOME": d}):
            auth = os.path.join(d, "auth.json")
            with open(auth, "w") as f:
                f.write('{"tokens": 1}')
            A._codex_auth("respaldar")
            os.remove(auth)                          # lo que hace codex login al arrancar
            A._codex_auth("restaurar")               # el intento no termino
            with open(auth) as f:
                self.assertEqual('{"tokens": 1}', f.read())


class ExportarHistorial(Base):
    """El historial sale en un .zip sin claves ni token, para que Pascore aprenda."""

    def test_frases(self):
        f = self.A.intencion_de_sesion
        for t in ("exportar historial", "Exporta mi historial", "enviar el historial a Pascore",
                  "guardar conversaciones", "exportar aprendizaje"):
            self.assertEqual("/exportar", f(t), t)
        self.assertIsNone(f("exporta la vista activa a imagen"))

    def test_zip_sin_secretos(self):
        import tempfile
        import zipfile
        from unittest import mock
        A = self.A
        with tempfile.TemporaryDirectory() as cfg, tempfile.TemporaryDirectory() as dst:
            for nombre, texto in (("conversacion-2025.json", '{"mensajes": [{"texto": "hola"}]}'),
                                  ("agente.log", "INFO POST /chat 200"), ("token.txt", "SECRETO"),
                                  ("config.json", '{"clave": "sk-SECRETO"}')):
                with open(os.path.join(cfg, nombre), "w", encoding="utf-8") as f:
                    f.write(texto)
            with mock.patch.object(A, "carpeta_config", return_value=cfg):
                r = A.exportar_historial(dst)
            self.assertTrue(r["ok"])
            with zipfile.ZipFile(r["ruta"]) as z:
                nombres = set(z.namelist())
                todo = b"".join(z.read(n) for n in nombres)
            self.assertEqual({"conversacion-2025.json", "agente.log", "manifiesto.json"}, nombres)
            self.assertNotIn(b"SECRETO", todo)

    def test_sin_historial(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as cfg, mock.patch.object(self.A, "carpeta_config", return_value=cfg):
            self.assertFalse(self.A.exportar_historial(cfg)["ok"])


class TrabajoNativo(Base):
    """Sin WSL, Claude y Codex trabajan en %APPDATA%\\Pascore\\trabajo con las
    skills del estudio adaptadas a ese equipo."""

    def _rutas(self):
        from unittest import mock
        A = self.A
        return (mock.patch.object(A, "python_windows", return_value=r"C:\Py\python.exe"),
                mock.patch.object(A, "carpeta_engine", return_value=r"C:\Addins\2025\agente\engine"),
                mock.patch.object(A, "carpeta_conocimiento", return_value=r"C:\Addins\2025\agente\conocimiento"))

    def test_skills_para_claude_y_codex(self):
        import tempfile
        from unittest import mock
        A = self.A
        py, motor, saber = self._rutas()
        with tempfile.TemporaryDirectory() as origen, tempfile.TemporaryDirectory() as trabajo, py, motor, saber, \
                mock.patch.dict(os.environ, {"PASCORE_SKILLS": origen, "PASCORE_CARPETA_TRABAJO_WIN": trabajo}):
            os.makedirs(os.path.join(origen, "presupuesto-obra", "references"))
            with open(os.path.join(origen, "presupuesto-obra", "SKILL.md"), "w", encoding="utf-8") as f:
                f.write("Archivos en `%s`.\n`/usr/bin/python3 presupuesto.py x`\n`python3 plan_rules.py built`\n"
                        "PDF en `/opt/revit/NORMAS`.\n" % A.MOTOR_ESTUDIO)
            with open(os.path.join(origen, "presupuesto-obra", "references", "tabla.csv"), "w") as f:
                f.write("a;b\n")
            A._skills_sello = None
            self.assertEqual(trabajo, A.carpeta_trabajo_nativa())
            for sub in (".claude", ".agents"):
                carpeta = os.path.join(trabajo, sub, "skills", "presupuesto-obra")
                with open(os.path.join(carpeta, "SKILL.md"), encoding="utf-8") as f:
                    texto = f.read()
                self.assertIn(r"C:\Addins\2025\agente\engine", texto)
                self.assertIn("C:/Py/python.exe presupuesto.py", texto)
                self.assertIn("C:/Py/python.exe plan_rules.py", texto)
                self.assertIn(r"C:\Addins\2025\agente\conocimiento", texto)
                for resto in ("deyvi", "/usr/bin/python3", "/opt/revit", "python3 "):
                    self.assertNotIn(resto, texto)
                self.assertTrue(os.path.isfile(os.path.join(carpeta, "references", "tabla.csv")))

    def test_skills_del_paquete_sin_rutas_del_estudio(self):
        import tempfile
        from unittest import mock
        A = self.A
        py, motor, saber = self._rutas()
        with tempfile.TemporaryDirectory() as trabajo, py, motor, saber, \
                mock.patch.dict(os.environ, {"PASCORE_CARPETA_TRABAJO_WIN": trabajo}):
            os.environ.pop("PASCORE_SKILLS", None)
            A._skills_sello = None
            A.carpeta_trabajo_nativa()
            raiz = os.path.join(trabajo, ".agents", "skills")
            nombres = sorted(n for n in os.listdir(raiz) if os.path.isfile(os.path.join(raiz, n, "SKILL.md")))
            self.assertEqual(sorted(A.SKILLS_ESTUDIO), nombres)
            for r, _, fs in os.walk(raiz):
                for n in fs:
                    if n.endswith(".md"):
                        with open(os.path.join(r, n), encoding="utf-8") as f:
                            texto = f.read()
                        for resto in (A.MOTOR_ESTUDIO, "/opt/revit/NORMAS", "/usr/bin/python3"):
                            self.assertNotIn(resto, texto, os.path.join(r, n))

    def test_persona_nativa_con_python_de_windows(self):
        py, motor, saber = self._rutas()
        with py, motor, saber:
            nativa = self.A.persona_agente(nativo=True)
            wsl = self.A.persona_agente()
        self.assertIn("C:/Py/python.exe (lleva PIL", nativa)
        self.assertNotIn("/usr/bin/python3", nativa)
        self.assertIn("/usr/bin/python3", wsl)
        for marca in ("%ENGINE%", "%MOTOR_DEV%", "%PYTHON_FUERA%"):
            self.assertNotIn(marca, nativa)

    def test_codex_puede_entregar_fuera_de_su_carpeta(self):
        casa = os.path.expanduser("~")
        self.assertEqual([casa], self.A.raices_escribibles(True))
