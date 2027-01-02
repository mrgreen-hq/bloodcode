import unittest
from pathlib import Path

from src.alertas import prioridad
from src.informe import informe
from src.lectura import leer


class PruebasDePrioridad(unittest.TestCase):
    def test_limites(self):
        for nivel, esperado in (
            (0, "Baja"), (3, "Baja"), (4, "Media"), (7, "Media"),
            (8, "Alta"), (11, "Alta"), (12, "Crítica"), (15, "Crítica"),
        ):
            with self.subTest(nivel=nivel):
                self.assertEqual(prioridad(nivel), esperado)

    def test_fuera_de_rango(self):
        for nivel in (-1, 16):
            with self.subTest(nivel=nivel), self.assertRaises(ValueError):
                prioridad(nivel)

    def test_informe(self):
        ruta = Path(__file__).resolve().parents[1] / "datos" / "eventos.json"
        self.assertEqual(
            informe(leer(ruta)),
            "Total 2 · Crítica 1 · Alta 0 · Media 1 · Baja 0\n"
            "Revisar · Primer evento de prueba",
        )
