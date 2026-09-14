# -*- coding: utf-8 -*-
"""Pruebas de ie_reglas con la Casa 4 de prueba (sin Revit).

    /usr/bin/python3 -m unittest test_ie_reglas
"""
import json
import math
import os
import unittest

import ie_reglas

CASA4 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pruebas", "casa4_ie.json")


class Clasificacion(unittest.TestCase):
    def test_palabra_completa(self):
        # "Antesala" contiene "sala" y salia con abanico de sala (Casa 4, 2026-09-13)
        self.assertEqual("circulacion", ie_reglas.tipo_de("Antesala"))
        self.assertEqual("sala", ie_reglas.tipo_de("Sala de estar"))
        self.assertEqual("dormitorio", ie_reglas.tipo_de("Habitaci\xf3n"))
        self.assertEqual("bano", ie_reglas.tipo_de("Ba\xf1o D1"))
        self.assertEqual("closet", ie_reglas.tipo_de("Cl\xf3set D2"))
        self.assertEqual("exterior", ie_reglas.tipo_de("Terraza"))


@unittest.skipUnless(os.path.isfile(CASA4), "falta el volcado de la Casa 4")
class Casa4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CASA4, encoding="utf-8") as f:
            r = json.load(f)
        cls.habs = [h for h in r["habitaciones"] if h["nivel"] == "Nivel 1"]
        cls.puertas = r["puertas"]
        cls.salidas = ie_reglas.lista(cls.habs, cls.puertas, "Nivel 1")

    def test_cada_habitacion_tiene_luz(self):
        # R-003 2.11: al menos una salida de alumbrado por salon habitable, pasillo y escalera
        con_luz = set(s["habitacion"] for s in self.salidas if s["tipo"] in ("luz_techo", "abanico"))
        self.assertEqual(set(h["nombre"] for h in self.habs), con_luz)

    def test_interruptor_dentro_de_su_habitacion(self):
        for s in self.salidas:
            if s["tipo"] != "interruptor":
                continue
            h = [x for x in self.habs if x["nombre"] == s["habitacion"]][0]
            x0, y0, x1, y1 = h["caja"]
            if ie_reglas.tipo_de(h["nombre"]) == "exterior":
                continue      # la luz de fuera se enciende desde dentro
            self.assertTrue(x0 - 0.02 <= s["x"] <= x1 + 0.02 and y0 - 0.02 <= s["y"] <= y1 + 0.02, s["habitacion"])

    def test_interruptor_de_la_terraza_dentro_de_casa(self):
        s = [q for q in self.salidas if q["tipo"] == "interruptor" and q["habitacion"] == "Terraza"][0]
        t = [h for h in self.habs if h["nombre"] == "Terraza"][0]
        x0, y0, x1, y1 = t["caja"]
        self.assertFalse(x0 <= s["x"] <= x1 and y0 <= s["y"] <= y1)

    def test_circuitos_dentro_del_limite_del_r003(self):
        cuenta = {}
        for s in self.salidas:
            if s["tipo"] in ("luz_techo", "abanico", "luz_pared"):
                cuenta[s["circuito"]] = cuenta.get(s["circuito"], 0) + 1
        self.assertTrue(all(n <= ie_reglas.MAX_SALIDAS for n in cuenta.values()), cuenta)
        self.assertTrue(all(c % 2 == 1 for c in cuenta), "los de alumbrado van en impares (120 V)")

    def test_un_panel(self):
        paneles = [s for s in self.salidas if s["tipo"] == "panel"]
        self.assertEqual(1, len(paneles))
        self.assertEqual("Lavado", paneles[0]["habitacion"])

    def test_arbol_minimo(self):
        pts = [(0, 0), (1, 0), (2, 0), (2, 1)]
        aristas = ie_reglas.arbol(pts)
        self.assertEqual(3, len(aristas))
        largo = sum(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i, j in aristas)
        self.assertAlmostEqual(3.0, largo)


if __name__ == "__main__":
    unittest.main()
