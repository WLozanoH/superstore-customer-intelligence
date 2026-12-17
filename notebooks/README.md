# Notebooks (`notebooks/`)

Los notebooks son la **capa de narrativa y revisión** del análisis. No implementan el ETL, las métricas ni la segmentación: importan el paquete `src/superstore/` para que los resultados sean idénticos a los del pipeline. Se versionan con outputs y execution counts para que las tablas y figuras puedan revisarse sin re-ejecutarlos.

La guía detallada en español de cada bloque, figura y criterio de lectura está en [`guia.md`](guia.md). Este README resume el propósito analítico, el orden de uso y los hallazgos principales.

## Orden de ejecución y dependencias

Ejecutar en orden desde la raíz del repositorio. Cada notebook consume lo que produce el anterior:

| Notebook | Objetivo analítico | Entrada principal | Salidas principales |
|---|---|---|---|
| [`01_data_quality.ipynb`](01_data_quality.ipynb) | Ingesta, inspección del esquema, limpieza, validaciones, deduplicación y dimensiones. | `data/raw/Sample - Superstore.csv` | `data/processed/superstore_clean.csv`, `product_dim.csv`, `customer_dim.csv`, `resumen_calidad.csv` |
| [`02_exploratory_analysis.ipynb`](02_exploratory_analysis.ipynb) | Desempeño comercial por tiempo, región, segmento, categoría, subcategoría y producto; análisis observacional de descuentos y modelos OLS agrupados por pedido. | Dataset limpio + `product_dim.csv` | Tablas agregadas en `data/final/`, figuras en `reports/figures/` |
| [`03_customer_analytics.ipynb`](03_customer_analytics.ipynb) | Construcción de RFM por cliente, separación de beneficio, umbral de alto valor y concentración de ingresos. | Dataset limpio | `customer_rfm.csv`, `customer_value_summary.csv`, `high_value_customers.csv`, figuras |
| [`04_customer_segmentation.ipynb`](04_customer_segmentation.ipynb) | Evaluación de `k`, K-Means sobre RFM transformado, PCA, perfiles de cluster y persistencia del modelo. | `customer_rfm.csv` | `kmeans_evaluation.csv`, `customer_segments.csv`, `cluster_profiles.csv`, `segmentation.joblib`, figuras |

```text
CSV fuente
   │
   ▼
01 · calidad y dimensiones ──► dataset limpio
   │
   ├──► 02 · métricas comerciales y descuentos
   ├──► 03 · RFM por cliente
   └──► 04 · segmentación K-Means
```

La lógica canónica del paquete se ejecuta completa con `python -m superstore.pipeline`; los notebooks permiten revisar bloque a bloque el mismo flujo.

## Cómo abrirlos y regenerar outputs

Requisitos: proyecto instalado en modo editable (`pip install -r requirements.txt`) y Jupyter disponible (`pip install -e ".[dev]"`).

```bash
jupyter notebook
```

o desde la raíz del repositorio:

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_quality.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_exploratory_analysis.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_customer_analytics.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/04_customer_segmentation.ipynb
```

Si el kernel se inicia en `notebooks/`, el notebook 01 ajusta la raíz automáticamente; los demás usan `load_settings()`, que descubre la raíz por `pyproject.toml`. Las figuras se guardan en `reports/figures/` (ignorado por Git); las copias incluidas en la documentación están en `docs/images/`.

## Hallazgos principales documentados en los notebooks

### 01 · Calidad de datos

El dataset crudo tiene 9,994 filas. La deduplicación por clave de negocio (todas las columnas excepto `row_id`) elimina **1 duplicado real**, dejando **9,993 líneas** para análisis. Se mantienen 793 clientes, 5,009 pedidos y 1,862 productos. El código postal se conserva como texto de 5 dígitos y el beneficio negativo se mantiene como valor válido.

### 02 · Desempeño comercial y descuentos

- Ventas totales: **US$ 2,296,919.49**; beneficio: **US$ 286,409.08**; margen agregado: **12.47 %**.
- Furniture vende US$ 741,718.42 (32.29 % de las ventas) pero solo aporta 2.49 % de margen; **Tables** acumula −US$ 17,725.48.
- Technology lidera rentabilidad (US$ 145,454.95; 17.40 % de margen) y Office Supplies mantiene 17.04 %.
- Central tiene el menor margen regional (7.92 %) frente a West (14.94 %).
- **Descuentos:** la correlación de Spearman entre descuento y beneficio por línea es −0.543; el modelo principal estima −US$ 249.67 de beneficio por unidad de descuento (IC 95 %: −US$ 284.52 a −US$ 214.82; errores agrupados por pedido; R² = 0.057). Es una **asociación observacional, no causal**.

![Tendencia mensual de ventas y beneficio](../docs/images/executive-summary/monthly-sales-profit-trend.png)

*Ventas y beneficio mes a mes: detecta meses de ventas altas con beneficio bajo o negativo.*

![Rendimiento regional](../docs/images/executive-summary/regional-performance.png)

*Comparación de ventas y beneficio por región; volumen y rentabilidad no van de la mano.*

![Extremos de beneficio por subcategoría](../docs/images/analysis/subcategory-profit-extremes.png)

*Subcategorías con mayor y menor beneficio acumulado; las barras negativas son candidatas a revisión.*

![Descuentos y beneficio](../docs/images/analysis/discounts-and-profit.png)

*Beneficio acumulado por rango de descuento y distribución del beneficio por línea.*

![Ventas por segmento](../docs/images/analysis/segment-sales.png)

*Qué segmento comercial concentra el volumen de ventas.*

### 03 · Analítica de clientes y RFM

- **199 clientes de alto valor (25.09 %)** concentran **55.12 % de las ventas** y **65.59 % del beneficio**.
- Compran con más frecuencia (7.89 vs 5.79 pedidos de media) y tienen un ticket acumulado medio de US$ 6,362.66 frente a US$ 1,735.27.
- **155 clientes (19.55 %)** tienen beneficio acumulado negativo; 26 de ellos pertenecen al cuartil superior de ventas. Vender mucho no equivale a ser rentable.

![Distribución de recencia y frecuencia](../docs/images/analysis/recency-frequency-distribution.png)

*Distribución de recencia (con mediana) y número de pedidos por cliente.*

![Ventas frente a beneficio por cliente](../docs/images/analysis/customer-sales-vs-profit.png)

*Dispersión de ventas vs beneficio por cliente; la línea en cero separa clientes rentables de los que no lo son.*

### 04 · Segmentación con K-Means

- `k = 2` maximiza silhouette (**0.350**) entre `k = 2..8`, con estabilidad bootstrap **ARI 0.917** y **87.50 %** de varianza explicada por dos componentes PCA.
- **Cluster 0 (284 clientes, 35.81 %):** recencia media 272.1 días, frecuencia media 4.01, ventas medias US$ 1,184.47, margen 9.87 %.
- **Cluster 1 (509 clientes, 64.19 %):** recencia media 78.4 días, frecuencia media 7.61, ventas medias US$ 3,851.73, margen 12.91 %; concentra el 85.35 % de las ventas.
- Los clusters son **perfiles descriptivos**, no predicciones de abandono ni segmentos permanentes.

![Evaluación de K-Means](../docs/images/analysis/kmeans-evaluation.png)

*Inertia y silhouette por `k`; la marca vertical señala el `k` seleccionado.*

![Clusters en el espacio PCA](../docs/images/analysis/clusters-pca.png)

*Proyección de clientes en dos componentes principales, coloreados por cluster.*

![Perfil de los clusters](../docs/images/analysis/cluster-profiles.png)

*Tamaño, ventas y margen agregado de cada cluster.*

## Catálogo de figuras

Todas las figuras se generan con `superstore.plotting` (tema uniforme de Seaborn, paletas consistentes, formato monetario y anotaciones). La copia versionada para la documentación está en `docs/images/`.

| Figura en `reports/figures/` | Notebook | Copia en documentación |
|---|---|---|
| `tendencia_ventas_beneficio.png` | 02 | `docs/images/executive-summary/monthly-sales-profit-trend.png` |
| `rendimiento_regional.png` | 02 | `docs/images/executive-summary/regional-performance.png` |
| `ventas_por_segmento.png` | 02 | `docs/images/analysis/segment-sales.png` |
| `beneficio_subcategorias_extremos.png` | 02 | `docs/images/analysis/subcategory-profit-extremes.png` |
| `descuentos_y_beneficio.png` | 02 | `docs/images/analysis/discounts-and-profit.png` |
| `distribucion_recencia_frecuencia.png` | 03 | `docs/images/analysis/recency-frequency-distribution.png` |
| `ventas_beneficio_por_cliente.png` | 03 | `docs/images/analysis/customer-sales-vs-profit.png` |
| `evaluacion_kmeans.png` | 04 | `docs/images/analysis/kmeans-evaluation.png` |
| `clusters_pca.png` | 04 | `docs/images/analysis/clusters-pca.png` |
| `perfil_clusters.png` | 04 | `docs/images/analysis/cluster-profiles.png` |

## Límites de lectura

El análisis es observacional y cubre solo 2014–2017. La recencia depende de una fecha de referencia explícita; no existe etiqueta de abandono. Los clusters no son segmentos permanentes ni predicen comportamiento futuro. Las asociaciones de descuento no autorizan conclusiones causales. Revisa [`guia.md`](guia.md) para el detalle de cada decisión de datos.
