"""Pruebas: python -m unittest -v"""
import tempfile
import unittest
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from preheated_analisis import (AnalisisVentas, Cliente, FuenteCSV, Pedido, PredictorRecompra,
                                Preprocesador, ProyectoAnalisis, SegmentadorClientes)

RAIZ = Path(__file__).resolve().parent.parent
DATOS_REALES = RAIZ / "datos" / "pedidos_anonimizados.csv"


def datos_sinteticos(n_clientes: int = 120, semilla: int = 0) -> pd.DataFrame:
    """Pedidos inventados con la misma estructura que el CSV real."""
    rng = np.random.default_rng(semilla)
    filas, i = [], 0
    for c in range(n_clientes):
        for _ in range(rng.integers(1, 5)):
            i += 1
            filas.append({
                "id_pedido": f"P{i:05d}", "id_cliente": f"C{c:04d}",
                "fecha": (pd.Timestamp("2024-01-01") + pd.Timedelta(days=int(rng.integers(0, 1000)))).date(),
                "canal": rng.choice(["Tienda en línea", "Chat / showroom"]),
                "estado": rng.choice(["pagado", "confirmado", "cancelado"], p=[.5, .45, .05]),
                "total_mxn": float(rng.lognormal(10, 1)), "region": rng.choice(["Jalisco", "Ciudad de México"]),
                "categoria": rng.choice(["Cocción", "Refrigeración"]), "condicion": "Nuevo",
                "n_articulos": 1, "vendedor": "V01",
            })
    return pd.DataFrame(filas)


class TestModelos(unittest.TestCase):
    def setUp(self):
        base = dict(id_cliente="C1", canal="Tienda en línea", region="Jalisco", categoria="Cocción",
                    condicion="Nuevo", n_articulos=1, vendedor="V01")
        self.p1 = Pedido(id_pedido="P1", fecha=date(2026, 1, 10), estado="pagado", total_mxn=1000, **base)
        self.p2 = Pedido(id_pedido="P2", fecha=date(2026, 3, 10), estado="confirmado", total_mxn=3000, **base)
        self.cancelado = Pedido(id_pedido="P3", fecha=date(2026, 4, 1), estado="cancelado", total_mxn=500, **base)

    def test_pedido_valido(self):
        self.assertTrue(self.p1.es_valido)
        self.assertFalse(self.cancelado.es_valido)

    def test_cliente_rfm(self):
        c = Cliente("C1")
        for p in (self.p1, self.p2, self.cancelado):
            c.agregar_pedido(p)
        self.assertEqual(c.frecuencia(), 2)          # el cancelado no cuenta
        self.assertEqual(c.monto_total(), 4000)
        self.assertEqual(c.ticket_promedio(), 2000)
        self.assertEqual(c.recencia_dias(date(2026, 3, 20)), 10)

    def test_pedido_de_otro_cliente(self):
        with self.assertRaises(ValueError):
            Cliente("C2").agregar_pedido(self.p1)


class TestAnalisis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prep = Preprocesador(datos_sinteticos()).limpiar()

    def test_limpieza(self):
        b = self.prep.bitacora
        self.assertEqual(b["pedidos_validos"] + b["pedidos_descartados"], b["filas_limpias"])

    def test_ventas(self):
        r = AnalisisVentas(self.prep, meses_pronostico=3).ejecutar()
        self.assertEqual(len(r["regresion"]["pronostico"]), 3)
        self.assertGreater(r["ventas_totales_mxn"], 0)

    def test_segmentos(self):
        r = SegmentadorClientes(self.prep, fecha_ref=date(2026, 12, 1), k=3).ejecutar()
        self.assertEqual(r["k_elegido"], 3)
        self.assertEqual(sum(s["clientes"] for s in r["perfil_segmentos"]), r["clientes"])

    def test_recompra(self):
        r = PredictorRecompra(self.prep, date(2025, 10, 1), date(2026, 10, 1)).ejecutar()
        for m in r["metricas"]:
            self.assertTrue(0 <= m["auc_roc"] <= 1)

    def test_fechas_invalidas(self):
        with self.assertRaises(ValueError):
            PredictorRecompra(self.prep, date(2026, 1, 1), date(2025, 1, 1))


class TestFuente(unittest.TestCase):
    def test_columnas_faltantes(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "malo.csv"
            pd.DataFrame({"a": [1]}).to_csv(ruta, index=False)
            with self.assertRaises(ValueError):
                FuenteCSV(ruta).cargar()

    def test_archivo_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            FuenteCSV("no_existe.csv").cargar()


@unittest.skipUnless(DATOS_REALES.exists(), "no está el CSV de datos")
class TestDatosReales(unittest.TestCase):
    def test_proyecto_completo(self):
        with tempfile.TemporaryDirectory() as d:
            resumen = ProyectoAnalisis(DATOS_REALES, d).ejecutar()
            self.assertEqual(set(resumen), {"datos", "ventas", "segmentos", "recompra"})
            self.assertEqual(len(list(Path(d, "graficas").glob("*.png"))), 9)


if __name__ == "__main__":
    unittest.main()
