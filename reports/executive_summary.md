# Resumen ejecutivo

> **Estado:** análisis ejecutado y verificado con el dataset público (9.994 líneas, período 2014–2017). Los valores se calculan en los notebooks y las tablas fuente permanecen locales.

## Preguntas de negocio

1. ¿Cómo evolucionan ventas y beneficios y en qué regiones, categorías y productos se concentra la rentabilidad?
2. ¿Qué clientes compran con mayor frecuencia y generan más ventas y beneficios?
3. ¿Qué perfiles RFM aparecen y cómo se diferencian en recencia, frecuencia, ventas y beneficio?
4. ¿Qué acciones comerciales conviene probar y cómo medir su resultado?

## Indicadores por completar

| Indicador | Resultado validado |
|---|---:|
| Ventas totales | $2.297.200,86 |
| Beneficio total | $286.397,02 |
| Margen agregado (beneficio / ventas) | 12,47 % |
| Clientes y pedidos distintos | 793 clientes · 5.009 pedidos |
| Clientes con beneficio positivo | 638 de 793 (80,5 %) |
| Fecha de referencia RFM | 31-12-2017 |
| Clusters seleccionados | k = 2 · silhouette = 0,350 |
| Distribución de clientes por cluster | 509 (cluster 1) · 284 (cluster 0) |

## Hallazgos y recomendaciones

- **Regiones:** West lidera ventas ($725.458) y beneficio ($108.418). Central genera $501.240 en ventas y $39.706 de beneficio, con el menor margen regional (7,92 %); es un foco para revisar mezcla y condiciones comerciales, no una explicación causal.
- **Categorías:** Technology registra $836.154 en ventas y $145.455 de beneficio (17,40 % de margen). Furniture vende $742.000, pero aporta $18.451 (2,49 %); Tables acumula beneficio de -$17.725.
- **Clientes de alto valor por ventas:** 199 clientes (P75 de Monetary) concentran 55,13 % de las ventas y 65,59 % del beneficio. Aun así, hay clientes con ventas altas y beneficio negativo; revisar contribución y margen antes de asignar incentivos.
- **Clusters:** el candidato con mayor silhouette dentro de k = 2–8 es k = 2. El cluster 1 agrupa 509 clientes con recencia media de 78 días, 7,61 pedidos y ventas medias de $3.852; su margen agregado es 12,91 %. El cluster 0 agrupa 284 clientes con recencia media de 272 días, 4,01 pedidos y ventas medias de $1.184; su margen agregado es 9,87 %. La diferencia de recencia describe actividad dentro del período observado; no identifica abandono.
- **Descuentos:** la correlación observada entre descuento y beneficio es negativa. Las líneas con descuentos de 40–100 % suman beneficio negativo, mientras el grupo 0–5 % suma beneficio positivo. Los grupos difieren en composición; ni Spearman ni la regresión exploratoria ajustada demuestran que el descuento cause la pérdida.

### Recomendaciones

1. Revisar por separado las ventas, el beneficio y el margen en Furniture, especialmente Tables, que registra beneficio agregado negativo. Validar costos, mezcla de productos, devoluciones y políticas comerciales antes de tomar medidas.
2. Auditar productos con pérdidas acumuladas —incluidos los identificados en `02_exploratory_analysis.ipynb`— y priorizar una revisión de precio/costo y descuento; cualquier cambio debe medirse con un diseño de prueba apropiado.
3. Para clientes de alto Monetary, monitorear el beneficio por cliente junto a ventas y frecuencia. Probar acciones diferenciadas por perfil con resultados medibles, sin etiquetar al cluster de mayor recencia como clientes abandonados.
4. En Power BI, mostrar ventas y beneficio en visuales separados y documentar la fecha de referencia RFM. Revalidar la segmentación cuando cambie el período de datos.

El análisis es descriptivo. Las asociaciones observadas en descuentos no autorizan conclusiones causales.

## Limitaciones

El análisis es observacional y cubre únicamente el período presente en el dataset. La recencia se calcula respecto de la fecha de referencia del análisis; no existe una etiqueta de abandono confirmada. Los clusters no son segmentos permanentes ni equivalen a una predicción de comportamiento futuro.
