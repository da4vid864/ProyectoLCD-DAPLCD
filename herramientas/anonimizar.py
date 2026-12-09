"""Genera el dataset público (anonimizado) a partir del Excel privado de compras homologadas.

Este script se corre UNA vez, en la computadora que tiene el Excel original. El Excel
contiene nombres, correos, teléfonos y direcciones de clientes; nada de eso sale de aquí.
El CSV resultante solo conserva:

    id_pedido, id_cliente (seudónimo), fecha, canal, estado, total_mxn,
    region (estado de la República), categoria, condicion, n_articulos, vendedor (seudónimo)

Uso:
    python herramientas/anonimizar.py RUTA_AL_EXCEL.xlsx
    python herramientas/anonimizar.py RUTA_AL_EXCEL.xlsx --factor 0.85   # escala los montos
"""
from __future__ import annotations

import argparse
import random
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "datos" / "pedidos_anonimizados.csv"

CANALES = {
    "Shopify": "Tienda en línea",
    "Odoo": "Chat / showroom",
    "Shopify + Odoo": "Tienda en línea",
}

ESTADOS = {
    "PAID": "pagado",
    "Confirmado": "confirmado",
    "Cancelado": "cancelado",
    "PENDING": "pendiente",
    "PARTIALLY_PAID": "pendiente",
    "EXPIRED": "cancelado",
    "REFUNDED": "reembolsado",
    "PARTIALLY_REFUNDED": "pagado",  # se quedó con el equipo; solo devolvió una parte
}

REGIONES = {"México": "Estado de México", "Mexico": "Estado de México"}

# El orden importa: la primera categoría que coincide gana.
CATEGORIAS: list[tuple[str, tuple[str, ...]]] = [
    ("Hielo", ("hielo",)),
    ("Lavado", ("lavaloza", "lavavajilla", "pastilla", "detergente")),
    ("Bebidas y postres", ("cafe", "espresso", "granizad", "dispensador de bebida", "jugo",
                           "helado", "chocolatera", "crepera")),
    ("Refrigeración", ("refriger", "congelador", "vitrina", "enfriador", "conservador",
                       "cofre", "camara fria", "cava", "nevera", "abatidor", "frigobar",
                       "bajo chef", "base chef", "imbera", "arf-")),
    ("Cocción", ("horno", "estufa", "plancha", "freidora", "asador", "rosticer", "parrilla",
                 "salamandra", "marmita", "wok", "comal", "tostador", "quemador", "vapor",
                 "combi", "unox", "rational", "turbofan", "multichef", "doneraky", "trompo",
                 "calentador", "baño maria", "bano maria", "tortill")),
    ("Preparación", ("batidora", "bati-", "amasadora", "licuador", "procesador", "rebanadora",
                     "molino", "cortadora", "empacadora", "sellador", "bascula", "mezcladora",
                     "picadora", "laminadora", "embutidora", "centrifugador")),
    ("Acero y mobiliario", ("mesa", "tarja", "campana", "rack", "anaquel", "carro", "repisa",
                            "fregadero", "lavamanos", "lavabo", "estante", "espiguero",
                            "gabinete", "mueble", "jockey", "inox")),
    ("Accesorios", ("inserto", "tapa", "charola", "utensil", "cuchillo", "sarten", "olla",
                    "filtro", "bandeja", "pinza", "contenedor", "guante", "disco", "tabla",
                    "bote", "locker", "entero", "tercio", "octavo")),
    ("Servicio y envío", ("serv", "envio", "instalacion", "mantenimiento", "mantto", "flete",
                          "anticipo", "refaccion", "garantia")),
]

PATRON_LINEA = re.compile(r"^\s*(\d+)\s*×\s*(.*)$")


def sin_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def categoria_de_linea(descripcion: str) -> str:
    d = sin_acentos(descripcion)
    for nombre, claves in CATEGORIAS:
        if any(sin_acentos(c) in d for c in claves):
            return nombre
    return "Otro"


def describir_productos(texto) -> tuple[str, str, float | None]:
    """Devuelve (categoría principal, condición, número de artículos)."""
    if not isinstance(texto, str) or not texto.strip():
        return "Sin detalle", "Sin dato", None
    lineas = [l for l in texto.split(";") if l.strip()]
    piezas, categorias = 0, []
    for linea in lineas:
        m = PATRON_LINEA.match(linea)
        cantidad, desc = (int(m.group(1)), m.group(2)) if m else (1, linea)
        piezas += cantidad
        categorias.append(categoria_de_linea(desc))
    # la categoría principal es la primera que no sea servicio/envío
    principal = next((c for c in categorias if c != "Servicio y envío"), categorias[0])
    t = sin_acentos(texto)
    if "seminuevo" in t or "semi nuevo" in t or "usado" in t:
        condicion = "Seminuevo"
    elif "outlet" in t:
        condicion = "Outlet"
    else:
        condicion = "Nuevo"
    return principal, condicion, float(piezas)


def seudonimos(valores, prefijo: str, semilla: int) -> dict:
    unicos = sorted({v for v in valores if isinstance(v, str)})
    random.Random(semilla).shuffle(unicos)
    return {v: f"{prefijo}{i + 1:04d}" for i, v in enumerate(unicos)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("excel", type=Path, help="Excel de homologación (hoja 'Compras homologadas')")
    ap.add_argument("--hoja", default="Compras homologadas")
    ap.add_argument("--factor", type=float, default=1.0,
                    help="Multiplica todos los montos (para no publicar ventas reales). Default 1.0")
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    args = ap.parse_args()

    df = pd.read_excel(args.excel, sheet_name=args.hoja)
    df = df.sort_values(["Fecha", "Pedido Shopify", "Pedido Odoo"], na_position="last").reset_index(drop=True)

    clientes = seudonimos(df["ID cliente"], "C", args.semilla)
    vendedores = seudonimos(df["Vendedor Odoo"], "V", args.semilla + 1)
    vendedores = {k: v.replace("V00", "V") for k, v in vendedores.items()}

    desc = df["Productos (Shopify)"].apply(describir_productos)

    salida = pd.DataFrame({
        "id_pedido": [f"P{i + 1:05d}" for i in range(len(df))],
        "id_cliente": df["ID cliente"].map(clientes),
        "fecha": pd.to_datetime(df["Fecha"]).dt.strftime("%Y-%m-%d"),
        "canal": df["Origen"].map(CANALES).fillna("Otro"),
        "estado": df["Estado"].map(ESTADOS).fillna("otro"),
        "total_mxn": (df["Total MXN"].fillna(0) * args.factor).round(2),
        "region": df["Estado (dir.)"].replace(REGIONES).fillna("Sin dato"),
        "categoria": [d[0] for d in desc],
        "condicion": [d[1] for d in desc],
        "n_articulos": [d[2] for d in desc],
        "vendedor": df["Vendedor Odoo"].map(vendedores).fillna("Tienda en línea"),
    })

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    salida.to_csv(args.salida, index=False, encoding="utf-8")
    print(f"{len(salida)} pedidos, {salida['id_cliente'].nunique()} clientes -> {args.salida}")
    print(salida["categoria"].value_counts().to_string())


if __name__ == "__main__":
    main()
