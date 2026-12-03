# Resumen ejecutivo

> **Generado automáticamente** por `python -m superstore.pipeline` a partir de
> `reports/metrics.json`. Las cifras de este documento no se editan a mano.

## Indicadores validados

| Indicador | Resultado |
|---|---:|
| Ventas totales | $2.296.919,49 |
| Beneficio total | $286.409,08 |
| Margen agregado (beneficio / ventas) | 12,47 % |
| Clientes y pedidos distintos | 793 clientes · 5.009 pedidos |
| Líneas analíticas | 9.993 |
| Duplicados de negocio eliminados | 1 |

## Hallazgos y recomendaciones

- **Regiones:** West lidera ventas ($725.457,82) y beneficio ($108.418,45). Central tiene el menor margen regional (7,92 %); revisar mezcla y condiciones comerciales, sin inferir causalidad.
- **Categorías:** Technology aporta $145.454,95 de beneficio (17,40 % de margen), mientras Furniture vende $741.718,42 y aporta $18.463,33 (2,49 %). Tables acumula -$17.725,48.
- **Clientes de alto valor por ventas:** 199 clientes (25,09 %) concentran 55,12 % de las ventas y 65,59 % del beneficio. Revisar el beneficio individual antes de asignar incentivos.
- **Clusters:** k=2 con silhouette 0,350 y estabilidad ARI 0,917. El cluster 1 agrupa 509 clientes; recencia media 78,4 días, 7,61 pedidos y ventas medias $3.851,73. Los clusters son perfiles descriptivos, no predicciones de abandono.
- **Descuentos:** Spearman entre descuento y beneficio = -0,543; p < 1e-300 (límite numérico). El modelo observacional principal estima un coeficiente de -$249,67 por unidad de descuento (IC 95 %: -$284,52 a -$214,82; errores agrupados por pedido). No demuestra causalidad: pueden intervenir producto, región, momento y composición de la demanda.

### Recomendaciones

1. Revisar por separado ventas, beneficio y margen en Furniture, especialmente en Tables, antes de tomar decisiones de precio o descuento.
2. Auditar los productos con beneficio acumulado negativo y priorizar una revisión de costo, precio y condiciones comerciales.
3. Monitorear el beneficio por cliente junto a ventas y frecuencia; no etiquetar el cluster de mayor recencia como abandono.
4. Revalidar la segmentación cuando cambie el período de datos y conservar la versión del modelo y el umbral de alto valor.
5. En Power BI, mostrar ventas y beneficio en visuales separados y documentar la fecha de referencia RFM y la regla de región por cliente.

## Limitaciones

El análisis es observacional y cubre únicamente el período del dataset. La recencia se calcula respecto de una fecha de referencia explícita; no existe una etiqueta de abandono. Los clusters no son segmentos permanentes ni predicen comportamiento futuro. Las asociaciones de descuento no autorizan conclusiones causales.

## Reproducibilidad

- Ejecución: `20261203T030456Z-c3f96a9`.
- Fuente SHA-256: `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`.
- Fecha de referencia RFM: `2017-12-31`.
- Métricas completas: [`reports/metrics.json`](metrics.json).
- Manifiesto de ejecución: [`reports/run_manifest.json`](run_manifest.json).
