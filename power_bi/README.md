# Power BI (`power_bi/`)

Informe interactivo de `superstore-customer-intelligence` construido como proyecto **Power BI Project (`.pbip`)** con modelo semántico en TMDL y definición del reporte en JSON. El objetivo es que dirección comercial pueda recorrer la evidencia del pipeline —rentabilidad, clientes, segmentación y descuentos— sin abrir código ni CSV.

El modelo no usa los CSV pre-agregados para calcular ventas: todas las medidas se derivan de `FactVentas` a grano de línea de pedido y sus dimensiones. Las tablas de evidencia y control solo alimentan tarjetas de método y reconciliación.

## Abrir y refrescar

```text
power_bi/SuperStoreCustomer.pbip
```

Abrir con Power BI Desktop. El modelo usa el parámetro `RutaDatos`; si el proyecto se movió, actualizarlo en `Transformar datos`.

El modelo usa modo **Import** y los CSV están ignorados por Git. En un clon limpio, ejecutar primero el pipeline:

```bash
python -m superstore.pipeline
```

Después, en Power BI Desktop: `Inicio` → `Actualizar`.

## Propósito y páginas del informe

| Página | Propósito de negocio | Preguntas que responde | Filtros verificados |
|---|---|---|---|
| **Resumen ejecutivo** | Vista de entrada para dirección: KPIs, evolución temporal, regiones y lectura dinámica. | ¿Cuánto vendemos y ganamos? ¿Cómo evoluciona el margen? ¿Qué región destaca? | Año, mes, región del cliente, modo de envío y selector de KPI. |
| **Rentabilidad comercial** | Explica dónde se gana o pierde dinero por categoría, estado, producto y subcategoría. | ¿Qué categorías venden mucho pero dejan poco margen? ¿Qué estados o productos concentran pérdidas? | Año, mes, región del cliente, modo de envío, categoría y selector de KPI. |
| **Clientes y Valor** | Perfila la base de clientes: alto valor, rentabilidad, recencia, frecuencia y valor monetario. | ¿Quién concentra ventas y beneficio? ¿Cuántos clientes no son rentables? ¿Cómo se compara el grupo de alto valor con el resto? | Año, mes, región del cliente, modo de envío, categoría y selector de KPI de clientes. |
| **Operaciones y Descuento** | Relaciona descuentos con margen y revisa desempeño logístico por región y modo de envío. | ¿Cuánto margen se pierde con descuentos? ¿Qué asociación muestran los modelos? ¿Cómo varía el tiempo de envío? | Año, mes, región del cliente, modo de envío y selector de KPI de operaciones. |
| **Detalle de cliente** (oculta) | Página de detalle individual con tarjetas, historial y productos comprados; se accede desde la navegación del informe. | ¿Qué compra un cliente concreto y cuál es su aporte? | Contexto del cliente seleccionado; incluye botón «Volver a Clientes». |

**Capacidades interactivas verificadas** (a partir de la definición JSON del reporte):

- Segmentación por **año** (`DimFecha[Año]`), **mes** (`DimFecha[NombreMes]`), **región del cliente** (`DimCliente[Región del cliente]`) y **modo de envío** (`FactVentas[ship_mode]`) en las cuatro páginas principales.
- Segmentación por **categoría de producto** (`DimProducto[Categoría]`) en Rentabilidad comercial y Clientes y Valor.
- **Selectores de KPI** (parámetros de campo) propios de cada página para cambiar la métrica destacada.
- **Navegación entre páginas** con botones y una barra de navegador; **bookmarks** configurados para «Resumen ejecutivo», «Rentabilidad Comercial», «Clientes y valor» y «ProfitbyState».
- **Página oculta de detalle de cliente** con tarjetas, gráfico de productos top y tabla de historial de pedidos.

No existe un enlace público de Power BI Service publicado en el repositorio; no se declara ninguno.

## Recorrido por las páginas y hallazgos

Las siguientes capturas corresponden al informe publicado en el repositorio (`Last updated: 11 Dec 2026, 05:35 PM`). Toda cifra mostrada en pantalla reconcilia con `reports/metrics.json` (ver sección de validación). Las lecturas de negocio son observacionales y descriptivas.

### 1. Resumen ejecutivo: Ventas y Rendimiento

![Resumen ejecutivo del informe Power BI](images/1-ResumenEjecutivo-VentasYRendimiento.png)

*KPIs de ingresos, costes y margen, tendencia mensual, beneficio por segmento y categoría, desglose de ingresos a beneficio neto y principales estados/subcategorías.*

**Qué muestran los resultados**

- **US$ 2.3M en ventas**, **US$ 286 mil de beneficio neto** y **12.5 % de margen global** sobre **5,009 envíos** (pedidos distintos, rotulados como «Total envíos») y **37,871 unidades**.
- La tendencia mensual (enero 2014 – diciembre 2017) muestra crecimiento del volumen, con picos estacionales de fin de año; los pedidos acompañan la tendencia de ventas pero no garantizan el mismo margen.
- **El beneficio no se reparte igual por categoría:** Technology aporta US$ 145 mil (51 %), Office Supplies US$ 122 mil (43 %) y Furniture apenas US$ 18 mil (6 %) pese a vender cerca de un tercio de los ingresos.
- **Corporate concentra el mayor beneficio por segmento** (US$ 134 mil, 47 %), seguido de Consumer (US$ 92 mil, 32 %) y Home Office (US$ 60 mil, 21 %).
- El **puente de rentabilidad** explica el margen: de US$ 2.3 mill. de ingresos se descuentan ~US$ 1.7 mill. de costo de ventas y ~US$ 0.3 mill. de descuentos para llegar a ~US$ 0.3 mill. de beneficio neto. Los descuentos son, por sí solos, un componente material del margen.

**Cómo usarla:** empezar aquí para la lectura ejecutiva. Seleccionar **Año** y **Mes** para aislar períodos; **Modo envío** y **Región** para comparar contextos; cambiar **Select KPI** para enfocar la tendencia en otra métrica; pulsar **Top5/Bottom5** para alternar el ranking de estados y usar los botones superiores para pasar a las demás páginas.

**Implicación de negocio:** el crecimiento de ventas no basta como indicador de salud: Furniture y los descuentos explican buena parte de la brecha entre ingresos y beneficio.

### 2. Rentabilidad comercial

![Rentabilidad comercial del informe Power BI](images/2-RentabilidadComercial.png)

*Beneficio bruto, descuentos, beneficio neto y margen; ventas por subcategoría rentable/no rentable; margen por segmento y categoría; detalle de margen por estado.*

**Qué muestran los resultados**

- **US$ 609 mil de beneficio bruto**, **US$ 322 mil de descuentos** y **US$ 286 mil de beneficio neto** (margen global 12.5 %).
- **299 productos con pérdida** y **52.6 % de las ventas realizadas con descuento**.
- **Subcategorías en rojo (pérdidas):** Tables (US$ 0.21 mill. vendidos), Bookcases (US$ 0.11 mill.) y Supplies (US$ 0.05 mill.). Las mayores contribuyentes en verde son Phones y Chairs (US$ 0.33 mill. cada una), Storage y Binders.
- **Margen por categoría:** Technology 17.4 %, Office Supplies 17.0 % y Furniture **2.5 %**.
- **Margen por segmento:** Corporate 14.0 %, Consumer 13.0 % y Home Office 11.5 %.
- La tabla por estado permite ordenar y filtrar: hay estados con margen muy alto (Delaware 36.3 %, Arkansas 34.3 %, Alabama 29.7 %) y otros con pérdida (Colorado −20.3 %, Arizona −9.7 %). Son señales para investigar mezcla, precios y descuentos, no conclusiones causales.

**Cómo usarla:** elegir **Product Category**, **Región**, **Modo envío**, **Año** y **Mes** para acotar el análisis; usar **Select KPI** para cambiar la métrica principal; revisar la tabla de estados con scroll y el filtro de la tabla; comparar las barras verdes con las rojas para localizar categorías que venden pero no dejan margen.

**Implicación de negocio:** dirección comercial puede priorizar la revisión de Furniture —especialmente Tables y Bookcases— y detectar territorios con margen negativo antes de fijar metas de crecimiento.

### 3. Clientes y Valor

![Clientes y Valor del informe Power BI](images/3-ClientesYValor.png)

*Clientes de alto valor, participación en ventas y beneficio, clientes no rentables, recencia media, top de clientes premium, comparación alto valor vs resto y segmentos RFM.*

**Qué muestran los resultados**

- **199 clientes de alto valor (25.1 %)** concentran **55.1 % de las ventas** y **65.6 % del beneficio**, con un margen agregado de **14.8 %** frente a **9.6 %** del resto.
- **155 clientes (19.6 %) no son rentables**; entre los 15 clientes premium con más ingresos aparecen casos en rojo (por ejemplo, Sean Miller con US$ 25 mil y Becky Martin con US$ 12 mil), evidencia de que vender mucho no equivale a generar beneficio.
- La **recencia media es de 147.8 días** para el conjunto de la base (snapshot RFM al 2017-12-31).
- El **treemap por segmento RFM** distribuye las ventas entre Campeones (US$ 455 mil), En riesgo (US$ 429 mil), Leales potenciales (US$ 427 mil), Otros (US$ 311 mil), Clientes leales (US$ 245 mil), Clientes nuevos, Perdidos, Grandes, Prometedores y Requieren atención.

**Cómo usarla:** filtrar por **Categoría de producto**, **Región**, **Modo envío**, **Año** y **Mes**; cambiar el **Select KPI** de clientes para mirar ingresos, margen u otra métrica; usar la tabla «Alto valor vs resto» y el treemap para segmentar campañas; hacer clic en un cliente para navegar a su detalle (página oculta).

**Implicación de negocio:** las acciones de retención y fidelización deben priorizar a los clientes de alto valor rentables y revisar precio/condiciones de los clientes de alto ingreso con margen negativo; el segmento RFM orienta campañas diferenciadas sin asumir que «En riesgo» sea abandono confirmado.

### 4. Operaciones y Descuentos

![Operaciones y Descuentos del informe Power BI](images/4-OperacionesYDescuentos.png)

*Envíos, tiempo medio de entrega, descuento medio ponderado, ventas con descuento, margen con vs sin descuento, insights de descuentos, tiempo por modo de envío, impacto del descuento y desempeño logístico.*

**Qué muestran los resultados**

- **5,009 envíos**, **tiempo medio de envío de 4 días**, **descuento medio ponderado de 14.0 %** y **52.6 % de las ventas con descuento**.
- **Margen con descuento −2.9 % frente a 29.5 % sin descuento:** una brecha de **32.4 puntos porcentuales**.
- Los rangos de descuento profundos destruyen rentabilidad: **20–30 % → −10.1 %**, **30–40 % → −19.4 %** y **40–100 % → −77.4 %** de margen. El gráfico de impacto muestra volumen positivo en tramos bajos (0 % y 10–20 %) y negativo en los tramos altos.
- Por cada **1 punto porcentual adicional de descuento**, el beneficio se asocia con **−US$ 2.50 por línea** (IC 95 %: −US$ 2.85 a −US$ 2.15; p < 0.001). Es una asociación observacional del modelo, no un efecto causal.
- **Logística:** Standard Class es el modo más usado (≈60 % de envíos) con 5.0 días promedio; First Class (2.2 días) y Second Class (3.2 días) son más rápidos. La tabla por región y modo de envío permite comparar margen y volumen; Same Day es un volumen pequeño y con margen variable.

**Cómo usarla:** filtrar por **Año**, **Mes**, **Región** y **Modo envío**; cambiar **Select KPI** para analizar tiempos de envío u otra métrica; leer el panel de *Insights Ejecutivos* como resumen interpretado; cruzar la tabla logística con la brecha de margen para evaluar si los descuentos profundos se concentran en modos o regiones concretas.

**Implicación de negocio:** revisar la política de descuentos por encima del 20 %, aprobar descuentos con criterio de margen y validar con experimentos controlados antes de atribuir mejoras a un cambio de política.

## KPIs principales

| KPI | Qué mide | Pregunta de negocio |
|---|---|---|
| Total Ventas | Suma de ventas netas a grano de línea. | ¿Cuál es el volumen comercial del período? |
| Beneficio neto | Suma de beneficio (puede ser negativo). | ¿Cuánto dinero queda después de costes y descuentos? |
| Margen % | Beneficio total / ventas totales. | ¿Es rentable el volumen vendido? |
| Pedidos / Clientes / Líneas | Conteos distintos y conteo de líneas. | ¿Cuál es el tamaño real de la operación? |
| Ticket medio | Ventas / pedidos distintos. | ¿Cuánto compra el cliente medio por pedido? |
| Descuento medio ponderado | Descuento ponderado por ventas. | ¿Qué intensidad de descuento estamos aplicando? |
| % Ventas y % Beneficio de alto valor | Participación del cuartil superior de Monetary. | ¿Qué parte del negocio depende de pocos clientes? |
| Clientes con beneficio negativo | Clientes con `profit < 0`. | ¿Cuántos clientes destruyen valor? |
| Recencia / Frecuencia / Monetary medios | Media de las variables RFM. | ¿Cómo es la actividad de la base de clientes? |
| Métricas de cluster | Tamaño, margen, índice Monetary y perfil. | ¿Qué segmento priorizar? |
| Coeficiente de descuento e IC 95 % | Asociación estimada por el modelo OLS. | ¿Cuánto beneficio se asocia a más descuento? |
| Estado control | Reconciliación con `reports/metrics.json`. | ¿Coinciden los totales del informe con el pipeline? |

Las definiciones completas y las fórmulas DAX están en [`docs/dax-library.md`](docs/dax-library.md). Las métricas de descuento son **asociaciones observacionales**, no efectos causales.

## Estructura

```text
power_bi/
├── SuperStoreCustomer.pbip
├── SuperStoreCustomer.SemanticModel/
│   ├── definition.pbism
│   └── definition/
│       ├── model.tmdl
│       ├── expressions.tmdl        # parámetro RutaDatos
│       ├── relationships.tmdl      # 3 relaciones simples
│       └── tables/                 # FactVentas, DimFecha, DimProducto, DimCliente,
│                                   # tablas de evidencia, parámetros y _Medidas
├── SuperStoreCustomer.Report/
│   └── definition/
│       ├── report.json
│       ├── pages/                  # 5 páginas y sus visuales
│       └── bookmarks/              # bookmarks de navegación
├── docs/
│   ├── model.md                    # grano, tablas, relaciones y decisiones
│   ├── dax-library.md              # librería DAX documentada
│   ├── qa.md                       # reconciliación contra reports/metrics.json
│   └── qa-dax.md                   # validación DAX en Power BI Desktop
└── scripts/
    ├── validate_model.py           # reconciliación reproducible (52 checks)
    ├── export_dax_docs.py
    ├── generate_medidas_html.py
    ├── verify_measures.py
    └── build_report.py / fix_json.py / debug_json.py / validate_html.py
```

**Modelo semántico.** Esquema en estrella con `FactVentas` (9,993 líneas) relacionado por `order_date` con `DimFecha` (1,461 días), por `product_id` con `DimProducto` (1,862 productos) y por `customer_id` con `DimCliente` (793 clientes enriquecidos con RFM y cluster). Sin relaciones bidireccionales. `ModeloDescuentos`, `EvaluacionKMeans`, `ControlPipeline` y `ParametrosModelo` son tablas desconectadas de evidencia y control. El detalle de tablas actuales del modelo TMDL está en `SuperStoreCustomer.SemanticModel/definition/tables/` y la justificación de decisiones en [`docs/model.md`](docs/model.md).

> **Nota de sincronización documental:** `docs/model.md`, `docs/dax-library.md` y `docs/qa-dax.md` describen el baseline validado con 81 medidas documentadas; el archivo `_Medidas.tmdl` del estado actual del repositorio contiene definiciones adicionales auxiliares (HTML, iconos y UX) que elevan el total de medidas del modelo. Regenerar `docs/dax-library.md` con `python power_bi/scripts/export_dax_docs.py` antes de publicar una cifra definitiva.

## Validación

```bash
python power_bi/scripts/validate_model.py
```

El script no necesita Power BI Desktop: reproduce los agregados de los CSV y los compara con `reports/metrics.json`, y regenera [`docs/qa.md`](docs/qa.md). Resultado del último baseline: **52/52 checks OK**.

- Ventas: US$ 2,296,919.49 · Beneficio: US$ 286,409.08 · Margen: 12.4693 %
- Pedidos: 5,009 · Clientes: 793 · Líneas: 9,993
- Período: fechas de pedido del 2014-01-03 al 2017-12-30
- Dos productos tienen beneficio de −1.8e−15 y −7.1e−15 (ruido de coma flotante). El informe usa pérdida material (< −US$0.01): 299 productos y US$543,386.62 en ventas; el conteo estricto `< 0` del pipeline es 301 y US$548,418.13.

La validación DAX ejecutada en Power BI Desktop (versión 2.160.1151.0, refresco completo correcto) está en [`docs/qa-dax.md`](docs/qa-dax.md).

## Evidencia visual

Las capturas reales del informe están en `power_bi/images/` y se muestran en el recorrido de páginas anterior:

- [x] `1-ResumenEjecutivo-VentasYRendimiento.png` — página Resumen ejecutivo.
- [x] `2-RentabilidadComercial.png` — página Rentabilidad comercial.
- [x] `3-ClientesYValor.png` — página Clientes y Valor.
- [x] `4-OperacionesYDescuentos.png` — página Operaciones y Descuento.

Capturas opcionales pendientes (no bloquean la documentación actual; no se han simulado):

- [ ] `detalle-cliente.png` — página oculta de detalle de un cliente.
- [ ] `modelo-semantico.png` — diagrama de relaciones del modelo para documentación técnica.

Las capturas incluidas corresponden al informe refrescado con el baseline de `reports/metrics.json` (`Last updated: 11 Dec 2026, 05:35 PM`). Si se re-ejecuta el pipeline y cambian las cifras, actualizar las capturas junto con `docs/qa.md`.

## Documentación relacionada

- [`docs/model.md`](docs/model.md): grano, tablas, relaciones y decisiones de modelado.
- [`docs/dax-library.md`](docs/dax-library.md): medidas por carpeta y expresiones.
- [`docs/qa.md`](docs/qa.md): 52 checks de datos contra `metrics.json`.
- [`docs/qa-dax.md`](docs/qa-dax.md): validación DAX en Power BI Desktop.
- [`../dashboard/README.md`](../dashboard/README.md): contrato de datos original del dashboard.
