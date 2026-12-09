"""Dibuja el diagrama de clases UML en docs/diagrama_clases.png (solo usa matplotlib).

Uso:  python herramientas/dibujar_uml.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

SALIDA = Path(__file__).resolve().parent.parent / "docs" / "diagrama_clases.png"

# nombre: (x, y, ancho, estereotipo, atributos, métodos)
CLASES = {
    "FuenteDatos": (0.5, 17.6, 5.2, "«abstract»", ["# ruta: Path"],
                    ["+ leer(): DataFrame  {abstract}", "+ validar(df): DataFrame", "+ cargar(): DataFrame"]),
    "FuenteCSV": (0.0, 12.9, 2.9, "", ["- separador: str"], ["+ leer(): DataFrame"]),
    "FuenteExcel": (3.2, 12.9, 2.9, "", ["- hoja: str|int"], ["+ leer(): DataFrame"]),
    "ProyectoAnalisis": (8.0, 17.6, 6.2, "", ["- fuente: FuenteDatos", "- reporte: Reporte",
                                              "- preprocesador: Preprocesador",
                                              "- analisis: dict[str, Analizador]",
                                              "- fecha_corte, fecha_fin: date"],
                         ["+ preparar(): Preprocesador", "+ ejecutar(solo): dict"]),
    "Reporte": (16.4, 17.6, 5.8, "", ["- carpeta: Path", "- archivos: list[Path]"],
                ["+ graficas_ventas(a)", "+ graficas_segmentos(s)", "+ graficas_recompra(p)",
                 "+ guardar_resumen(dict)"]),
    "Preprocesador": (8.0, 11.6, 6.2, "", ["- df_original: DataFrame", "- df: DataFrame",
                                           "- bitacora: dict"],
                      ["+ limpiar(): Preprocesador", "+ ventas: DataFrame", "+ pedidos(): list[Pedido]",
                       "+ clientes(desde, hasta): dict", "+ serie_mensual(): DataFrame",
                       "+ tabla_rfm(fecha_ref): DataFrame"]),
    "Cliente": (0.0, 9.6, 5.9, "", ["+ id_cliente: str", "- _pedidos: list[Pedido]"],
                ["+ agregar_pedido(p)", "+ frecuencia(): int", "+ monto_total(): float",
                 "+ recencia_dias(fecha): int", "+ antiguedad_dias(fecha): int",
                 "+ canal_principal(): str", "+ a_rfm(fecha): dict"]),
    "Pedido": (0.0, 3.6, 5.9, "«dataclass»", ["+ id_pedido, id_cliente: str", "+ fecha: date",
                                              "+ canal, estado, region: str", "+ categoria, condicion: str",
                                              "+ total_mxn: float"],
               ["+ es_valido: bool", "+ desde_fila(fila): Pedido"]),
    "Analizador": (16.4, 11.6, 5.8, "«abstract»", ["# prep: Preprocesador", "# semilla: int",
                                                    "+ resultados: dict"],
                   ["+ ejecutar(): dict  {abstract}", "+ resumen(): dict"]),
    "AnalisisVentas": (8.0, 5.0, 4.6, "", ["- meses_pronostico: int", "- modelo: LinearRegression"],
                       ["+ ejecutar(): dict"]),
    "SegmentadorClientes": (12.9, 5.0, 4.8, "", ["- fecha_ref: date", "- k: int",
                                                 "- modelo: KMeans", "- pca: PCA"],
                            ["+ elegir_k(x)", "+ ejecutar(): dict"]),
    "PredictorRecompra": (18.0, 5.0, 4.8, "", ["- fecha_corte, fecha_fin", "- modelos: dict"],
                          ["+ construir_dataset()", "+ ejecutar(): dict"]),
}

LINEA = 0.42
cajas = {}


def dibujar_clase(ax, nombre, x, y, ancho, estereotipo, atributos, metodos):
    """(x, y) es la esquina superior izquierda."""
    alto_tit = LINEA * (2 if estereotipo else 1) + 0.2
    alto_at = LINEA * len(atributos) + 0.2
    alto_me = LINEA * len(metodos) + 0.2
    alto = alto_tit + alto_at + alto_me
    abajo = y - alto
    ax.add_patch(Rectangle((x, abajo), ancho, alto, fc="#f6f8fc", ec="#1f2937", lw=1.2))
    ax.add_patch(Rectangle((x, y - alto_tit), ancho, alto_tit, fc="#dbe6fb", ec="#1f2937", lw=1.2))
    ty = y - 0.1 - LINEA / 2
    if estereotipo:
        ax.text(x + ancho / 2, ty, estereotipo, ha="center", va="center", fontsize=8, style="italic")
        ty -= LINEA
    ax.text(x + ancho / 2, ty, nombre, ha="center", va="center", fontsize=10, weight="bold",
            style="italic" if "abstract" in estereotipo else "normal")
    ax.plot([x, x + ancho], [y - alto_tit - alto_at] * 2, color="#1f2937", lw=1)
    for i, t in enumerate(atributos):
        ax.text(x + 0.12, y - alto_tit - 0.1 - LINEA * (i + .5), t, va="center", fontsize=8, family="monospace")
    for i, t in enumerate(metodos):
        ax.text(x + 0.12, y - alto_tit - alto_at - 0.1 - LINEA * (i + .5), t, va="center", fontsize=8,
                family="monospace")
    cajas[nombre] = (x, abajo, ancho, alto)


def punto(nombre, lado):
    x, y, w, h = cajas[nombre]
    return {"arriba": (x + w / 2, y + h), "abajo": (x + w / 2, y),
            "izq": (x, y + h / 2), "der": (x + w, y + h / 2)}[lado]


def flecha(ax, a, lado_a, b, lado_b, tipo, etiqueta=""):
    p1, p2 = punto(a, lado_a), punto(b, lado_b)
    if tipo == "herencia":
        estilo = dict(arrowstyle="-|>,head_length=0.7,head_width=0.45", fc="white", ec="#1f2937", lw=1.2)
    elif tipo in ("composicion", "agregacion"):
        estilo = dict(arrowstyle="-|>,head_length=0.5,head_width=0.3", color="#1f2937", lw=1.2)
    else:  # dependencia
        estilo = dict(arrowstyle="->", color="#555", lw=1, linestyle="--")
    ax.add_patch(FancyArrowPatch(p1, p2, **estilo, mutation_scale=12, shrinkA=0, shrinkB=0))
    if tipo in ("composicion", "agregacion"):  # rombo en el origen (lleno / hueco)
        ax.plot(*p1, marker="D", ms=8, mec="#1f2937",
                mfc="#1f2937" if tipo == "composicion" else "white")
    if etiqueta:
        ax.text((p1[0] + p2[0]) / 2 + .1, (p1[1] + p2[1]) / 2 + .15, etiqueta, fontsize=8, color="#374151")


def main():
    fig, ax = plt.subplots(figsize=(17, 14))
    ax.set_xlim(-0.3, 23.2)
    ax.set_ylim(-1.0, 19.2)
    ax.axis("off")
    for nombre, datos in CLASES.items():
        dibujar_clase(ax, nombre, *datos)

    flecha(ax, "FuenteCSV", "arriba", "FuenteDatos", "abajo", "herencia")
    flecha(ax, "FuenteExcel", "arriba", "FuenteDatos", "abajo", "herencia")
    for hija in ("AnalisisVentas", "SegmentadorClientes", "PredictorRecompra"):
        flecha(ax, hija, "arriba", "Analizador", "abajo", "herencia")
    flecha(ax, "ProyectoAnalisis", "izq", "FuenteDatos", "der", "composicion", "1")
    flecha(ax, "ProyectoAnalisis", "der", "Reporte", "izq", "composicion", "1")
    flecha(ax, "ProyectoAnalisis", "abajo", "Preprocesador", "arriba", "composicion", "1")
    flecha(ax, "Preprocesador", "der", "Analizador", "izq", "dependencia", "usa")
    flecha(ax, "Preprocesador", "izq", "Cliente", "der", "dependencia", "crea")
    flecha(ax, "Cliente", "abajo", "Pedido", "arriba", "agregacion", "1..*")
    flecha(ax, "Reporte", "abajo", "Analizador", "arriba", "dependencia", "grafica")

    ax.set_title("Diagrama de clases — preheated_analisis", fontsize=15, weight="bold")
    ax.text(8.0, 0.4, "Triángulo hueco = herencia · rombo lleno = composición · rombo hueco = agregación · punteada = dependencia (usa)",
            fontsize=9, color="#374151")
    SALIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SALIDA, dpi=150, bbox_inches="tight")
    print(f"Diagrama guardado en {SALIDA}")


if __name__ == "__main__":
    main()
