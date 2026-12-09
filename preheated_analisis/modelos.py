"""Modelo de dominio: Pedido y Cliente."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

import pandas as pd


@dataclass(frozen=True)
class Pedido:
    """Una compra. Es inmutable: una vez leída no cambia."""

    id_pedido: str
    id_cliente: str
    fecha: date
    canal: str
    estado: str
    total_mxn: float
    region: str
    categoria: str
    condicion: str
    n_articulos: float | None
    vendedor: str

    ESTADOS_VALIDOS: ClassVar[frozenset[str]] = frozenset({"pagado", "confirmado"})

    @property
    def es_valido(self) -> bool:
        """Cuenta como venta: pagado o confirmado y con monto mayor a cero."""
        return self.estado in self.ESTADOS_VALIDOS and self.total_mxn > 0

    @classmethod
    def desde_fila(cls, fila: dict) -> "Pedido":
        n = fila.get("n_articulos")
        return cls(
            id_pedido=str(fila["id_pedido"]),
            id_cliente=str(fila["id_cliente"]),
            fecha=pd.Timestamp(fila["fecha"]).date(),
            canal=str(fila["canal"]),
            estado=str(fila["estado"]),
            total_mxn=float(fila["total_mxn"]),
            region=str(fila["region"]),
            categoria=str(fila["categoria"]),
            condicion=str(fila["condicion"]),
            n_articulos=None if pd.isna(n) else float(n),
            vendedor=str(fila["vendedor"]),
        )


class Cliente:
    """Agrupa los pedidos de una persona o negocio y calcula sus indicadores (RFM)."""

    def __init__(self, id_cliente: str):
        self.id_cliente = id_cliente
        self._pedidos: list[Pedido] = []

    def agregar_pedido(self, pedido: Pedido) -> None:
        if pedido.id_cliente != self.id_cliente:
            raise ValueError("El pedido no pertenece a este cliente")
        self._pedidos.append(pedido)

    @property
    def pedidos(self) -> list[Pedido]:
        """Solo los pedidos válidos, ordenados por fecha."""
        return sorted((p for p in self._pedidos if p.es_valido), key=lambda p: p.fecha)

    def frecuencia(self) -> int:
        return len(self.pedidos)

    def monto_total(self) -> float:
        return sum(p.total_mxn for p in self.pedidos)

    def ticket_promedio(self) -> float:
        f = self.frecuencia()
        return self.monto_total() / f if f else 0.0

    def primera_compra(self) -> date | None:
        p = self.pedidos
        return p[0].fecha if p else None

    def ultima_compra(self) -> date | None:
        p = self.pedidos
        return p[-1].fecha if p else None

    def recencia_dias(self, fecha_ref: date) -> int | None:
        u = self.ultima_compra()
        return (fecha_ref - u).days if u else None

    def antiguedad_dias(self, fecha_ref: date) -> int | None:
        p = self.primera_compra()
        return (fecha_ref - p).days if p else None

    def _mas_comun(self, atributo: str, ignorar: tuple[str, ...] = ()) -> str:
        c = Counter(getattr(p, atributo) for p in self.pedidos if getattr(p, atributo) not in ignorar)
        return c.most_common(1)[0][0] if c else "Sin dato"

    def canal_principal(self) -> str:
        return self._mas_comun("canal")

    def region(self) -> str:
        return self._mas_comun("region", ignorar=("Sin dato",))

    def categoria_principal(self) -> str:
        return self._mas_comun("categoria", ignorar=("Sin detalle",))

    def a_rfm(self, fecha_ref: date) -> dict:
        return {
            "id_cliente": self.id_cliente,
            "recencia_dias": self.recencia_dias(fecha_ref),
            "frecuencia": self.frecuencia(),
            "monto_total": round(self.monto_total(), 2),
            "ticket_promedio": round(self.ticket_promedio(), 2),
            "antiguedad_dias": self.antiguedad_dias(fecha_ref),
            "canal_principal": self.canal_principal(),
            "region": self.region(),
            "categoria_principal": self.categoria_principal(),
        }

    def __repr__(self) -> str:
        return f"Cliente({self.id_cliente!r}, pedidos={self.frecuencia()}, monto={self.monto_total():,.0f})"
