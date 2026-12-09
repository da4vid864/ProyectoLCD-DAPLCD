"""Orquestador: carga, limpia, corre los análisis y genera el reporte."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from .analisis import AnalisisVentas, Analizador, PredictorRecompra, SegmentadorClientes
from .fuentes import FuenteDatos, fuente_para
from .preprocesamiento import Preprocesador
from .reporte import Reporte


class ProyectoAnalisis:
    ANALISIS_DISPONIBLES = ("ventas", "segmentos", "recompra")

    def __init__(self, fuente: FuenteDatos | str | Path, carpeta_salida: str | Path = "resultados",
                 fecha_corte: date = date(2026, 6, 1), fecha_fin: date = date(2026, 12, 1),
                 meses_pronostico: int = 6, k: int | None = 4, semilla: int = 42):
        self.fuente = fuente if isinstance(fuente, FuenteDatos) else fuente_para(fuente)
        self.reporte = Reporte(carpeta_salida)
        self.fecha_corte, self.fecha_fin = fecha_corte, fecha_fin
        self.meses_pronostico, self.semilla, self.k = meses_pronostico, semilla, k
        self.preprocesador: Preprocesador | None = None
        self.analisis: dict[str, Analizador] = {}

    def preparar(self) -> Preprocesador:
        self.preprocesador = Preprocesador(self.fuente.cargar()).limpiar()
        return self.preprocesador

    def _crear(self, nombre: str) -> Analizador:
        p = self.preprocesador
        if nombre == "ventas":
            return AnalisisVentas(p, self.meses_pronostico, self.semilla)
        if nombre == "segmentos":
            return SegmentadorClientes(p, fecha_ref=self.fecha_fin, k=self.k, semilla=self.semilla)
        if nombre == "recompra":
            return PredictorRecompra(p, self.fecha_corte, self.fecha_fin, semilla=self.semilla)
        raise ValueError(f"Análisis desconocido: {nombre}")

    def ejecutar(self, solo: list[str] | None = None) -> dict:
        if self.preprocesador is None:
            self.preparar()
        resumen = {"datos": self.preprocesador.bitacora}
        graficar = {"ventas": self.reporte.graficas_ventas, "segmentos": self.reporte.graficas_segmentos,
                    "recompra": self.reporte.graficas_recompra}
        for nombre in solo or self.ANALISIS_DISPONIBLES:
            a = self._crear(nombre)
            a.ejecutar()
            graficar[nombre](a)
            self.analisis[nombre] = a
            resumen[nombre] = a.resumen()
        self.reporte.guardar_resumen(resumen)
        return resumen
