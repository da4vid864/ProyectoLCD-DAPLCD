# Análisis de ventas y clientes — equipo para cocina profesional

Proyecto de la materia **Desarrollo de Aplicaciones para Análisis de Datos**.
Analiza 3 años y medio de pedidos reales (abril 2023 – noviembre 2026) de un distribuidor
mexicano de equipo para cocina profesional (hornos, refrigeración, acero inoxidable, etc.)
que vende por **tienda en línea** y por **chat / showroom**.

El código está escrito con **programación orientada a objetos** y responde tres preguntas:

| # | Pregunta | Técnica | Clase |
|---|---|---|---|
| 1 | ¿Cómo evolucionan las ventas y qué se espera los próximos meses? | Estadística descriptiva + **regresión lineal** | `AnalisisVentas` |
| 2 | ¿Qué tipos de clientes hay? | **K-Means** (no supervisado) sobre RFM + **PCA** | `SegmentadorClientes` |
| 3 | ¿Qué clientes volverán a comprar? | **Regresión logística** y **bosque aleatorio** (supervisado) | `PredictorRecompra` |

> **Privacidad.** Los datos están anonimizados: no hay nombres, correos, teléfonos, direcciones ni
> RFC. Los clientes y vendedores se identifican con seudónimos (`C0001`, `V01`) y la ubicación
> solo llega a nivel estado. Ver [Datos](#datos).

---

## Instalación

Requiere **Python 3.10 o más reciente**.

```bash
git clone <URL-de-este-repositorio>
cd proyecto-analisis-ventas-preheated
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

Correr todo (tarda unos 10 segundos):

```bash
python main.py
```

Salida en consola (resumen) y archivos en `resultados/`:

- `resultados/resumen.md` — tablas con todos los resultados
- `resultados/resumen.json` — los mismos resultados en formato de máquina
- `resultados/graficas/*.png` — 9 gráficas

Opciones:

| Opción | Para qué | Default |
|---|---|---|
| `--datos RUTA` | CSV o Excel de pedidos con las columnas de abajo | `datos/pedidos_anonimizados.csv` |
| `--salida CARPETA` | Dónde guardar resultados | `resultados` |
| `--solo ventas segmentos recompra` | Correr solo algunos análisis | los tres |
| `--k N` | Número de segmentos de K-Means (`0` = automático por silueta) | `4` |
| `--corte AAAA-MM-DD` | Fecha de corte para predecir recompra | `2026-06-01` |
| `--fin AAAA-MM-DD` | Fin de la ventana de recompra | `2026-12-01` |
| `--meses N` | Meses a pronosticar | `6` |

Ejemplos:

```bash
python main.py --solo segmentos --k 0
python main.py --corte 2026-03-01 --salida resultados_marzo
```

Uso como biblioteca:

```python
from datetime import date
from preheated_analisis import FuenteCSV, Preprocesador, SegmentadorClientes

prep = Preprocesador(FuenteCSV("datos/pedidos_anonimizados.csv").cargar()).limpiar()
seg = SegmentadorClientes(prep, fecha_ref=date(2026, 12, 1), k=4)
print(seg.ejecutar()["perfil_segmentos"])

clientes = prep.clientes()          # dict[str, Cliente]
print(clientes["C0001"].a_rfm(date(2026, 12, 1)))
```

### Pruebas

```bash
python -m unittest -v
```

11 pruebas: modelo de dominio, limpieza, los tres análisis con datos sintéticos, validación de
archivos y una corrida completa con los datos reales.

---

## Datos

`datos/pedidos_anonimizados.csv` — 2,453 pedidos, 1,356 clientes. Una fila por pedido:

| Columna | Descripción |
|---|---|
| `id_pedido` | Consecutivo `P00001`… ordenado por fecha |
| `id_cliente` | Seudónimo del cliente (`C0001`…). Une compras de la misma persona en ambos canales |
| `fecha` | Fecha del pedido (AAAA-MM-DD) |
| `canal` | `Tienda en línea` o `Chat / showroom` |
| `estado` | `pagado`, `confirmado`, `cancelado`, `reembolsado`, `pendiente` |
| `total_mxn` | Total del pedido en pesos |
| `region` | Estado de la República (`Sin dato` si no se registró) |
| `categoria` | Categoría del producto principal (`Sin detalle` en pedidos de chat/showroom) |
| `condicion` | `Nuevo`, `Seminuevo`, `Outlet` o `Sin dato` |
| `n_articulos` | Piezas en el pedido (vacío si no hay detalle) |
| `vendedor` | Seudónimo del vendedor (`V01`…) o `Tienda en línea` |

Solo cuentan como venta los pedidos `pagado` o `confirmado` con monto mayor a cero (2,356).

El CSV se generó con `herramientas/anonimizar.py` a partir de un Excel interno que **no** está
en el repositorio (ver `.gitignore`).

---

## Cómo funciona

### Diagrama de clases

![Diagrama de clases](docs/diagrama_clases.png)

(Se regenera con `python herramientas/dibujar_uml.py`.)

```mermaid
classDiagram
    class FuenteDatos {
        <<abstract>>
        #ruta: Path
        +leer() DataFrame*
        +validar(df) DataFrame
        +cargar() DataFrame
    }
    FuenteDatos <|-- FuenteCSV
    FuenteDatos <|-- FuenteExcel
    class Pedido {
        <<dataclass>>
        +id_pedido, id_cliente, fecha, canal, estado
        +total_mxn, region, categoria, condicion
        +es_valido() bool
        +desde_fila(fila)$ Pedido
    }
    class Cliente {
        +id_cliente
        -_pedidos: list~Pedido~
        +agregar_pedido(p)
        +frecuencia() int
        +monto_total() float
        +recencia_dias(fecha) int
        +a_rfm(fecha) dict
    }
    Cliente o-- "1..*" Pedido
    class Preprocesador {
        +limpiar() Preprocesador
        +ventas DataFrame
        +clientes(desde, hasta) dict
        +serie_mensual() DataFrame
        +tabla_rfm(fecha) DataFrame
    }
    Preprocesador ..> Cliente : crea
    class Analizador {
        <<abstract>>
        #prep: Preprocesador
        +resultados: dict
        +ejecutar() dict*
        +resumen() dict
    }
    Analizador <|-- AnalisisVentas
    Analizador <|-- SegmentadorClientes
    Analizador <|-- PredictorRecompra
    Analizador ..> Preprocesador : usa
    class ProyectoAnalisis {
        +preparar()
        +ejecutar(solo) dict
    }
    ProyectoAnalisis *-- FuenteDatos
    ProyectoAnalisis *-- Preprocesador
    ProyectoAnalisis *-- Reporte
    Reporte ..> Analizador : grafica
```

### Flujo

```
CSV ──FuenteCSV.cargar()──► DataFrame validado
        │
        ▼
Preprocesador.limpiar()  → objetos Pedido, filtra ventas válidas, bitácora de limpieza
        │
        ├─► serie_mensual()  ──► AnalisisVentas       → descriptivos, regresión, pronóstico
        ├─► tabla_rfm()      ──► SegmentadorClientes  → K-Means + PCA
        └─► clientes(antes/después del corte) ──► PredictorRecompra → 3 modelos + métricas
                                                  │
                                         Reporte ◄┘  → 9 PNG + resumen.json + resumen.md
```

### Módulos

| Archivo | Contenido |
|---|---|
| `preheated_analisis/fuentes.py` | `FuenteDatos` (abstracta), `FuenteCSV`, `FuenteExcel`: lectura y validación de columnas |
| `preheated_analisis/modelos.py` | `Pedido` (dataclass inmutable) y `Cliente` (calcula recencia, frecuencia y monto) |
| `preheated_analisis/preprocesamiento.py` | `Preprocesador`: limpieza, serie mensual, tabla RFM |
| `preheated_analisis/analisis.py` | `Analizador` (abstracta) y los tres análisis |
| `preheated_analisis/reporte.py` | `Reporte`: gráficas con matplotlib y resumen |
| `preheated_analisis/proyecto.py` | `ProyectoAnalisis`: orquesta todo |
| `main.py` | Interfaz de línea de comandos |
| `herramientas/anonimizar.py` | Genera el CSV público desde el Excel privado |
| `herramientas/dibujar_uml.py` | Dibuja el diagrama de clases |

### Detalles de los métodos

**1. Ventas.** Se agregan las ventas por mes (solo meses completos) y se ajusta
`ventas = β₀ + β₁·t` con `LinearRegression`, donde `t` es el número de mes. Se reporta R², error
absoluto medio y el pronóstico. Además se calcula un índice estacional: promedio de cada mes del
calendario ÷ promedio general.

**2. Segmentación.** Para cada cliente se calcula **R**ecencia (días desde su última compra),
**F**recuencia (número de pedidos) y **M**onto total. Como F y M tienen colas largas se aplica
`log(1+x)` y luego `StandardScaler`. Se prueban k = 2…8 con el método del codo (inercia) y el
coeficiente de silueta; por defecto se usa k = 4 porque da grupos accionables con una silueta
cercana a la máxima. **PCA** proyecta las 3 variables a 2 dimensiones para graficar.

**3. Recompra.** Para no "ver el futuro", las variables se calculan solo con pedidos anteriores a
la fecha de corte (1-jun-2026) y la etiqueta es 1 si el cliente compró entre el corte y el
1-dic-2026. Variables: recencia, frecuencia, monto, ticket promedio, antigüedad, canal, región y
categoría principal. División 70/30 estratificada. Como solo ~7 % recompra, los modelos usan
`class_weight="balanced"` y se comparan contra una línea base que siempre predice "no recompra".
Se reportan exactitud, precisión, sensibilidad, F1 y AUC-ROC.

---

## Resultados principales

Ver `resultados/resumen.md` para todas las tablas.

- **$147.8 M MXN** en 2,353 pedidos válidos (abr-2023 a nov-2026); ticket mediano ≈ $30 mil.
- La tendencia crece ≈ **$97 mil MXN por mes** (R² = 0.54). Noviembre vende 1.76× un mes promedio
  (Buen Fin); enero y diciembre son los más bajos.
- Chat / showroom: 53 % del dinero con menos pedidos que la tienda en línea (ticket más alto).
- **Cocción** (51 %) y **refrigeración** (25 %) concentran tres cuartas partes de la venta con detalle;
  los seminuevos son casi 40 %.
- **13 % de los clientes** (frecuentes activos) generan **50 % de las ventas**.
- El bosque aleatorio identifica recompra con **AUC 0.84** y detecta 3 de cada 4 clientes que sí
  regresan (sensibilidad 0.75); la recencia es la variable más importante.

## Limitaciones

- Los pedidos de chat/showroom no tienen detalle de producto (`Sin detalle`).
- La regresión lineal no modela estacionalidad: sirve como tendencia, no como pronóstico mensual fino.
- La predicción de recompra tiene precisión baja (~18 %): sirve para priorizar a quién contactar,
  no como predicción segura.

## Estructura

```
proyecto-analisis-ventas-preheated/
├── main.py
├── requirements.txt
├── preheated_analisis/      # paquete con las clases
├── datos/                   # CSV anonimizado
├── docs/                    # diagrama de clases
├── herramientas/            # anonimizar.py, dibujar_uml.py
├── resultados/              # se genera al correr main.py
└── tests/
```
