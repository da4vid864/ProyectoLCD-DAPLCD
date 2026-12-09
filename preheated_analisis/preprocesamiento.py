"""Limpieza de datos y construcción de tablas derivadas (serie mensual, RFM)."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .modelos import Cliente, Pedido


class Preprocesador:
    """Convierte el DataFrame crudo en objetos Pedido/Cliente y tablas listas para analizar."""

    def __init__(self, df: pd.DataFrame):
        self.df_original = df
        self.df: pd.DataFrame | None = None
        self._pedidos: list[Pedido] | None = None
        self.bitacora: dict[str, int] = {}

    def limpiar(self) -> "Preprocesador":
        df = self.df_original.copy()
        self.bitacora["filas_originales"] = len(df)
        df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
        df = df.drop_duplicates(subset="id_pedido")
        df = df.dropna(subset=["fecha", "id_cliente"])
        df["region"] = df["region"].fillna("Sin dato")
        df["categoria"] = df["categoria"].fillna("Sin detalle")
        self._pedidos = [Pedido.desde_fila(f) for f in df.to_dict("records")]
        validos = {p.id_pedido for p in self._pedidos if p.es_valido}
        df["es_valido"] = df["id_pedido"].isin(validos)
        self.bitacora["filas_limpias"] = len(df)
        self.bitacora["pedidos_validos"] = int(df["es_valido"].sum())
        self.bitacora["pedidos_descartados"] = int((~df["es_valido"]).sum())
        self.df = df
        return self

    def _requiere_limpieza(self) -> None:
        if self.df is None:
            self.limpiar()

    @property
    def ventas(self) -> pd.DataFrame:
        """Solo los pedidos que cuentan como venta."""
        self._requiere_limpieza()
        return self.df[self.df["es_valido"]].copy()

    def pedidos(self) -> list[Pedido]:
        self._requiere_limpieza()
        return list(self._pedidos)

    def clientes(self, hasta: date | None = None, desde: date | None = None) -> dict[str, Cliente]:
        """Arma los clientes con sus pedidos dentro de [desde, hasta)."""
        resultado: dict[str, Cliente] = {}
        for p in self.pedidos():
            if hasta and p.fecha >= hasta:
                continue
            if desde and p.fecha < desde:
                continue
            resultado.setdefault(p.id_cliente, Cliente(p.id_cliente)).agregar_pedido(p)
        return {k: c for k, c in resultado.items() if c.frecuencia() > 0}

    def ultimo_mes_completo(self) -> pd.Period:
        fin = self.ventas["fecha"].max()
        mes = fin.to_period("M")
        return mes if fin.day == fin.days_in_month else mes - 1

    def serie_mensual(self, solo_meses_completos: bool = True) -> pd.DataFrame:
        v = self.ventas
        v["mes"] = v["fecha"].dt.to_period("M")
        serie = v.groupby("mes").agg(ventas_mxn=("total_mxn", "sum"), pedidos=("id_pedido", "count"),
                                     clientes=("id_cliente", "nunique"))
        todos = pd.period_range(serie.index.min(), serie.index.max(), freq="M")
        serie = serie.reindex(todos, fill_value=0)
        if solo_meses_completos:
            serie = serie[serie.index <= self.ultimo_mes_completo()]
        serie.index.name = "mes"
        return serie.reset_index()

    def tabla_rfm(self, fecha_ref: date, hasta: date | None = None) -> pd.DataFrame:
        clientes = self.clientes(hasta=hasta)
        return pd.DataFrame([c.a_rfm(fecha_ref) for c in clientes.values()])
