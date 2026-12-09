"""Los tres análisis del proyecto. Todos heredan de Analizador."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
                             precision_score, r2_score, recall_score, roc_auc_score,
                             silhouette_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .preprocesamiento import Preprocesador


class Analizador(ABC):
    """Base de todos los análisis: reciben un Preprocesador y guardan sus resultados."""

    nombre = "analisis"

    def __init__(self, preprocesador: Preprocesador, semilla: int = 42):
        self.prep = preprocesador
        self.semilla = semilla
        self.resultados: dict = {}
        self.ejecutado = False

    @abstractmethod
    def ejecutar(self) -> dict:
        """Corre el análisis, llena self.resultados y lo devuelve."""

    def resumen(self) -> dict:
        """Solo lo que es serializable a JSON (sin DataFrames ni modelos)."""
        if not self.ejecutado:
            self.ejecutar()
        return {k: v for k, v in self.resultados.items() if not k.startswith("_")}


# ----------------------------------------------------------------------------------------------
class AnalisisVentas(Analizador):
    """Análisis descriptivo y tendencia de ventas mensuales (regresión lineal)."""

    nombre = "ventas"

    def __init__(self, preprocesador: Preprocesador, meses_pronostico: int = 6, semilla: int = 42):
        super().__init__(preprocesador, semilla)
        self.meses_pronostico = meses_pronostico
        self.modelo: LinearRegression | None = None

    @staticmethod
    def _por(df: pd.DataFrame, columna: str, top: int | None = None) -> list[dict]:
        g = (df.groupby(columna).agg(ventas_mxn=("total_mxn", "sum"), pedidos=("id_pedido", "count"))
               .sort_values("ventas_mxn", ascending=False))
        g["participacion_pct"] = (100 * g["ventas_mxn"] / g["ventas_mxn"].sum()).round(1)
        g["ventas_mxn"] = g["ventas_mxn"].round(0)
        if top:
            g = g.head(top)
        return g.reset_index().to_dict("records")

    def ejecutar(self) -> dict:
        v = self.prep.ventas
        serie = self.prep.serie_mensual()
        v = v[v["fecha"].dt.to_period("M") <= serie["mes"].max()]

        # --- descriptivo ---
        r = {
            "periodo": f"{serie['mes'].min()} a {serie['mes'].max()}",
            "meses": len(serie),
            "ventas_totales_mxn": round(float(v["total_mxn"].sum()), 0),
            "pedidos": int(len(v)),
            "clientes_unicos": int(v["id_cliente"].nunique()),
            "ticket_promedio_mxn": round(float(v["total_mxn"].mean()), 0),
            "ticket_mediano_mxn": round(float(v["total_mxn"].median()), 0),
            "por_canal": self._por(v, "canal"),
            "por_categoria": self._por(v[v["categoria"] != "Sin detalle"], "categoria"),
            "por_region": self._por(v[v["region"] != "Sin dato"], "region", top=10),
            "por_condicion": self._por(v[v["condicion"] != "Sin dato"], "condicion"),
        }
        anual = v.groupby(v["fecha"].dt.year)["total_mxn"].sum()
        r["ventas_por_anio"] = {int(a): round(float(m), 0) for a, m in anual.items()}

        # --- regresión lineal: ventas = b0 + b1 * t ---
        t = np.arange(len(serie)).reshape(-1, 1)
        y = serie["ventas_mxn"].to_numpy()
        self.modelo = LinearRegression().fit(t, y)
        ajuste = self.modelo.predict(t)
        futuros = np.arange(len(serie), len(serie) + self.meses_pronostico).reshape(-1, 1)
        meses_fut = pd.period_range(serie["mes"].max() + 1, periods=self.meses_pronostico, freq="M")
        r["regresion"] = {
            "intercepto": round(float(self.modelo.intercept_), 0),
            "pendiente_mxn_por_mes": round(float(self.modelo.coef_[0]), 0),
            "r2": round(float(r2_score(y, ajuste)), 3),
            "mae_mxn": round(float(mean_absolute_error(y, ajuste)), 0),
            "pronostico": [{"mes": str(m), "ventas_mxn": round(float(p), 0)}
                           for m, p in zip(meses_fut, self.modelo.predict(futuros))],
        }
        # índice estacional simple: promedio de cada mes calendario / promedio general
        serie_ix = serie.assign(n_mes=serie["mes"].dt.month)
        estac = serie_ix.groupby("n_mes")["ventas_mxn"].mean() / serie["ventas_mxn"].mean()
        r["indice_estacional"] = {int(k): round(float(x), 2) for k, x in estac.items()}

        r["_serie"] = serie.assign(ajuste=ajuste)
        r["_pronostico"] = pd.DataFrame({"mes": meses_fut, "ventas_mxn": self.modelo.predict(futuros)})
        self.resultados, self.ejecutado = r, True
        return r


# ----------------------------------------------------------------------------------------------
class SegmentadorClientes(Analizador):
    """Aprendizaje NO supervisado: K-Means sobre Recencia, Frecuencia y Monto (RFM) + PCA."""

    nombre = "segmentos"
    VARIABLES = ["recencia_dias", "frecuencia", "monto_total"]

    def __init__(self, preprocesador: Preprocesador, fecha_ref: date, k_min: int = 2,
                 k_max: int = 8, k: int | None = None, semilla: int = 42):
        super().__init__(preprocesador, semilla)
        self.fecha_ref = fecha_ref
        self.k_min, self.k_max, self.k_fijo = k_min, k_max, k
        self.escalador = StandardScaler()
        self.modelo: KMeans | None = None
        self.pca = PCA(n_components=2, random_state=semilla)

    def _matriz(self, rfm: pd.DataFrame) -> np.ndarray:
        # log1p porque frecuencia y monto tienen colas muy largas (pocos clientes compran mucho)
        x = np.log1p(rfm[self.VARIABLES].astype(float).to_numpy())
        return self.escalador.fit_transform(x)

    def elegir_k(self, x: np.ndarray) -> tuple[int, list[dict]]:
        evaluacion = []
        for k in range(self.k_min, self.k_max + 1):
            km = KMeans(n_clusters=k, n_init=10, random_state=self.semilla).fit(x)
            evaluacion.append({"k": k, "inercia": round(float(km.inertia_), 1),
                               "silueta": round(float(silhouette_score(x, km.labels_)), 3)})
        mejor = max(evaluacion, key=lambda e: e["silueta"])["k"]
        return (self.k_fijo or mejor), evaluacion

    @staticmethod
    def _nombrar(perfil: pd.DataFrame) -> dict[int, str]:
        """Pone nombres de negocio a los grupos según su perfil promedio."""
        nombres = {}
        rec_med = perfil["recencia_dias"].median()
        for seg, fila in perfil.iterrows():
            if fila["frecuencia"] >= 2 and fila["recencia_dias"] <= rec_med:
                nombre = "Clientes frecuentes activos"
            elif fila["frecuencia"] >= 2:
                nombre = "Frecuentes en riesgo"
            elif fila["recencia_dias"] <= rec_med:
                nombre = "Nuevos o recientes"
            else:
                nombre = "Ocasionales inactivos"
            nombres[seg] = nombre
        # si dos grupos caen en el mismo nombre, se distinguen por monto
        vistos: dict[str, list[int]] = {}
        for seg, n in nombres.items():
            vistos.setdefault(n, []).append(seg)
        for n, segs in vistos.items():
            if len(segs) > 1:
                orden = perfil.loc[segs, "monto_total"].sort_values(ascending=False).index
                for i, seg in enumerate(orden):
                    nombres[seg] = f"{n} ({'ticket alto' if i == 0 else 'ticket bajo'})" if len(segs) == 2 \
                        else f"{n} ({i + 1})"
        return nombres

    def ejecutar(self) -> dict:
        rfm = self.prep.tabla_rfm(self.fecha_ref, hasta=self.fecha_ref)
        x = self._matriz(rfm)
        k, evaluacion = self.elegir_k(x)
        self.modelo = KMeans(n_clusters=k, n_init=20, random_state=self.semilla).fit(x)
        rfm["segmento"] = self.modelo.labels_

        perfil = rfm.groupby("segmento").agg(
            clientes=("id_cliente", "count"), recencia_dias=("recencia_dias", "median"),
            frecuencia=("frecuencia", "mean"), monto_total=("monto_total", "median"),
            monto_suma=("monto_total", "sum"))
        perfil["pct_clientes"] = (100 * perfil["clientes"] / perfil["clientes"].sum()).round(1)
        perfil["pct_ventas"] = (100 * perfil["monto_suma"] / perfil["monto_suma"].sum()).round(1)
        nombres = self._nombrar(perfil)
        perfil["nombre"] = perfil.index.map(nombres)
        rfm["nombre_segmento"] = rfm["segmento"].map(nombres)

        coords = self.pca.fit_transform(x)
        rfm["pc1"], rfm["pc2"] = coords[:, 0], coords[:, 1]

        self.resultados = {
            "fecha_referencia": str(self.fecha_ref),
            "clientes": int(len(rfm)),
            "k_elegido": int(k),
            "evaluacion_k": evaluacion,
            "silueta_final": round(float(silhouette_score(x, self.modelo.labels_)), 3),
            "pca_varianza_explicada": [round(float(v), 3) for v in self.pca.explained_variance_ratio_],
            "perfil_segmentos": perfil.round(1).reset_index().to_dict("records"),
            "_rfm": rfm,
        }
        self.ejecutado = True
        return self.resultados


# ----------------------------------------------------------------------------------------------
class PredictorRecompra(Analizador):
    """Aprendizaje SUPERVISADO: ¿el cliente volverá a comprar en los próximos meses?

    Se toma una fecha de corte. Las variables se calculan con lo que se sabía ANTES del corte
    y la etiqueta es si compró entre el corte y la fecha fin. Así se evita usar el futuro.
    """

    nombre = "recompra"
    NUMERICAS = ["recencia_dias", "frecuencia", "monto_total", "ticket_promedio", "antiguedad_dias"]
    CATEGORICAS = ["canal_principal", "region_grupo", "categoria_principal"]

    def __init__(self, preprocesador: Preprocesador, fecha_corte: date, fecha_fin: date,
                 proporcion_prueba: float = 0.3, semilla: int = 42):
        super().__init__(preprocesador, semilla)
        if fecha_fin <= fecha_corte:
            raise ValueError("fecha_fin debe ser posterior a fecha_corte")
        self.fecha_corte, self.fecha_fin = fecha_corte, fecha_fin
        self.proporcion_prueba = proporcion_prueba
        self.modelos = {
            "Línea base (clase mayoritaria)": DummyClassifier(strategy="most_frequent"),
            "Regresión logística": make_pipeline(
                StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
            "Bosque aleatorio": RandomForestClassifier(
                n_estimators=400, max_depth=6, min_samples_leaf=5, class_weight="balanced",
                random_state=semilla),
        }

    def construir_dataset(self) -> tuple[pd.DataFrame, pd.Series]:
        antes = self.prep.tabla_rfm(self.fecha_corte, hasta=self.fecha_corte)
        despues = self.prep.clientes(desde=self.fecha_corte, hasta=self.fecha_fin)
        y = antes["id_cliente"].isin(despues.keys()).astype(int).rename("recompra")

        x = antes.copy()
        principales = {"Ciudad de México", "Estado de México", "Jalisco"}
        x["region_grupo"] = np.where(x["region"].isin(principales), x["region"],
                                     np.where(x["region"] == "Sin dato", "Sin dato", "Otros estados"))
        for c in ["frecuencia", "monto_total", "ticket_promedio"]:
            x[c] = np.log1p(x[c])
        x = pd.get_dummies(x[self.NUMERICAS + self.CATEGORICAS], columns=self.CATEGORICAS, dtype=float)
        return x, y

    def ejecutar(self) -> dict:
        x, y = self.construir_dataset()
        x_ent, x_pru, y_ent, y_pru = train_test_split(
            x, y, test_size=self.proporcion_prueba, stratify=y, random_state=self.semilla)

        metricas, matrices, probas = [], {}, {}
        for nombre, modelo in self.modelos.items():
            modelo.fit(x_ent, y_ent)
            pred = modelo.predict(x_pru)
            proba = modelo.predict_proba(x_pru)[:, 1]
            metricas.append({
                "modelo": nombre,
                "exactitud": round(accuracy_score(y_pru, pred), 3),
                "precision": round(precision_score(y_pru, pred, zero_division=0), 3),
                "sensibilidad": round(recall_score(y_pru, pred), 3),
                "f1": round(f1_score(y_pru, pred, zero_division=0), 3),
                "auc_roc": round(roc_auc_score(y_pru, proba), 3),
            })
            matrices[nombre] = confusion_matrix(y_pru, pred).tolist()
            probas[nombre] = proba

        mejor = max((m for m in metricas if "base" not in m["modelo"]), key=lambda m: m["auc_roc"])
        bosque = self.modelos["Bosque aleatorio"]
        importancias = (pd.Series(bosque.feature_importances_, index=x.columns)
                        .sort_values(ascending=False).round(3))
        logit = self.modelos["Regresión logística"][-1]
        coeficientes = pd.Series(logit.coef_[0], index=x.columns).sort_values(key=abs, ascending=False).round(3)

        self.resultados = {
            "fecha_corte": str(self.fecha_corte),
            "fecha_fin": str(self.fecha_fin),
            "clientes": int(len(y)),
            "tasa_recompra_pct": round(100 * float(y.mean()), 1),
            "entrenamiento": int(len(y_ent)),
            "prueba": int(len(y_pru)),
            "metricas": metricas,
            "mejor_modelo": mejor["modelo"],
            "matrices_confusion": matrices,
            "importancia_variables": importancias.head(10).to_dict(),
            "coeficientes_logistica": coeficientes.head(10).to_dict(),
            "_y_prueba": y_pru,
            "_probas": probas,
        }
        self.ejecutado = True
        return self.resultados
