# Borrador del reporte (para pasar a PDF)

> Sigue el orden que pide la tarea. Llena lo marcado con [ ] y pega las gráficas de `resultados/graficas/`.

---

**Nombre(s):** [Tu nombre]
**Asignatura:** Desarrollo de Aplicaciones para Análisis de Datos
**Título del proyecto:** Análisis de ventas, segmentación y predicción de recompra de clientes de un distribuidor de equipo para cocina profesional
**Repositorio:** https://github.com/da4vid864/ProyectoLCD-DAPLCD

---

## 1. Objetivos

**General.** Construir una aplicación en Python, diseñada con programación orientada a objetos, que
analice el historial de pedidos de una empresa de equipo para cocina profesional y genere
información útil para decisiones de ventas.

**Específicos.**
1. Describir la evolución de las ventas (2023–2026) por mes, canal, categoría y región, y estimar su tendencia con regresión lineal.
2. Agrupar a los clientes con aprendizaje no supervisado (K-Means sobre Recencia, Frecuencia y Monto) y visualizar los grupos con PCA.
3. Predecir con aprendizaje supervisado qué clientes volverán a comprar en los siguientes seis meses y comparar modelos.

## 2. Justificación y motivación

La empresa vende equipo de alto valor (ticket mediano ≈ $30,000 MXN) por dos canales: tienda en
línea y chat/showroom. Hasta marzo de 2025 los pedidos vivían solo en la tienda en línea y después
también en el ERP, así que la información estaba separada. Sin un análisis unificado no se sabe qué
clientes concentran la venta, cuáles se están perdiendo ni a quién conviene volver a contactar.

Es un caso real que recorre el flujo de un proyecto de ciencia de datos visto en clase: extracción,
preprocesamiento, exploración, modelado (supervisado y no supervisado) y evaluación. Además, por ser
datos de clientes reales, obligó a anonimizar antes de publicar el código.

## 3. Diagrama de clases

[Pegar `docs/diagrama_clases.png`]

Decisiones de diseño (cambios respecto al diagrama anterior: [describir si aplica]):

- **Abstracción y herencia.** `FuenteDatos` y `Analizador` son clases abstractas (`abc.ABC`). Las
  hijas implementan `leer()` y `ejecutar()`. Para agregar una fuente (p. ej. una base de datos) o un
  análisis nuevo basta con crear otra subclase, sin tocar el resto.
- **Polimorfismo.** `ProyectoAnalisis` recorre los análisis y llama `ejecutar()` y `resumen()` sin
  saber de qué tipo son.
- **Encapsulamiento.** `Cliente` guarda sus pedidos en un atributo privado (`_pedidos`) y solo
  expone los válidos; valida que cada pedido le pertenezca.
- **Composición.** `ProyectoAnalisis` se compone de una fuente, un preprocesador y un reporte.
  **Agregación:** un `Cliente` agrupa pedidos que existen por sí mismos.
- **Inmutabilidad.** `Pedido` es una `dataclass(frozen=True)`.

## 4. Implementación en Python

Paquete `preheated_analisis` (6 módulos, 12 clases) + `main.py` con argumentos de línea de comandos.
Librerías: pandas, NumPy, scikit-learn, matplotlib.

Fragmento sugerido para el PDF (clase `Cliente`, cálculo RFM):

```python
class Cliente:
    def __init__(self, id_cliente: str):
        self.id_cliente = id_cliente
        self._pedidos: list[Pedido] = []

    def agregar_pedido(self, pedido: Pedido) -> None:
        if pedido.id_cliente != self.id_cliente:
            raise ValueError("El pedido no pertenece a este cliente")
        self._pedidos.append(pedido)

    @property
    def pedidos(self) -> list[Pedido]:
        return sorted((p for p in self._pedidos if p.es_valido), key=lambda p: p.fecha)

    def recencia_dias(self, fecha_ref): ...
    def frecuencia(self): return len(self.pedidos)
    def monto_total(self): return sum(p.total_mxn for p in self.pedidos)
```

Fragmento sugerido 2 (polimorfismo en el orquestador):

```python
for nombre in solo or self.ANALISIS_DISPONIBLES:
    a = self._crear(nombre)        # AnalisisVentas | SegmentadorClientes | PredictorRecompra
    a.ejecutar()
    resumen[nombre] = a.resumen()
```

El código completo está en el repositorio; `python main.py` lo corre y `python -m unittest` corre las 11 pruebas.

## 5. Descripción del funcionamiento y resultados

**Datos.** 2,453 pedidos (abr-2023 a nov-2026) de 1,356 clientes, anonimizados. Tras la limpieza
quedan 2,356 ventas válidas (se descartan 97 canceladas, reembolsadas, pendientes o en $0).

**Funcionamiento.** `FuenteCSV` lee y valida el archivo → `Preprocesador` crea los objetos `Pedido`,
filtra las ventas y arma la serie mensual y la tabla RFM → cada `Analizador` corre su modelo →
`Reporte` genera 9 gráficas y el resumen.

### 5.1 Ventas
- Total: **$147.8 M MXN** en 2,353 pedidos; ticket promedio $62,800, mediano $30,700.
- Por año: 2023 (abr–dic) $13.5 M · 2024 $33.6 M · 2025 $49.6 M · 2026 (ene–nov) $51.0 M.
- Canal: chat/showroom 53 % del dinero (1,078 pedidos) vs. tienda en línea 47 % (1,275 pedidos).
- Categoría (pedidos con detalle): cocción 51 %, refrigeración 25 %, preparación 7 %, acero 6 %.
- Condición: nuevo 56 %, seminuevo 40 %, outlet 5 %.
- Regresión: `ventas = 1,266,240 + 97,341·t`, **R² = 0.54**, MAE = $780 mil. Pronóstico dic-2026 ≈ $5.5 M, may-2027 ≈ $6.0 M.
- Índice estacional: noviembre **1.76**, febrero 1.18; enero 0.71 y diciembre 0.69.

[Gráficas 01, 02, 03]

### 5.2 Segmentación (K-Means, k = 4)
Silueta k=2…8: 0.43, 0.41, 0.39, 0.37, 0.35, 0.32, 0.33. Se eligió k = 4 (silueta 0.39) porque
k = 2 solo separa "compran mucho / poco" y con 4 aparecen grupos accionables. PCA explica 84 % de la
varianza con 2 componentes (54 % + 30 %).

| Segmento | Clientes | % clientes | % ventas | Recencia mediana | Pedidos promedio |
|---|---:|---:|---:|---:|---:|
| Frecuentes activos | 175 | 13.3 | 49.6 | 279 días | 5.4 |
| Nuevos o recientes | 176 | 13.3 | 11.4 | 48 días | 1.3 |
| Ocasionales inactivos (ticket alto) | 800 | 60.7 | 38.5 | 645 días | 1.2 |
| Ocasionales inactivos (ticket bajo) | 168 | 12.7 | 0.5 | 627 días | 1.0 |

[Gráficas 04, 05, 06]

### 5.3 Predicción de recompra
1,105 clientes con compras antes del 1-jun-2026; solo **7.3 %** volvió a comprar antes del 1-dic-2026.
Entrenamiento 773 / prueba 332.

| Modelo | Exactitud | Precisión | Sensibilidad | F1 | AUC |
|---|---:|---:|---:|---:|---:|
| Línea base | 0.928 | 0.000 | 0.000 | 0.000 | 0.500 |
| Regresión logística | 0.702 | 0.162 | 0.750 | 0.267 | 0.771 |
| Bosque aleatorio | 0.738 | 0.182 | 0.750 | 0.293 | **0.844** |

Variables más importantes (bosque): recencia 0.34, antigüedad 0.17, monto 0.13, frecuencia 0.10.

[Gráficas 07, 08, 09]

## 6. Discusión e interpretación

- **Crecimiento.** Las ventas casi se cuadruplicaron entre 2023 y 2025; 2026 ya supera a 2025 con un
  mes por cerrar. La tendencia explica la mitad de la variación (R² 0.54): el resto viene de la
  estacionalidad (Buen Fin en noviembre) y de pedidos grandes aislados. Un modelo con estacionalidad
  (p. ej. variables por mes o SARIMA) mejoraría el pronóstico mensual.
- **Canales.** El chat/showroom vende más dinero con menos pedidos: el cliente que compra un equipo
  caro quiere hablar con alguien antes. La tienda en línea atrae más pedidos de menor ticket.
- **Concentración (Pareto).** 13 % de los clientes generan la mitad de la venta. El grupo más grande
  (61 %) compró una vez, con buen ticket, y no regresó en casi dos años: es la mayor oportunidad de
  reactivación.
- **Recompra.** La exactitud engaña: la línea base tiene 92.8 % sin detectar a nadie. Por eso se usan
  AUC y sensibilidad. El bosque aleatorio ordena bien a los clientes (AUC 0.84) y encuentra 3 de cada 4
  que regresan, a costa de muchos falsos positivos (precisión 18 %). Para una campaña de contacto es
  aceptable: contactar a un cliente cuesta poco y perder uno cuesta mucho. Que la recencia sea lo más
  importante confirma la intuición del negocio: quien compró hace poco es quien vuelve.
- **Limitaciones.** Los pedidos de chat no tienen producto; la categoría se dedujo por palabras clave;
  la ventana de 6 meses es corta para equipo que dura años; los segmentos dependen de k.

## 7. Conclusiones

1. Se construyó una aplicación orientada a objetos, probada (11 pruebas) y reproducible con un solo
   comando, que integra el flujo completo: lectura, limpieza, exploración, modelado y reporte.
2. Las ventas crecen ≈ $97 mil MXN por mes con un pico claro en noviembre.
3. K-Means encontró cuatro tipos de cliente; la mitad de la venta depende de 175 clientes frecuentes.
4. El bosque aleatorio supera a la regresión logística y a la línea base para predecir recompra
   (AUC 0.84) y sirve para priorizar a quién contactar.
5. Trabajo futuro: modelo de pronóstico con estacionalidad, recuperar el detalle de producto de los
   pedidos de chat y probar la predicción con una ventana de 12 meses.
