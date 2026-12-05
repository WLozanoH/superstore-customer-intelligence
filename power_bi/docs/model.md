# Modelo semántico

Documentación del modelo de Power BI de `superstore-customer-intelligence`.

## Objetivo

Un modelo en estrella, a grano de línea de pedido, que permita explicar dónde se gana y dónde se pierde dinero, quién concentra el valor y qué evidencia respalda las conclusiones. El informe no usa los CSV pre-agregados: todas las métricas se calculan desde `FactVentas` y sus dimensiones.

## Fuentes

| Tabla | Fuente | Grano | Filas |
|---|---|---|---:|
| `FactVentas` | `data/processed/superstore_clean.csv` | Línea de pedido | 9,993 |
| `DimFecha` | Generada en M | Día | 1,461 |
| `DimProducto` | `data/final/product_dim.csv` | `product_id` | 1,862 |
| `DimCliente` | `customer_dim.csv` + `customer_rfm.csv` + `customer_segments.csv` | `customer_id` | 793 |
| `ModeloDescuentos` | `data/final/modelo_descuentos.csv` | Modelo/término | 2 |
| `EvaluacionKMeans` | `data/final/kmeans_evaluation.csv` | `k` | 7 |
| `ControlPipeline` | `reports/metrics.json` | Última ejecución | 1 |
| `ParametrosModelo` | `reports/metrics.json` + `customer_rfm.csv` | Última ejecución | 1 |
| `_Medidas` | Tabla de medidas | — | — |

## Diagrama

```text
                       DimFecha
                          │
                          │ 1:*  (order_date)
                          ▼
DimProducto ◄── 1:* ── FactVentas ── 1:* ──► DimCliente
   (product_id)          (línea)             (customer_id)

Tablas desconectadas de evidencia y control:
  ModeloDescuentos · EvaluacionKMeans · ControlPipeline · ParametrosModelo
```

## Relaciones

| Desde | Hacia | Cardinalidad | Dirección | Activa |
|---|---|---|---|---:|
| `FactVentas[Fecha de pedido]` | `DimFecha[Date]` | *:1 | Simple | Sí |
| `FactVentas[customer_id]` | `DimCliente[customer_id]` | *:1 | Simple | Sí |
| `FactVentas[product_id]` | `DimProducto[product_id]` | *:1 | Simple | Sí |

Sin relaciones bidireccionales. Las tablas de evidencia no se relacionan: se consultan con medidas que fijan su contexto.

## Decisiones de modelado

### Hecho a grano de línea

`FactVentas` conserva las 9,993 líneas. Los pedidos y clientes se obtienen con `DISTINCTCOUNT`, nunca contando filas. Esto evita duplicar ventas al agregar por producto.

### Dos regiones distintas

- `FactVentas[Región del pedido]`: región donde se realizó el pedido.
- `DimCliente[Región del cliente]`: región principal del cliente, calculada como la moda de sus pedidos.

Se mantienen separadas porque un cliente puede comprar en varias regiones. Mezclarlas produciría márgenes regionales engañosos.

### `product_id` como clave

`DimProducto` tiene 1,862 productos y 44 nombres repetidos. La clave es `product_id`; la columna `Producto` añade el ID solo cuando el nombre está duplicado. Los rankings y el Pareto usan `product_id` para no colapsar productos distintos.

### Cliente enriquecido

`DimCliente` integra:

- atributos descriptivos de `customer_dim.csv`;
- recencia, frecuencia, monetary, beneficio, alto valor y rentabilidad de `customer_rfm.csv`;
- cluster y componentes PCA de `customer_segments.csv`.

`high_monetary` es el cuartil superior de Monetary (P75 = US$ 3,785.28), no un umbral arbitrario. `positive_profit` marca clientes con beneficio acumulado positivo. El cluster es una etiqueta descriptiva, no una predicción.

### Fecha

`DimFecha` cubre 2014-01-01 a 2017-12-31, está marcada como tabla de fechas y tiene `Date` como clave. Se desactiva la fecha automática para evitar jerarquías ocultas duplicadas. `AñoMes` y `NombreMes` tienen columnas de orden.

### Columnas técnicas ocultas

En `FactVentas` se ocultan claves, fechas, atributos redundantes y todos los numéricos (`sales`, `quantity`, `discount`, `profit`). Las métricas solo se exponen mediante medidas. Así se evita sumar columnas crudas por accidente y se fuerza un lenguaje único.

### Tablas desconectadas

- `ModeloDescuentos`: coeficientes, intervalos de confianza, p-valor y R².
- `EvaluacionKMeans`: inercia, silhouette y estabilidad ARI para k=2..8.
- `ControlPipeline`: totales de la última ejecución de Python.
- `ParametrosModelo`: fecha RFM, umbral P75, k, silhouette, ARI y varianza PCA.

`ControlPipeline` y `ParametrosModelo` alimentan las medidas de control y método; no se usan para calcular ventas.

## Medidas

81 medidas en `_Medidas`, organizadas en carpetas de visualización:

| Carpeta | Medidas | Propósito |
|---|---:|---|
| `01 Base` | 13 | Ventas, beneficio, margen, pedidos, clientes, ticket y descuento ponderado. |
| `02 Tiempo` | 11 | YoY, YTD, variación de margen y ventanas móviles. |
| `03 Contribución` | 8 | Participación, ranking, Pareto y productos con pérdida material. |
| `04 Clientes` | 18 | Alto valor, rentabilidad, recencia, frecuencia y monetary. |
| `05 Segmentación` | 8 | Cluster, índice vs media y métricas del modelo. |
| `06 Descuentos` | 12 | Margen con/sin descuento, coeficiente por pp y lectura ejecutiva. |
| `07 Evidencia` | 6 | Reconciliación contra `metrics.json`. |
| `08 UX` | 5 | Colores, texto de KPI, período y narrativa dinámica. |

La librería completa, con expresiones y criterios de uso, está en [`dax-library.md`](dax-library.md).

## Refresco

El parámetro `RutaDatos` apunta a la carpeta `data` del proyecto:

```text
C:\Users\Usuario\Desktop\Projects\superstore-customer-intelligence\data
```

Para refrescar en Power BI Desktop:

1. Abrir `power_bi/SuperStoreCustomer.pbip`.
2. Revisar `Transformar datos` → `RutaDatos` si el proyecto se movió.
3. `Inicio` → `Actualizar`.

El modelo usa modo Import. Los CSV están ignorados por Git; un clon limpio debe ejecutar el pipeline antes de refrescar:

```bash
python -m superstore.pipeline
```

## Validación

La validación reproducible está en [`qa.md`](qa.md) y se ejecuta con:

```bash
python power_bi/scripts/validate_model.py
```

Resultado actual: **52/52 checks OK**. Ventas US$ 2,296,919.49; beneficio US$ 286,409.08; margen 12.4693%; 5,009 pedidos; 793 clientes; 9,993 líneas.

> Nota de precisión: dos productos tienen beneficio de -1.8e-15 y -7.1e-15 (ruido de coma flotante). El informe usa pérdida material (< -US$0.01): 299 productos y US$543,386.62 en ventas. El conteo estricto `< 0` del pipeline es 301 y US$548,418.13.

## Limitaciones

- El modelo es histórico (2014–2017) y no incluye pronóstico.
- El análisis de descuentos es observacional, no causal.
- Los clusters dependen de la ejecución del pipeline y del snapshot RFM al 2017-12-31.
- La ruta de los CSV es local; para publicar en Power BI Service conviene un gateway, un dataset publicado o un dataset de demostración.
