# -*- coding: utf-8 -*-
"""Pruebas de la geometria pura de is_planta (sin Revit)."""
import unittest

import is_planta as ip


class Obstaculos(unittest.TestCase):
    # ventana del bano del 2do nivel de Plantation (caja real + 0.12 de holgura)
    VENTANA = ((87.44 - 0.12, -4.45 - 0.12, 88.44 + 0.12, -3.55 + 0.12), "ventana")

    def test_la_bajante_en_la_ventana_choca_y_se_corre_fuera(self):
        obst = [[], [self.VENTANA]]
        p = (88.16, -4.34)
        self.assertEqual(("ventana", 1), ip._choque(p, [0, 1], obst))
        caja = (88.04, -4.80, 90.44, -3.20)              # el bano 8
        q, d = ip._deslizar(p, (0.0, 1.0), caja, [0, 1], obst)
        self.assertIsNotNone(d)
        self.assertIsNone(ip._choque(q, [0, 1], obst))
        self.assertTrue(caja[1] + 0.10 <= q[1] <= caja[3] - 0.10)

    def test_solo_cuenta_en_los_niveles_que_atraviesa(self):
        obst = [[], [self.VENTANA]]
        self.assertIsNone(ip._choque((88.16, -4.34), [0], obst))

    def test_sin_sitio_no_inventa(self):
        obst = [[((0, 0, 10, 10), "ventana")]]
        q, d = ip._deslizar((5, 5), (1.0, 0.0), (0, 0, 10, 10), [0], obst)
        self.assertIsNone(d)
        self.assertEqual((5, 5), q)


class Geometria(unittest.TestCase):
    def test_area_proyectada_y_punto_dentro(self):
        l = [(0, 0), (10, 0), (10, 5), (4, 5), (4, 8), (0, 8)]
        self.assertAlmostEqual(62.0, ip._area(l))
        self.assertTrue(ip._dentro((2, 7), l))
        self.assertFalse(ip._dentro((8, 7), l))

    def test_arbol_suma_aparatos_hacia_la_raiz(self):
        pts = [(0, 0), (1, 0), (2, 0), (3, 0)]
        aristas = dict(((i, j), n) for i, j, n in ip._arbol_con_raiz(pts, 0))
        self.assertEqual(3, aristas[(0, 1)])             # el primer tramo lleva los tres
        self.assertEqual(1, aristas[(2, 3)])

    def test_cruza(self):
        self.assertTrue(ip._cruza((93.9, -2.0), (99.3, -2.0), (95.94, -3.0, 97.58, -0.8)))
        self.assertFalse(ip._cruza((97.5, -2.0), (99.3, -2.0), (91.93, -3.0, 94.04, -0.8)))


if __name__ == "__main__":
    unittest.main()
