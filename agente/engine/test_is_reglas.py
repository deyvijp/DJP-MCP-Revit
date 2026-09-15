# -*- coding: utf-8 -*-
"""Pruebas de is_reglas (sin Revit)."""
import json
import os
import unittest

import is_reglas

CASA4 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pruebas", "casa4_ie.json")


class Clases(unittest.TestCase):
    def test_reconoce_las_familias_del_estudio(self):
        casos = {"ADA_Tank_Toilet_4266": "inodoro",
                 "Fregadero de ba\xf1o - De pie": "lavamanos",
                 "Shower_columns_15486": "ducha",
                 "Ba\xf1era (1)": "banera",
                 "Fregadero de cocina - 2 lavabos normales": "fregadero",
                 "Washer_320": "lavadora",
                 "Silla comedor": None}
        for familia, clase in casos.items():
            self.assertEqual(clase, is_reglas.clase_de(familia), familia)

    def test_la_mampara_no_es_otra_ducha(self):
        self.assertIsNone(is_reglas.clase_de("Sanitary_Shower-screens_Duscholux_DuschoGravity_Slider-door-shower"))
        self.assertEqual("ducha", is_reglas.clase_de("Shower_columns_15486 (1)"))

    def test_siglas_de_la_leyenda_del_mopc(self):
        self.assertEqual("Lm", is_reglas.SIGLA["lavamanos"])     # R-008 Anexo 1 h
        self.assertEqual("Fr", is_reglas.SIGLA["fregadero"])
        self.assertEqual("Lv", is_reglas.SIGLA["lavadero"])

    def test_pluvial_por_las_tablas_15_y_16(self):
        self.assertEqual('3"', is_reglas.bajante_pluvial(47.0))       # 188 m2 / 4 bajantes
        self.assertEqual('4"', is_reglas.bajante_pluvial(300.0))
        self.assertEqual('4"', is_reglas.colector_pluvial(188.0, 2.0))  # 2 %: 4" hasta 246 m2
        self.assertEqual('6"', is_reglas.colector_pluvial(188.0, 1.0))  # 1 %: 4" solo hasta 167
        b = is_reglas.bajantes_de_techo((0, 0, 10, 19), 188.0)
        self.assertEqual(4, len(b))
        self.assertEqual('3"', b[0]["diametro"])

    def test_diametro_de_agua_fria_por_aparatos(self):
        self.assertEqual('1/2"', is_reglas.diametro_af(2))
        self.assertEqual('3/4"', is_reglas.diametro_af(3))
        self.assertEqual('1"', is_reglas.diametro_af(12))

    def test_diametros_del_cuadro_del_estudio(self):
        i = is_reglas.ficha("inodoro")
        self.assertEqual('4"', i["ar"])          # R-008: inodoro Ø4"
        self.assertEqual('1/2"', i["af"])
        self.assertIsNone(i["ac"])
        for clase in ("lavamanos", "ducha", "fregadero", "lavadora"):
            self.assertEqual('2"', is_reglas.ficha(clase)["ar"], clase)

    def test_ventilacion_una_por_bano_con_inodoro(self):
        aparatos = [{"clase": "inodoro", "x": 1.0, "y": 1.0, "habitacion": "Ba\xf1o D1", "nivel": "Nivel 1"},
                    {"clase": "lavamanos", "x": 1.4, "y": 1.0, "habitacion": "Ba\xf1o D1", "nivel": "Nivel 1"},
                    {"clase": "inodoro", "x": 5.0, "y": 1.0, "habitacion": "Ba\xf1o D2", "nivel": "Nivel 1"}]
        cv = is_reglas.ventilaciones(aparatos)
        self.assertEqual(2, len(cv))
        self.assertEqual('3"', cv[0]["diametro"])           # Tabla 19
        self.assertEqual(0.35, cv[0]["altura_sobre_techo_m"])  # Art. 130 e

    def test_cisterna_por_dotacion(self):
        habs = [{"nombre": "Dormitorio 1", "caja": [0, 0, 3, 3]},
                {"nombre": "Dormitorio 2", "caja": [0, 0, 3, 3]},
                {"nombre": "Sala", "caja": [0, 0, 5, 5]}]
        c = is_reglas.volumen_cisterna(habs)
        self.assertEqual(2, c["dormitorios"])
        self.assertEqual(2400, c["litros"])       # 4 personas x 300 l x 2 dias
        self.assertTrue(600 <= c["galones"] <= 700)

    def test_trampa_de_grasa_junto_al_fregadero(self):
        ap = [{"clase": "fregadero", "x": 2.0, "y": 3.0, "habitacion": "Cocina", "nivel": "Nivel 1"}]
        tg = is_reglas.trampa_de_grasa(ap)
        self.assertEqual(1.00, tg["largo_m"])     # Art. 135
        self.assertEqual(0.80, tg["ancho_m"])
        self.assertEqual(5.00, tg["max_del_fregadero_m"])
        self.assertIsNone(is_reglas.trampa_de_grasa([]))


@unittest.skipUnless(os.path.isfile(CASA4), "falta el volcado de la Casa 4")
class Casa4(unittest.TestCase):
    def test_desagues_de_piso_en_banos_y_lavado(self):
        with open(CASA4, encoding="utf-8") as f:
            habs = [h for h in json.load(f)["habitaciones"] if h["nivel"] == "Nivel 1"]
        dp = is_reglas.desagues_de_piso(habs)
        nombres = sorted(set(d["habitacion"] for d in dp))
        self.assertIn("Lavado", nombres)
        self.assertTrue(any(n.startswith("Ba\xf1o") for n in nombres), nombres)
        for d in dp:
            self.assertEqual('2"', d["ar"])


if __name__ == "__main__":
    unittest.main()
