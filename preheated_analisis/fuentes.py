"""Fuentes de datos: de dónde se leen los pedidos."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

COLUMNAS_REQUERIDAS = (
    "id_pedido", "id_cliente", "fecha", "canal", "estado", "total_mxn",
    "region", "categoria", "condicion", "n_articulos", "vendedor",
)


class FuenteDatos(ABC):
    """Clase abstracta: cualquier origen de pedidos (CSV, Excel, base de datos...)."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)

    @abstractmethod
    def leer(self) -> pd.DataFrame:
        """Lee el archivo y devuelve un DataFrame sin validar."""

    def validar(self, df: pd.DataFrame) -> pd.DataFrame:
        faltan = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
        if faltan:
            raise ValueError(f"Faltan columnas en {self.ruta.name}: {', '.join(faltan)}")
        df = df.copy()
        df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
        df["total_mxn"] = pd.to_numeric(df["total_mxn"], errors="coerce").fillna(0.0)
        df["n_articulos"] = pd.to_numeric(df["n_articulos"], errors="coerce")
        return df

    def cargar(self) -> pd.DataFrame:
        if not self.ruta.exists():
            raise FileNotFoundError(f"No existe el archivo de datos: {self.ruta}")
        return self.validar(self.leer())


class FuenteCSV(FuenteDatos):
    def __init__(self, ruta: str | Path, separador: str = ","):
        super().__init__(ruta)
        self.separador = separador

    def leer(self) -> pd.DataFrame:
        return pd.read_csv(self.ruta, sep=self.separador, encoding="utf-8")


class FuenteExcel(FuenteDatos):
    def __init__(self, ruta: str | Path, hoja: str | int = 0):
        super().__init__(ruta)
        self.hoja = hoja

    def leer(self) -> pd.DataFrame:
        return pd.read_excel(self.ruta, sheet_name=self.hoja)


def fuente_para(ruta: str | Path) -> FuenteDatos:
    """Elige la fuente según la extensión del archivo."""
    ruta = Path(ruta)
    if ruta.suffix.lower() in (".xlsx", ".xls"):
        return FuenteExcel(ruta)
    return FuenteCSV(ruta)
