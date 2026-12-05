# QA del modelo semántico

Validación reproducible entre los CSV del pipeline, el modelo de Power BI y `reports/metrics.json`.

- **Resultado:** OK
- **Checks:** 52/52 correctos
- **Generado por:** `power_bi/scripts/validate_model.py`

## Resumen

| Área | Check | Esperado | Obtenido | Estado |
|---|---|---:|---:|---|
| Hecho | Líneas de pedido | 9993 | 9993 | OK |
| Hecho | Pedidos distintos | 5009 | 5009 | OK |
| Hecho | Clientes distintos | 793 | 793 | OK |
| Hecho | Productos distintos | 1862 | 1862 | OK |
| Hecho | Ventas | US$ 2,296,919.49 | US$ 2,296,919.49 | OK |
| Hecho | Beneficio | US$ 286,409.08 | US$ 286,409.08 | OK |
| Hecho | Margen agregado | 12.4693% | 12.4693% | OK |
| Hecho | Fecha mínima | 2014-01-03 | 2014-01-03 | OK |
| Hecho | Fecha máxima | 2017-12-30 | 2017-12-30 | OK |
| Hecho | Nulos en claves | 0 | 0 | OK |
| Dimensiones | Filas DimProducto | 1862 | 1862 | OK |
| Dimensiones | product_id único | 0 | 0 | OK |
| Dimensiones | Nombres de producto repetidos | 44 | 44 | OK |
| Dimensiones | Filas DimCliente | 793 | 793 | OK |
| Dimensiones | customer_id único | 0 | 0 | OK |
| Dimensiones | RFM: una fila por cliente | 793 | 793 | OK |
| Dimensiones | Segmentos: una fila por cliente | 793 | 793 | OK |
| Integridad | Líneas sin producto en DimProducto | 0 | 0 | OK |
| Integridad | Líneas sin cliente en DimCliente | 0 | 0 | OK |
| Integridad | Clientes sin RFM | 0 | 0 | OK |
| Integridad | Clientes sin segmento | 0 | 0 | OK |
| RFM | Umbral P75 de Monetary | 3785.28 | 3785.28 | OK |
| RFM | Clientes alto valor | 199 | 199 | OK |
| RFM | % clientes alto valor | 25.09% | 25.09% | OK |
| RFM | Clientes con beneficio negativo | 155 | 155 | OK |
| RFM | Alto valor con beneficio negativo | 26 | 26 | OK |
| Clusters | Cluster 0: clientes | 284 | 284 | OK |
| Clusters | Cluster 1: clientes | 509 | 509 | OK |
| Clusters | k elegido | 2 | 2 | OK |
| Clusters | Silhouette | 0.35 | 0.35 | OK |
| Clusters | Estabilidad ARI | 0.917 | 0.917 | OK |
| Clusters | Varianza PCA | 87.5% | 87.5% | OK |
| Negocio | Ventas 2017 vs 2016 | +20.36% | 20.36% | OK |
| Negocio | Beneficio 2017 vs 2016 | +14.24% | 14.24% | OK |
| Negocio | Margen 2017 vs 2016 | -0.68 pp | -0.68 pp | OK |
| Negocio | Furniture: % ventas | 32.29% | 32.29% | OK |
| Negocio | Furniture: % beneficio | 6.45% | 6.45% | OK |
| Negocio | Margen Central | 7.92% | 7.92% | OK |
| Negocio | Margen East | 13.49% | 13.49% | OK |
| Negocio | Margen South | 11.93% | 11.93% | OK |
| Negocio | Margen West | 14.94% | 14.94% | OK |
| Negocio | Productos con pérdida material (< -US$0.01) | 299 | 299 | OK |
| Negocio | Ventas de productos con pérdida material | US$ 543,386.62 | US$ 543,386.62 | OK |
| Negocio | Beneficio de productos con pérdida material | US$ -76,721.13 | US$ -76,721.13 | OK |
| Negocio | Productos con beneficio negativo (raw < 0) | 301 | 301 | OK |
| Descuentos | Coeficiente principal | -249.6729 | -249.6729 | OK |
| Descuentos | IC 95% inferior | -284.5236 | -284.5236 | OK |
| Descuentos | IC 95% superior | -214.8222 | -214.8222 | OK |
| Descuentos | R² | 0.0571 | 0.0571 | OK |
| Descuentos | Observaciones | 9993 | 9993 | OK |
| K-Means | k con mayor silhouette | 2 | 2 | OK |
| K-Means | Silhouette del k óptimo | 0.35 | 0.35 | OK |

## Criterios

- Tolerancia monetaria: US$ 0.01.
- Tolerancia porcentual: 0.01 puntos porcentuales salvo indicación.
- El hecho se valida a grano de línea; pedidos y clientes se validan con `DISTINCTCOUNT`.
- La integridad referencial exige que el 100% de las claves del hecho existan en sus dimensiones.
- El umbral de alto valor es el percentil 75 de Monetary del snapshot RFM.

## Notas

- `reports/metrics.json` es la fuente de verdad de la última ejecución del pipeline.
- `FactVentas` se refresca en Power BI Desktop desde `data/processed/superstore_clean.csv`.
- `DimCliente` combina `customer_dim.csv`, `customer_rfm.csv` y `customer_segments.csv`.
- Las tablas `ModeloDescuentos`, `EvaluacionKMeans`, `ControlPipeline` y `ParametrosModelo` son desconectadas y solo alimentan evidencia y control.
- Dos productos tienen beneficio de -1.8e-15 y -7.1e-15 (ruido de coma flotante). El informe usa pérdida material (< -US$0.01): 299 productos y US$543,386.62 en ventas. El conteo estricto `< 0` del pipeline es 301 y US$548,418.13.
