"""Gráficas y resumen de resultados."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo guarda archivos
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
from sklearn.metrics import roc_curve

from .analisis import AnalisisVentas, PredictorRecompra, SegmentadorClientes

AZUL, NARANJA, GRIS = "#2a6fdb", "#e8743b", "#8a8f98"
PALETA = ["#2a6fdb", "#e8743b", "#19a979", "#945ecf", "#d64f6a", "#13a4b4", "#c9a227", "#6c757d"]


def _millones(x, _pos):
    return f"${x / 1e6:,.1f} M"


class Reporte:
    """Guarda las gráficas en PNG y el resumen en JSON y Markdown."""

    def __init__(self, carpeta: str | Path):
        self.carpeta = Path(carpeta)
        self.carpeta_graficas = self.carpeta / "graficas"
        self.carpeta_graficas.mkdir(parents=True, exist_ok=True)
        self.archivos: list[Path] = []
        plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                             "axes.titleweight": "bold", "font.size": 10})

    def _guardar(self, fig, nombre: str) -> Path:
        ruta = self.carpeta_graficas / nombre
        fig.tight_layout()
        fig.savefig(ruta, dpi=150)
        plt.close(fig)
        self.archivos.append(ruta)
        return ruta

    # ---------------- ventas ----------------
    def graficas_ventas(self, a: AnalisisVentas) -> None:
        r = a.resultados
        serie, fut = r["_serie"], r["_pronostico"]
        fig, ax = plt.subplots(figsize=(11, 4.5))
        x = serie["mes"].dt.to_timestamp()
        ax.bar(x, serie["ventas_mxn"], width=20, color=AZUL, alpha=.8, label="Ventas del mes")
        ax.plot(x, serie["ajuste"], color=NARANJA, lw=2, label=f"Tendencia lineal (R² = {r['regresion']['r2']})")
        ax.plot(fut["mes"].dt.to_timestamp(), fut["ventas_mxn"], "--", color=NARANJA, lw=2,
                label="Pronóstico")
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(_millones))
        ax.set_title("Ventas mensuales y tendencia")
        ax.legend(frameon=False)
        self._guardar(fig, "01_ventas_mensuales.png")

        fig, ejes = plt.subplots(1, 2, figsize=(12, 4.5))
        for ax, clave, titulo in ((ejes[0], "por_categoria", "Ventas por categoría (pedidos con detalle)"),
                                  (ejes[1], "por_region", "Top 10 estados por ventas")):
            datos = r[clave][::-1]
            ax.barh([d[clave.split("_")[1]] for d in datos], [d["ventas_mxn"] for d in datos], color=AZUL)
            ax.xaxis.set_major_formatter(mtick.FuncFormatter(_millones))
            ax.set_title(titulo)
        self._guardar(fig, "02_categorias_regiones.png")

        fig, ax = plt.subplots(figsize=(8, 4))
        est = r["indice_estacional"]
        meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        ax.bar([meses[m - 1] for m in est], list(est.values()),
               color=[NARANJA if v >= 1 else GRIS for v in est.values()])
        ax.axhline(1, color="black", lw=.8)
        ax.set_title("Índice estacional (1 = mes promedio)")
        self._guardar(fig, "03_estacionalidad.png")

    # ---------------- segmentación ----------------
    def graficas_segmentos(self, s: SegmentadorClientes) -> None:
        r = s.resultados
        ev = r["evaluacion_k"]
        fig, ax1 = plt.subplots(figsize=(8, 4))
        ks = [e["k"] for e in ev]
        ax1.plot(ks, [e["inercia"] for e in ev], "o-", color=AZUL)
        ax1.set_xlabel("Número de grupos (k)")
        ax1.set_ylabel("Inercia (método del codo)", color=AZUL)
        ax2 = ax1.twinx()
        ax2.plot(ks, [e["silueta"] for e in ev], "s-", color=NARANJA)
        ax2.set_ylabel("Coeficiente de silueta", color=NARANJA)
        ax2.axvline(r["k_elegido"], ls=":", color=GRIS)
        ax1.set_title("Selección de k para K-Means")
        self._guardar(fig, "04_eleccion_k.png")

        rfm = r["_rfm"]
        fig, ax = plt.subplots(figsize=(8.5, 6))
        for i, (nombre, g) in enumerate(rfm.groupby("nombre_segmento")):
            ax.scatter(g["pc1"], g["pc2"], s=14, alpha=.6, color=PALETA[i % len(PALETA)],
                       label=f"{nombre} ({len(g)})")
        v = r["pca_varianza_explicada"]
        ax.set_xlabel(f"Componente principal 1 ({v[0]:.0%})")
        ax.set_ylabel(f"Componente principal 2 ({v[1]:.0%})")
        ax.set_title("Segmentos de clientes proyectados con PCA")
        ax.legend(frameon=False, fontsize=8, loc="best")
        self._guardar(fig, "05_segmentos_pca.png")

        perfil = r["perfil_segmentos"]
        fig, ax = plt.subplots(figsize=(10, 4))
        nombres = [p["nombre"] for p in perfil]
        xx = np.arange(len(perfil))
        ax.bar(xx - .2, [p["pct_clientes"] for p in perfil], .4, color=GRIS, label="% de clientes")
        ax.bar(xx + .2, [p["pct_ventas"] for p in perfil], .4, color=AZUL, label="% de las ventas")
        ax.set_xticks(xx, nombres, rotation=12, ha="right", fontsize=8)
        ax.set_title("Peso de cada segmento: clientes vs. ventas")
        ax.legend(frameon=False)
        self._guardar(fig, "06_peso_segmentos.png")

    # ---------------- recompra ----------------
    def graficas_recompra(self, p: PredictorRecompra) -> None:
        r = p.resultados
        y = r["_y_prueba"]
        fig, ax = plt.subplots(figsize=(6, 5))
        for i, (nombre, proba) in enumerate(r["_probas"].items()):
            fpr, tpr, _ = roc_curve(y, proba)
            auc = next(m["auc_roc"] for m in r["metricas"] if m["modelo"] == nombre)
            ax.plot(fpr, tpr, color=[GRIS, AZUL, NARANJA][i], label=f"{nombre} (AUC {auc})")
        ax.plot([0, 1], [0, 1], ":", color="black", lw=.7)
        ax.set_xlabel("Falsos positivos")
        ax.set_ylabel("Verdaderos positivos")
        ax.set_title("Curva ROC — predicción de recompra")
        ax.legend(frameon=False, fontsize=8)
        self._guardar(fig, "07_curva_roc.png")

        fig, ax = plt.subplots(figsize=(4.8, 4.2))
        m = np.array(r["matrices_confusion"][r["mejor_modelo"]])
        ax.imshow(m, cmap="Blues")
        for (i, j), val in np.ndenumerate(m):
            ax.text(j, i, val, ha="center", va="center", color="white" if val > m.max() / 2 else "black")
        ax.set_xticks([0, 1], ["No recompra", "Recompra"])
        ax.set_yticks([0, 1], ["No recompra", "Recompra"])
        ax.set_xlabel("Predicción")
        ax.set_ylabel("Real")
        ax.set_title(f"Matriz de confusión\n{r['mejor_modelo']}")
        self._guardar(fig, "08_matriz_confusion.png")

        imp = r["importancia_variables"]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.barh(list(imp)[::-1], list(imp.values())[::-1], color=AZUL)
        ax.set_title("Importancia de variables (bosque aleatorio)")
        self._guardar(fig, "09_importancia_variables.png")

    # ---------------- resumen ----------------
    def guardar_resumen(self, resumen: dict) -> tuple[Path, Path]:
        ruta_json = self.carpeta / "resumen.json"
        ruta_json.write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        ruta_md = self.carpeta / "resumen.md"
        ruta_md.write_text(self.a_markdown(resumen), encoding="utf-8")
        return ruta_json, ruta_md

    @staticmethod
    def a_markdown(res: dict) -> str:
        v, s, p = res.get("ventas"), res.get("segmentos"), res.get("recompra")
        l = ["# Resultados del análisis\n"]
        if v:
            rg = v["regresion"]
            l += ["## 1. Ventas\n",
                  f"- Periodo: {v['periodo']} ({v['meses']} meses)",
                  f"- Ventas totales: ${v['ventas_totales_mxn']:,.0f} MXN en {v['pedidos']:,} pedidos "
                  f"de {v['clientes_unicos']:,} clientes",
                  f"- Ticket promedio: ${v['ticket_promedio_mxn']:,.0f} · mediano: ${v['ticket_mediano_mxn']:,.0f}",
                  f"- Tendencia: ventas = {rg['intercepto']:,.0f} + {rg['pendiente_mxn_por_mes']:,.0f}·t "
                  f"(R² = {rg['r2']}, MAE = ${rg['mae_mxn']:,.0f})", "",
                  "| Canal | Ventas MXN | Pedidos | % |", "|---|---:|---:|---:|"]
            l += [f"| {c['canal']} | {c['ventas_mxn']:,.0f} | {c['pedidos']} | {c['participacion_pct']} |"
                  for c in v["por_canal"]]
            l += ["", "Pronóstico:", ""] + [f"- {x['mes']}: ${x['ventas_mxn']:,.0f}" for x in rg["pronostico"]]
            l.append("")
        if s:
            l += ["## 2. Segmentación (K-Means)\n",
                  f"- {s['clientes']:,} clientes, k = {s['k_elegido']}, silueta = {s['silueta_final']}",
                  f"- Varianza explicada por PCA: {s['pca_varianza_explicada']}", "",
                  "| Segmento | Clientes | % clientes | % ventas | Recencia mediana (días) | Frecuencia media | Monto mediano |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
            l += [f"| {x['nombre']} | {x['clientes']} | {x['pct_clientes']} | {x['pct_ventas']} | "
                  f"{x['recencia_dias']:.0f} | {x['frecuencia']:.2f} | {x['monto_total']:,.0f} |"
                  for x in s["perfil_segmentos"]]
            l.append("")
        if p:
            l += ["## 3. Predicción de recompra\n",
                  f"- Corte {p['fecha_corte']} → ventana hasta {p['fecha_fin']}",
                  f"- {p['clientes']:,} clientes; recompraron {p['tasa_recompra_pct']} %",
                  f"- Mejor modelo: **{p['mejor_modelo']}**", "",
                  "| Modelo | Exactitud | Precisión | Sensibilidad | F1 | AUC |", "|---|---:|---:|---:|---:|---:|"]
            l += [f"| {m['modelo']} | {m['exactitud']} | {m['precision']} | {m['sensibilidad']} | {m['f1']} | "
                  f"{m['auc_roc']} |" for m in p["metricas"]]
            l += ["", "Variables más importantes:", ""] + \
                 [f"- {k}: {val}" for k, val in p["importancia_variables"].items()]
        return "\n".join(l) + "\n"
