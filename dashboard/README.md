# Power BI · especificación inicial

El archivo `superstore_dashboard.pbix` aún no está construido. Este documento define el contrato de datos y las páginas para prepararlo cuando existan las tablas analíticas generadas por los notebooks.

## Tablas de entrada previstas

- `data/processed/superstore_clean.csv`: detalle de líneas de pedido para análisis temporal, producto, región y segmento.
- `data/final/ventas_mensuales.csv`, `rendimiento_regional.csv`, `rendimiento_segmento.csv`, `rentabilidad_categoria.csv`, `rentabilidad_subcategoria.csv`, `rentabilidad_producto.csv` y `analisis_descuentos.csv`: resúmenes generados por el notebook 02.
- `data/final/customer_rfm.csv` y `customer_value_summary.csv`: métricas por cliente y agregado de alto Monetary (notebook 03).
- `data/final/high_value_customers.csv`: clientes en el cuartil superior de Monetary, conservando su beneficio individual.
- `data/final/customer_segments.csv`, `cluster_profiles.csv` y `kmeans_evaluation.csv`: asignación, perfil de cluster y métricas del notebook 04.

Los CSV se generaron al ejecutar los notebooks, pero se excluyen de Git; usa rutas relativas al repositorio o configura las rutas en Power BI Desktop. `customer_id` es la clave de cliente y `reference_date` documenta la fecha de cálculo RFM.

## Modelo recomendado

- Mantener la tabla de detalle de pedidos separada de las tablas agregadas de cliente para no duplicar ventas al combinar granos distintos.
- `customer_id` debe ser único en RFM y en asignación de cluster.
- Crear una tabla calendario y relacionarla con `order_date`.
- Usar una dimensión de clientes si se combinan atributos de cliente con RFM/cluster.

## Medidas

- Ventas: suma de `sales`.
- Beneficio: suma de `profit`.
- Margen agregado: beneficio dividido entre ventas (no promedio simple de márgenes de fila).
- Pedidos: conteo distinto de `order_id`.
- Clientes: conteo distinto de `customer_id`.
- Valor medio por pedido: ventas divididas entre pedidos distintos.

No interpretar el volumen de ventas como rentabilidad. Las métricas de descuento son descriptivas y no prueban causalidad.

## Páginas previstas

1. **Resumen ejecutivo:** ventas, beneficio, margen, pedidos, tendencia temporal y región.
2. **Desempeño comercial:** categoría/subcategoría, rentabilidad de productos y distribución regional.
3. **Clientes:** frecuencia, valor monetario, beneficio por cliente y distribución RFM.
4. **Segmentación:** tamaño de cluster, perfiles RFM, ventas y beneficio comparados.

Documentar filtros, fecha de referencia RFM, origen de datos y fecha de actualización en el propio informe.
