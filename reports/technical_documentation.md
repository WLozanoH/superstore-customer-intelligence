# Documentación técnica

## Arquitectura

El proyecto organiza el trabajo como una secuencia de notebooks autocontenidos. Las transformaciones y funciones de análisis se documentan dentro del notebook que las utiliza; `src/` no contiene automatizaciones Python. No se usa una base de datos ni un orquestador.

## Fuente y reproducibilidad

- Fuente: dataset público `vivek468/superstore-dataset-final` de Kaggle.
- Archivo esperado: `Sample - Superstore.csv`, leído como `cp1252`.
- Descarga: `kagglehub.dataset_download(...)` en `01_data_quality.ipynb`.
- El CSV fuente se copia a `data/raw/`; el dataset limpio se guarda como CSV en `data/processed/`.
- Datos y salidas locales se excluyen de Git. Los notebooks no guardan outputs.
- Ejecutar desde la raíz, en el orden 01 → 02 → 03 → 04.

## Calidad y ETL

El notebook 01 normaliza columnas a `snake_case`, convierte fechas y medidas, elimina únicamente filas completamente duplicadas y valida las columnas obligatorias, fechas, rangos de descuentos, cantidades y unicidad de `row_id`. Los valores faltantes del código postal, si aparecieran, se conservan como entero nullable; no se imputan. El beneficio negativo es válido y no se elimina.

## Definiciones analíticas

- **Ventas**: suma de `sales`.
- **Beneficio**: suma de `profit`, que puede ser negativo.
- **Recency**: días entre la última fecha de compra del cliente y la fecha de referencia.
- **Frequency**: número de `order_id` distintos por cliente; las líneas de un mismo pedido cuentan una sola vez.
- **Monetary**: suma de `sales` por cliente.
- **Beneficio del cliente**: suma separada de `profit` por cliente.
- **Fecha de referencia RFM**: día posterior a la última fecha de pedido del dataset, salvo que se especifique otra.

## Segmentación

La segmentación usa Recency, Frequency y Monetary; el beneficio se conserva para describir los clusters, pero no se mezcla con Monetary ni se usa como variable RFM. Las variables se transforman con `log1p` y se escalan antes de K-Means. Se comparan varios valores de k con inertia y silhouette; PCA se usa para visualización, no como modelo de clustering. Los clusters son perfiles estadísticos que requieren interpretación comercial.

La elección de k no se interpreta como una verdad única: revisar silhouette, inertia, tamaño de cada grupo, perfiles y utilidad de negocio conjuntamente. La segmentación depende del período disponible y no predice abandono.

## Descuentos y causalidad

Las comparaciones de descuento y beneficio son observacionales. Correlaciones, pruebas de asociación o regresiones exploratorias no demuestran que un descuento cause una pérdida; pueden intervenir composición de productos, región, cantidad, momento y otras variables.

## Resultados de ejecución verificados

La fuente contiene 9.994 líneas en 21 columnas, 793 clientes y 5.009 pedidos distintos, entre 2014-01-03 y 2017-12-30. En la ejecución de control no se encontraron duplicados exactos ni nulos en los campos críticos. Las tablas y figuras derivadas se generaron localmente y se excluyen de Git.

El P75 de Monetary es $3.785,28; 199 clientes alcanzan o superan ese valor. En conjunto representan 55,13 % de las ventas y 65,59 % del beneficio. La fecha de referencia usada fue 2017-12-31.

Entre k = 2–8, el mejor silhouette observado fue 0,350 con k = 2. El cluster 1 tiene 509 clientes y el cluster 0 tiene 284; se perfilan con ventas, beneficio, recencia y frecuencia en `cluster_profiles.csv`. Los dos componentes PCA explican 87,5 % de la varianza en esta ejecución. Estos resultados describen este dataset y no constituyen segmentos permanentes.

## Pruebas y calidad

`pytest` verifica que los notebooks sean JSON válido, que las celdas de código compilen y que no se guarden resultados. Se añaden pruebas de comportamiento para las métricas RFM. `ruff` revisa notebooks y pruebas. CI no descarga el dataset ni ejecuta celdas que dependan de red.

## Power BI

La especificación de tablas, medidas recomendadas y páginas se mantiene en `dashboard/README.md`. El PBIX se incorporará cuando se construya y valide el dashboard en Power BI Desktop.
