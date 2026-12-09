"""Punto de entrada: python main.py  (python main.py --help para opciones)."""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from preheated_analisis import ProyectoAnalisis

RAIZ = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Análisis de ventas, segmentación y recompra de clientes.")
    ap.add_argument("--datos", default=RAIZ / "datos" / "pedidos_anonimizados.csv", type=Path,
                    help="CSV o Excel de pedidos (default: datos/pedidos_anonimizados.csv)")
    ap.add_argument("--salida", default=RAIZ / "resultados", type=Path, help="Carpeta de resultados")
    ap.add_argument("--corte", default="2026-06-01", type=date.fromisoformat,
                    help="Fecha de corte para la predicción de recompra (AAAA-MM-DD)")
    ap.add_argument("--fin", default="2026-12-01", type=date.fromisoformat,
                    help="Fin de la ventana de observación (AAAA-MM-DD)")
    ap.add_argument("--meses", default=6, type=int, help="Meses a pronosticar")
    ap.add_argument("--k", default=4, type=int,
                    help="Grupos de K-Means; 0 = elegir automáticamente por silueta (default 4)")
    ap.add_argument("--solo", nargs="+", choices=ProyectoAnalisis.ANALISIS_DISPONIBLES,
                    help="Correr solo algunos análisis")
    args = ap.parse_args(argv)

    proyecto = ProyectoAnalisis(args.datos, args.salida, args.corte, args.fin, args.meses,
                                k=args.k or None)
    resumen = proyecto.ejecutar(args.solo)

    d = resumen["datos"]
    print(f"Datos: {d['filas_originales']} filas, {d['pedidos_validos']} ventas válidas, "
          f"{d['pedidos_descartados']} descartadas (canceladas, reembolsadas, pendientes o en $0)\n")
    if "ventas" in resumen:
        v = resumen["ventas"]
        print(f"[Ventas] {v['periodo']}: ${v['ventas_totales_mxn']:,.0f} MXN, {v['pedidos']} pedidos, "
              f"R² tendencia = {v['regresion']['r2']}")
    if "segmentos" in resumen:
        s = resumen["segmentos"]
        print(f"[Segmentos] k = {s['k_elegido']} (silueta {s['silueta_final']})")
        for x in s["perfil_segmentos"]:
            print(f"   - {x['nombre']}: {x['clientes']} clientes, {x['pct_ventas']} % de las ventas")
    if "recompra" in resumen:
        r = resumen["recompra"]
        print(f"[Recompra] {r['clientes']} clientes, tasa {r['tasa_recompra_pct']} %, mejor: {r['mejor_modelo']}")
        for m in r["metricas"]:
            print(f"   - {m['modelo']}: AUC {m['auc_roc']}, F1 {m['f1']}, exactitud {m['exactitud']}")
    print(f"\nResultados en: {args.salida.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
