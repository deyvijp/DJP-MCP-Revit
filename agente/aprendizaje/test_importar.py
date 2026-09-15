# -*- coding: utf-8 -*-
import json
import os
import tempfile
import unittest
import zipfile

import importar


def _zip(carpeta, nombre, mensajes, equipo="ab12cd34"):
    ruta = os.path.join(carpeta, nombre)
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("conversacion-2025.json", json.dumps({"sesion": "s1", "mensajes": mensajes}))
        z.writestr("manifiesto.json", json.dumps({"equipo": equipo, "pais": "do", "version": "PascoreAgente/1.21"}))
    return ruta


class Importar(unittest.TestCase):
    def test_saca_correcciones_con_su_respuesta_y_sin_repetidos(self):
        msgs = [{"quien": "Tú", "texto": "genera la sanitaria", "hora": "10:00"},
                {"quien": "Pascore", "texto": "Hecho: el colector va a 1.75 m del muro.", "hora": "10:01"},
                {"quien": "Tú", "texto": "está mal, en mi oficina el colector va a 1.50 m", "hora": "10:02"},
                {"quien": "Tú", "texto": "/estado", "hora": "10:03"}]
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as out:
            _zip(d, "a.zip", msgs)
            _zip(d, "b.zip", msgs)                      # la misma conversación exportada dos veces
            r = importar.importar(d, out)
            self.assertEqual(2, r["historiales"])
            self.assertEqual(4, r["mensajes"])          # sin repetidos
            self.assertEqual(1, r["correcciones"])      # «/estado» y «genera…» no son correcciones
            md = open(os.path.join(out, "revisar.md"), encoding="utf-8").read()
            self.assertIn("1.75 m del muro", md)        # lo que corrige
            self.assertIn("1.50 m", md)


if __name__ == "__main__":
    unittest.main()
