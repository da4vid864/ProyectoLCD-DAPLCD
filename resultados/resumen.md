# Resultados del análisis

## 1. Ventas

- Periodo: 2023-04 a 2026-11 (44 meses)
- Ventas totales: $147,799,364 MXN en 2,353 pedidos de 1,319 clientes
- Ticket promedio: $62,813 · mediano: $30,700
- Tendencia: ventas = 1,266,240 + 97,341·t (R² = 0.543, MAE = $779,901)

| Canal | Ventas MXN | Pedidos | % |
|---|---:|---:|---:|
| Chat / showroom | 78,264,696 | 1078 | 53.0 |
| Tienda en línea | 69,534,668 | 1275 | 47.0 |

Pronóstico:

- 2026-12: $5,549,255
- 2027-01: $5,646,596
- 2027-02: $5,743,937
- 2027-03: $5,841,278
- 2027-04: $5,938,620
- 2027-05: $6,035,961

## 2. Segmentación (K-Means)

- 1,319 clientes, k = 4, silueta = 0.387
- Varianza explicada por PCA: [0.535, 0.305]

| Segmento | Clientes | % clientes | % ventas | Recencia mediana (días) | Frecuencia media | Monto mediano |
|---|---:|---:|---:|---:|---:|---:|
| Ocasionales inactivos (ticket alto) | 800 | 60.7 | 38.5 | 644 | 1.20 | 40,797 |
| Clientes frecuentes activos | 175 | 13.3 | 49.6 | 279 | 5.40 | 256,338 |
| Ocasionales inactivos (ticket bajo) | 168 | 12.7 | 0.5 | 626 | 1.00 | 3,529 |
| Nuevos o recientes | 176 | 13.3 | 11.4 | 48 | 1.30 | 49,587 |

## 3. Predicción de recompra

- Corte 2026-06-01 → ventana hasta 2026-12-01
- 1,105 clientes; recompraron 7.3 %
- Mejor modelo: **Bosque aleatorio**

| Modelo | Exactitud | Precisión | Sensibilidad | F1 | AUC |
|---|---:|---:|---:|---:|---:|
| Línea base (clase mayoritaria) | 0.928 | 0.0 | 0.0 | 0.0 | 0.5 |
| Regresión logística | 0.702 | 0.162 | 0.75 | 0.267 | 0.771 |
| Bosque aleatorio | 0.738 | 0.182 | 0.75 | 0.293 | 0.844 |

Variables más importantes:

- recencia_dias: 0.343
- antiguedad_dias: 0.173
- monto_total: 0.13
- frecuencia: 0.095
- ticket_promedio: 0.091
- canal_principal_Chat / showroom: 0.034
- canal_principal_Tienda en línea: 0.034
- categoria_principal_Sin dato: 0.019
- categoria_principal_Refrigeración: 0.017
- region_grupo_Sin dato: 0.012
