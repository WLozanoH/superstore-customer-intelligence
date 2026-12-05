# Librería DAX

Medidas del modelo `_Medidas`, agrupadas por carpeta de visualización.

- **Total:** 81 medidas
- **Carpetas:** 8
- **Fuente:** `power_bi/SuperStoreCustomer.SemanticModel/definition/tables/_Medidas.tmdl`

## Índice

- [01 Base](#01-base) — 13 medidas
- [02 Tiempo](#02-tiempo) — 11 medidas
- [03 Contribución](#03-contribucion) — 8 medidas
- [04 Clientes](#04-clientes) — 18 medidas
- [05 Segmentación](#05-segmentacion) — 8 medidas
- [06 Descuentos](#06-descuentos) — 12 medidas
- [07 Evidencia](#07-evidencia) — 6 medidas
- [08 UX](#08-ux) — 5 medidas

## 01 Base

### Ventas

Suma de ventas netas a grano de línea.

Formato: `US$ #,##0`

```dax
SUM ( FactVentas[sales] )
```

### Beneficio

Suma de beneficio. Puede ser negativo.

Formato: `US$ #,##0`

```dax
SUM ( FactVentas[profit] )
```

### Margen %

Beneficio agregado dividido entre ventas agregadas. Nunca promedio de márgenes por fila.

Formato: `0.0%`

```dax
DIVIDE ( [Beneficio], [Ventas] )
```

### Pedidos

Pedidos distintos. Las líneas de un pedido cuentan una vez.

Formato: `#,##0`

```dax
DISTINCTCOUNT ( FactVentas[order_id] )
```

### Clientes

Clientes distintos con compras en el contexto.

Formato: `#,##0`

```dax
DISTINCTCOUNT ( FactVentas[customer_id] )
```

### Unidades

Unidades vendidas.

Formato: `#,##0`

```dax
SUM ( FactVentas[quantity] )
```

### Líneas

Líneas de pedido en el contexto.

Formato: `#,##0`

```dax
COUNTROWS ( FactVentas )
```

### Ticket medio

Ventas divididas entre pedidos distintos.

Formato: `US$ #,##0.00`

```dax
DIVIDE ( [Ventas], [Pedidos] )
```

### Ventas por cliente

Ventas divididas entre clientes distintos.

Formato: `US$ #,##0`

```dax
DIVIDE ( [Ventas], [Clientes] )
```

### Beneficio por pedido

Beneficio dividido entre pedidos distintos.

Formato: `US$ #,##0.00`

```dax
DIVIDE ( [Beneficio], [Pedidos] )
```

### Precio medio unitario

Ventas divididas entre unidades.

Formato: `US$ #,##0.00`

```dax
DIVIDE ( [Ventas], [Unidades] )
```

### Descuento medio ponderado

Descuento medio ponderado por ventas. No es el promedio simple por línea.

Formato: `0.0%`

```dax
DIVIDE ( SUMX ( FactVentas, FactVentas[sales] * FactVentas[discount] ), [Ventas] )
```

### Líneas por pedido

Líneas medias por pedido.

Formato: `0.00`

```dax
DIVIDE ( [Líneas], [Pedidos] )
```


## 02 Tiempo

### Ventas PY

Ventas del mismo período del año anterior.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], SAMEPERIODLASTYEAR ( DimFecha[Date] ) )
```

### Beneficio PY

Beneficio del mismo período del año anterior.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Beneficio], SAMEPERIODLASTYEAR ( DimFecha[Date] ) )
```

### Var Ventas YoY

Variación absoluta de ventas contra el año anterior.

Formato: `US$ #,##0`

```dax
[Ventas] - [Ventas PY]
```

### Var Ventas YoY %

Variación porcentual de ventas contra el año anterior.

Formato: `0.0%`

```dax
DIVIDE ( [Var Ventas YoY], [Ventas PY] )
```

### Margen % PY

Margen agregado del año anterior.

Formato: `0.0%`

```dax
DIVIDE ( [Beneficio PY], [Ventas PY] )
```

### Var Margen pp

Variación de margen en puntos porcentuales. Se muestra como porcentaje; el título debe indicar pp.

Formato: `0.0%`

```dax
[Margen %] - [Margen % PY]
```

### Ventas YTD

Ventas acumuladas del año a la fecha.

Formato: `US$ #,##0`

```dax
TOTALYTD ( [Ventas], DimFecha[Date] )
```

### Beneficio YTD

Beneficio acumulado del año a la fecha.

Formato: `US$ #,##0`

```dax
TOTALYTD ( [Beneficio], DimFecha[Date] )
```

### Ventas 3M

Ventas móviles de 3 meses.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], DATESINPERIOD ( DimFecha[Date], MAX ( DimFecha[Date] ), -3, MONTH ) )
```

### Ventas 12M

Ventas móviles de 12 meses.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], DATESINPERIOD ( DimFecha[Date], MAX ( DimFecha[Date] ), -12, MONTH ) )
```

### Margen YTD

Margen agregado acumulado del año.

Formato: `0.0%`

```dax
DIVIDE ( [Beneficio YTD], [Ventas YTD] )
```


## 03 Contribución

### % Ventas del total

Participación de la selección actual sobre el total visible, respetando slicers.

Formato: `0.0%`

```dax
DIVIDE ( [Ventas], CALCULATE ( [Ventas], ALLSELECTED () ) )
```

### Ranking Producto

Ranking de producto por beneficio. Usa product_id porque hay nombres repetidos.

Formato: `#,##0`

```dax
RANKX ( ALLSELECTED ( DimProducto[product_id] ), [Beneficio], , DESC, DENSE )
```

### Ventas acumuladas

Ventas acumuladas descendentes para el Pareto de productos.

Formato: `US$ #,##0`

```dax
VAR Actual = [Ventas]
RETURN
    SUMX ( FILTER ( ALLSELECTED ( DimProducto[product_id] ), [Ventas] >= Actual ), [Ventas] )
```

### % Acumulado

Porcentaje acumulado de ventas para el Pareto de productos.

Formato: `0.0%`

```dax
DIVIDE ( [Ventas acumuladas], CALCULATE ( [Ventas], ALLSELECTED ( DimProducto[product_id] ) ) )
```

### Ranking Cliente

Ranking de cliente por ventas para el Pareto de clientes.

Formato: `#,##0`

```dax
RANKX ( ALLSELECTED ( DimCliente[customer_id] ), [Ventas], , DESC, DENSE )
```

### Productos con beneficio negativo

Productos con pérdida material (más de US$ 0.01). Excluye dos productos con ruido de coma flotante (~ -1e-15).

Formato: `#,##0`

```dax
COUNTROWS ( FILTER ( VALUES ( DimProducto[product_id] ), [Beneficio] < -0.01 ) )
```

### Ventas productos con beneficio negativo

Ventas de productos con pérdida material (más de US$ 0.01).

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], FILTER ( VALUES ( DimProducto[product_id] ), [Beneficio] < -0.01 ) )
```

### Beneficio productos con beneficio negativo

Beneficio de productos con pérdida material (más de US$ 0.01).

Formato: `US$ #,##0`

```dax
CALCULATE ( [Beneficio], FILTER ( VALUES ( DimProducto[product_id] ), [Beneficio] < -0.01 ) )
```


## 04 Clientes

### Clientes alto valor

Clientes en el cuartil superior de Monetary.

Formato: `#,##0`

```dax
CALCULATE ( [Clientes], KEEPFILTERS ( DimCliente[high_monetary] = TRUE () ) )
```

### % Clientes alto valor

Participación de los clientes de alto valor sobre el total visible.

Formato: `0.0%`

```dax
DIVIDE ( [Clientes alto valor], CALCULATE ( [Clientes], ALLSELECTED () ) )
```

### Ventas alto valor

Ventas atribuidas a clientes de alto valor.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], KEEPFILTERS ( DimCliente[high_monetary] = TRUE () ) )
```

### % Ventas alto valor

Participación de los clientes de alto valor en las ventas del total visible.

Formato: `0.0%`

```dax
DIVIDE ( [Ventas alto valor], CALCULATE ( [Ventas], ALLSELECTED () ) )
```

### Beneficio alto valor

Beneficio atribuido a clientes de alto valor.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Beneficio], KEEPFILTERS ( DimCliente[high_monetary] = TRUE () ) )
```

### % Beneficio alto valor

Participación de los clientes de alto valor en el beneficio del total visible.

Formato: `0.0%`

```dax
DIVIDE ( [Beneficio alto valor], CALCULATE ( [Beneficio], ALLSELECTED () ) )
```

### Clientes con beneficio negativo

Clientes cuyo beneficio acumulado en el contexto es negativo.

Formato: `#,##0`

```dax
CALCULATE ( [Clientes], FILTER ( VALUES ( DimCliente[customer_id] ), [Beneficio] < 0 ) )
```

### % Clientes con beneficio negativo

Participación de clientes con beneficio negativo.

Formato: `0.0%`

```dax
DIVIDE ( [Clientes con beneficio negativo], [Clientes] )
```

### Clientes rentables

Clientes con beneficio acumulado positivo.

Formato: `#,##0`

```dax
CALCULATE ( [Clientes], FILTER ( VALUES ( DimCliente[customer_id] ), [Beneficio] > 0 ) )
```

### % Clientes rentables

Participación de clientes rentables.

Formato: `0.0%`

```dax
DIVIDE ( [Clientes rentables], [Clientes] )
```

### Recencia media

Recencia media en días. Snapshot RFM al 2017-12-31.

Formato: `0.0`

```dax
AVERAGE ( DimCliente[Recencia] )
```

### Frecuencia media

Pedidos medios por cliente en el período.

Formato: `0.00`

```dax
AVERAGEX ( VALUES ( FactVentas[customer_id] ), [Pedidos] )
```

### Monetary medio

Ventas medias por cliente en el período.

Formato: `US$ #,##0`

```dax
AVERAGEX ( VALUES ( FactVentas[customer_id] ), [Ventas] )
```

### Beneficio medio por cliente

Beneficio medio por cliente en el período.

Formato: `US$ #,##0`

```dax
AVERAGEX ( VALUES ( FactVentas[customer_id] ), [Beneficio] )
```

### % Alto valor

Porcentaje de clientes de alto valor en el contexto (por ejemplo, un cluster).

Formato: `0.0%`

```dax
DIVIDE ( [Clientes alto valor], [Clientes] )
```

### % Beneficio positivo

Porcentaje de clientes con beneficio positivo en el contexto.

Formato: `0.0%`

```dax
DIVIDE ( CALCULATE ( [Clientes], FILTER ( VALUES ( DimCliente[customer_id] ), [Beneficio] > 0 ) ), [Clientes] )
```

### Clientes activos 90d

Clientes con compras en los 90 días previos al final del contexto.

Formato: `#,##0`

```dax
CALCULATE ( [Clientes], DATESINPERIOD ( DimFecha[Date], MAX ( DimFecha[Date] ), -90, DAY ) )
```

### Clientes alto valor con beneficio negativo

Clientes de alto valor cuyo beneficio acumulado es negativo.

Formato: `#,##0`

```dax
CALCULATE ( [Clientes con beneficio negativo], KEEPFILTERS ( DimCliente[high_monetary] = TRUE () ) )
```


## 05 Segmentación

### % Clientes del cluster

Participación del cluster sobre el total visible de clientes.

Formato: `0.0%`

```dax
DIVIDE ( [Clientes], CALCULATE ( [Clientes], ALLSELECTED () ) )
```

### Índice Monetary vs media

Monetary medio del cluster dividido entre el promedio del total visible. 1 = media.

Formato: `0.00`

```dax
DIVIDE ( [Monetary medio], CALCULATE ( [Monetary medio], ALLSELECTED () ) )
```

### k óptimo

k con mayor silhouette en la evaluación.

Formato: `0`

```dax
VAR MaxSilhouette = MAX ( EvaluacionKMeans[silhouette] )
RETURN
    CALCULATE ( MAX ( EvaluacionKMeans[k] ), EvaluacionKMeans[silhouette] = MaxSilhouette )
```

### Silhouette k óptimo

Silhouette del k seleccionado.

Formato: `0.000`

```dax
VAR MaxSilhouette = MAX ( EvaluacionKMeans[silhouette] )
RETURN
    CALCULATE ( MAX ( EvaluacionKMeans[silhouette] ), EvaluacionKMeans[silhouette] = MaxSilhouette )
```

### Estabilidad ARI k óptimo

Estabilidad ARI del k seleccionado.

Formato: `0.000`

```dax
VAR K = [k óptimo]
RETURN
    CALCULATE ( MAX ( EvaluacionKMeans[stability_ari] ), EvaluacionKMeans[k] = K )
```

### Varianza PCA

Varianza explicada por dos componentes PCA en la última ejecución.

Formato: `0.0%`

```dax
MAX ( ParametrosModelo[pca_variance] )
```

### Alto valor P75

Umbral P75 de Monetary de la última ejecución.

Formato: `US$ #,##0.00`

```dax
MAX ( ParametrosModelo[alto_valor_p75] )
```

### Referencia RFM

Fecha de referencia del cálculo RFM.

Formato: `dd/MM/yyyy`

```dax
MAX ( ParametrosModelo[referencia_rfm] )
```


## 06 Descuentos

### Ventas con descuento

Ventas de líneas con descuento mayor que cero.

Formato: `US$ #,##0`

```dax
CALCULATE ( [Ventas], FactVentas[discount] > 0 )
```

### % Ventas con descuento

Participación de ventas con descuento.

Formato: `0.0%`

```dax
DIVIDE ( [Ventas con descuento], [Ventas] )
```

### Margen con descuento

Margen agregado de las líneas con descuento.

Formato: `0.0%`

```dax
CALCULATE ( [Margen %], FactVentas[discount] > 0 )
```

### Margen sin descuento

Margen agregado de las líneas sin descuento.

Formato: `0.0%`

```dax
CALCULATE ( [Margen %], FactVentas[discount] = 0 )
```

### Brecha de margen pp

Diferencia de margen en puntos porcentuales entre líneas con y sin descuento.

Formato: `0.0%`

```dax
[Margen con descuento] - [Margen sin descuento]
```

### Coeficiente descuento

Coeficiente observacional del modelo principal. No es un efecto causal.

Formato: `US$ #,##0.00`

```dax
CALCULATE ( MAX ( ModeloDescuentos[coeficiente] ), ModeloDescuentos[modelo] = "principal_sin_ventas", ModeloDescuentos[termino] = "discount" )
```

### IC 95% inferior

Límite inferior del intervalo de confianza al 95%.

Formato: `US$ #,##0.00`

```dax
CALCULATE ( MAX ( ModeloDescuentos[ic_95_inferior] ), ModeloDescuentos[modelo] = "principal_sin_ventas", ModeloDescuentos[termino] = "discount" )
```

### IC 95% superior

Límite superior del intervalo de confianza al 95%.

Formato: `US$ #,##0.00`

```dax
CALCULATE ( MAX ( ModeloDescuentos[ic_95_superior] ), ModeloDescuentos[modelo] = "principal_sin_ventas", ModeloDescuentos[termino] = "discount" )
```

### p valor

p-valor del coeficiente de descuento.

Formato: `0.00E+00`

```dax
CALCULATE ( MAX ( ModeloDescuentos[p_valor] ), ModeloDescuentos[modelo] = "principal_sin_ventas", ModeloDescuentos[termino] = "discount" )
```

### Lectura descuento

Lectura ejecutiva por punto porcentual. El coeficiente original es por unidad de descuento (100 pp).

```dax
"-$" & FORMAT ( -[Coeficiente descuento] / 100, "#,0.00" ) & " por punto porcentual de descuento (IC 95%: -$" & FORMAT ( -[IC 95% superior] / 100, "#,0.00" ) & " a -$" & FORMAT ( -[IC 95% inferior] / 100, "#,0.00" ) & ")"
```

### p valor texto

p-valor legible sin mostrar underflow como cero.

```dax
VAR P = [p valor]
RETURN
    IF ( ISBLANK ( P ), "s/d", IF ( P < 0.001, "p < 0.001", "p = " & FORMAT ( P, "0.000" ) ) )
```

### Coeficiente por pp

Coeficiente expresado por punto porcentual de descuento. Dividido entre 100.

Formato: `US$ #,##0.00`

```dax
[Coeficiente descuento] / 100
```


## 07 Evidencia

### Diferencia ventas

Diferencia entre Power BI y la última ejecución de Python.

Formato: `US$ #,##0.00`

```dax
[Ventas] - MAX ( ControlPipeline[ventas] )
```

### Diferencia beneficio

Diferencia de beneficio contra Python.

Formato: `US$ #,##0.00`

```dax
[Beneficio] - MAX ( ControlPipeline[beneficio] )
```

### Diferencia pedidos

Diferencia de pedidos contra Python.

Formato: `#,##0`

```dax
[Pedidos] - MAX ( ControlPipeline[pedidos] )
```

### Diferencia clientes

Diferencia de clientes contra Python.

Formato: `#,##0`

```dax
[Clientes] - MAX ( ControlPipeline[clientes] )
```

### Diferencia lineas

Diferencia de líneas contra Python.

Formato: `#,##0`

```dax
[Líneas] - MAX ( ControlPipeline[lineas] )
```

### Estado control

Semáforo de reconciliación contra metrics.json.

```dax
IF (
    ABS ( [Diferencia ventas] ) < 0.01
        && ABS ( [Diferencia beneficio] ) < 0.01
        && [Diferencia pedidos] = 0
        && [Diferencia clientes] = 0
        && [Diferencia lineas] = 0,
    "OK",
    "Revisar"
)
```


## 08 UX

### Color margen

Color semántico para formato condicional de margen.

```dax
SWITCH (
    TRUE (),
    ISBLANK ( [Margen %] ), "#E6E1DA",
    [Margen %] < 0, "#D1495B",
    [Margen %] < 0.10, "#E0A458",
    "#2A9D8F"
)
```

### KPI YoY

Texto de variación anual con flecha y signo.

```dax
VAR V = [Var Ventas YoY %]
RETURN
    IF (
        ISBLANK ( V ),
        "Sin comparativo",
        IF ( V >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( V ), "0.0%" ) & " vs año anterior"
    )
```

### Período

Rango de fechas del hecho.

```dax
FORMAT ( MIN ( FactVentas[Fecha de pedido] ), "dd/MM/yyyy" ) & " – " & FORMAT ( MAX ( FactVentas[Fecha de pedido] ), "dd/MM/yyyy" )
```

### Lectura alto valor

Narrativa dinámica de concentración de valor.

```dax
"El " & FORMAT ( [% Clientes alto valor], "0.0%" ) & " de los clientes concentra el " & FORMAT ( [% Ventas alto valor], "0.0%" ) & " de las ventas."
```

### Var Margen pp texto

Variación de margen en puntos porcentuales, lista para tarjeta.

```dax
VAR V = [Var Margen pp] * 100
RETURN
    IF ( ISBLANK ( V ), "Sin comparativo", FORMAT ( V, "+0.0;-0.0" ) & " pp vs año anterior" )
```
