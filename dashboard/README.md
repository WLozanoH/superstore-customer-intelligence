# Power BI · especificación del dashboard

> **Estado:** el dashboard ya está implementado como proyecto Power BI (`.pbip`) en `power_bi/`. Consulta [`power_bi/README.md`](../power_bi/README.md) para las páginas reales, filtros, KPIs, validación y estado actual. Este documento conserva la especificación original del contrato de datos y las páginas previstas.

## Tablas de entrada

| Archivo | Grano | Uso |
|---|---|---|
| `data/processed/superstore_clean.csv` | Línea de pedido | Detalle temporal, producto, región y segmento. |
| `data/final/product_dim.csv` | `product_id` | Dimensión canónica de producto. |
| `data/final/customer_dim.csv` | `customer_id` | Dimensión de cliente con reglas de región. |
| `data/final/ventas_mensuales.csv` | Mes | Tendencia de ventas, beneficio y pedidos. |
| `data/final/rendimiento_regional.csv` | Región | Comparación regional. |
| `data/final/rendimiento_segmento.csv` | Segmento comercial | Comparación Consumer/Corporate/Home Office. |
| `data/final/rentabilidad_categoria.csv` | Categoría | Rentabilidad por categoría. |
| `data/final/rentabilidad_subcategoria.csv` | Categoría + subcategoría | Detalle de márgenes. |
| `data/final/rentabilidad_producto.csv` | `product_id` | Rentabilidad por producto con nombre canónico. |
| `data/final/analisis_descuentos.csv` | Rango de descuento | Líneas, ventas, beneficio y margen. |
| `data/final/modelo_descuentos.csv` | Modelo + término | Coeficientes observacionales e intervalos. |
| `data/final/customer_rfm.csv` | `customer_id` | RFM, beneficio y flags de valor. |
| `data/final/customer_value_summary.csv` | Alto/bajo Monetary | Comparación agregada de clientes. |
| `data/final/high_value_customers.csv` | `customer_id` | Cuartil superior de Monetary. |
| `data/final/customer_segments.csv` | `customer_id` | Cluster, coordenadas PCA y RFM. |
| `data/final/cluster_profiles.csv` | Cluster | Perfil agregado de cada cluster. |
| `data/final/kmeans_evaluation.csv` | `k` | Inertia, silhouette y estabilidad. |

Los CSV se generan al ejecutar el pipeline y se excluyen de Git. Usa rutas relativas al repositorio o configura las rutas en Power BI Desktop.

## Claves y reglas

- `customer_id` es único en `customer_rfm.csv`, `customer_segments.csv` y `customer_dim.csv`.
- `product_id` es único en `product_dim.csv` y en `rentabilidad_producto.csv`.
- `order_id` identifica pedidos; `row_id` identifica líneas y no debe usarse como clave de negocio.
- `region` del detalle es un atributo de pedido. Para atributos de cliente usa `primary_region`, `last_region` o `region_count` de `customer_dim.csv`, y documenta la regla elegida.
- `reference_date` documenta la fecha de cálculo RFM. No la mezcles con `order_date`.
- No combines agregados de distinto grano (cliente, pedido, mes) sin una relación explícita; duplicarías ventas.

## Modelo recomendado

- Tabla de hechos: `superstore_clean` a grano de línea de pedido.
- Dimensiones: `product_dim`, `customer_dim` y una tabla calendario relacionada con `order_date`.
- Tablas agregadas de cliente: RFM y clusters, relacionadas por `customer_id`, solo para páginas de cliente.
- Tablas agregadas comerciales: usar en visuales independientes o mediante relaciones por la dimensión correspondiente.

## Medidas

- **Ventas:** suma de `sales`.
- **Beneficio:** suma de `profit`.
- **Margen agregado:** beneficio dividido entre ventas; nunca promedio simple de márgenes de fila.
- **Pedidos:** conteo distinto de `order_id`.
- **Clientes:** conteo distinto de `customer_id`.
- **Valor medio por pedido:** ventas divididas entre pedidos distintos.
- **Participación de alto valor:** ventas del grupo alto divididas entre ventas totales.

No interpretar el volumen de ventas como rentabilidad. Las métricas de descuento son descriptivas y no prueban causalidad.

## Páginas previstas

1. **Resumen ejecutivo:** ventas, beneficio, margen, pedidos, tendencia temporal y región.
2. **Desempeño comercial:** categoría/subcategoría, rentabilidad de productos y distribución regional.
3. **Clientes:** frecuencia, valor monetario, beneficio por cliente y distribución RFM.
4. **Segmentación:** tamaño de cluster, perfiles RFM, ventas y beneficio comparados.
5. **Descuentos:** beneficio por rango y coeficientes del modelo, con advertencia de asociación.

Documenta filtros, fecha de referencia RFM, regla de región, origen de datos y fecha de actualización en el propio informe.
