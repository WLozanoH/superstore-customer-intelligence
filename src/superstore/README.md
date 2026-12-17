# Paquete `src/superstore/`

Lógica reutilizable del proyecto. Los notebooks y el informe de Power BI consumen sus resultados; el pipeline completo se ejecuta sin abrir Jupyter con `python -m superstore.pipeline`.

## Responsabilidad dentro del proyecto

El paquete transforma el CSV crudo de Superstore en tablas analíticas validadas, métricas de negocio, RFM, segmentos y un modelo persistido, y genera los informes derivados de esas métricas. La regla de diseño es que **las cifras no se escriben a mano**: `reports/metrics.json` es la fuente de verdad de cada ejecución y `reports/executive_summary.md` / `metrics.md` se renderizan desde ese archivo.

```text
data/raw (CSV cp1252)
   └─ ingest → etl (limpieza, contratos, dimensiones)
                 ├─ metrics      → agregados, descuentos, OLS agrupados
                 ├─ rfm          → customer_rfm, alto valor, resumen
                 ├─ segmentation → K-Means, PCA, estabilidad, joblib
                 └─ plotting     → reports/figures/*.png
                       └─ reporting → metrics.json + informes
                       └─ io        → run_manifest.json (hashes, versiones, commit)
```

## Módulos

| Módulo | Responsabilidad | Entradas principales | Salidas principales |
|---|---|---|---|
| `config.py` | Configuración inmutable, rutas, descubrimiento de raíz y variables de entorno. | Raíz del proyecto, variables `SUPERSTORE_*` | Instancia `Settings` |
| `ingest.py` | Garantiza el CSV fuente: reutiliza `data/raw/` o descarga con KaggleHub. | `Settings`, modo `offline` | Ruta del CSV fuente |
| `io.py` | Lectura tipada, escritura atómica, SHA-256, versión de paquetes, commit y manifiesto. | DataFrames / JSON / rutas | Archivos escritos, `run_manifest.json` |
| `etl.py` | Normaliza columnas, valida contratos, deduplica por clave de negocio y construye dimensiones. | CSV crudo como DataFrame | Dataset limpio + reporte de calidad + `product_dim` + `customer_dim` |
| `metrics.py` | Agregados comerciales, rentabilidad por producto, descuentos, Spearman y modelos OLS con errores agrupados. | Dataset limpio, dimensión de producto | Tablas agregadas y coeficientes |
| `rfm.py` | RFM por cliente, umbral de alto valor, validaciones y resumen de valor. | Dataset limpio, fecha de referencia | `customer_rfm`, resumen de valor, clientes de alto valor |
| `segmentation.py` | `log1p` + escalado, evaluación de `k`, K-Means, PCA, perfiles, persistencia y scoring. | Tabla RFM, variables RFM | Etiquetas, perfiles, evaluación, `segmentation.joblib` |
| `plotting.py` | Figuras reutilizables con Seaborn y tema uniforme. | Tablas agregadas | PNG en `reports/figures/` |
| `reporting.py` | Renderiza resumen ejecutivo y tabla de métricas desde el payload. | `metrics.json` en memoria | `executive_summary.md`, `metrics.md` |
| `pipeline.py` | Orquesta el flujo completo y expone la CLI. | `Settings`, opciones CLI | Todas las salidas anteriores |

## API principal

### Configuración — `superstore.config`

```python
from superstore.config import load_settings

settings = load_settings()  # descubre la raíz por pyproject.toml
settings = load_settings(k_max=4)  # overrides explícitos
settings = load_settings(reference_date="2017-12-31")
```

- `discover_project_root(start)` recorre los padres buscando `pyproject.toml`.
- `Settings` es un dataclass congelado con rutas derivadas (`raw_path`, `clean_path`, `metrics_path`, `model_path`, etc.) y parámetros analíticos (`reference_date`, `high_value_quantile=0.75`, `k_min=2`, `k_max=8`, `random_state=42`, `n_init=20`, `stability_iterations=10`, `figure_dpi=300`, bins de descuento).
- Precedencia de configuración: overrides explícitos > variables de entorno > valores por defecto.
- Variables de entorno soportadas: `SUPERSTORE_DATA_DIR`, `SUPERSTORE_SOURCE_DATASET`, `SUPERSTORE_SOURCE_FILENAME`, `SUPERSTORE_ENCODING`, `SUPERSTORE_REFERENCE_DATE`, `SUPERSTORE_HIGH_VALUE_QUANTILE`, `SUPERSTORE_K_MIN`, `SUPERSTORE_K_MAX`, `SUPERSTORE_RANDOM_STATE`, `SUPERSTORE_FIGURE_DPI`.

### Ingesta e I/O — `superstore.ingest`, `superstore.io`

- `ensure_source(settings, offline=False)` devuelve la ruta del CSV; en `offline=True` falla si no existe localmente.
- `read_raw(path, encoding)` lee el CSV preservando identificadores como texto; `read_clean(path)` lee el dataset limpio con fechas y código postal tipados.
- `write_csv(data, path)` y `write_json(payload, path)` escriben de forma atómica para no dejar archivos parciales.
- `sha256_file`, `git_commit`, `package_versions`, `utc_timestamp`, `jsonable` y `build_manifest` alimentan la trazabilidad de la ejecución.

### ETL y dimensiones — `superstore.etl`

```python
from superstore.io import read_raw
from superstore.etl import (
    clean_superstore,
    build_quality_summary,
    build_product_dimension,
    build_customer_dimension,
)

raw = read_raw(settings.raw_path, encoding=settings.encoding)
clean, report = clean_superstore(raw)
quality = build_quality_summary(report)
product_dim = build_product_dimension(clean)
customer_dim = build_customer_dimension(clean)
```

- `normalize_columns(data)` pasa los nombres a `snake_case` y detecta colisiones.
- `normalize_postal_code(series)` deja el código postal como texto de 5 dígitos.
- `clean_superstore(raw)` devuelve `(clean, report)`; valida columnas obligatorias, fechas, `ship_date >= order_date`, ventas no negativas, cantidades positivas, descuentos en `[0, 1]`, nulos críticos, consistencia de claves y unicidad de `row_id`. Deduplica usando todas las columnas **excepto `row_id`**.
- `build_product_dimension(data)` fija un nombre canónico por `product_id` (el más frecuente, desempate alfabético) y expone `name_variants`.
- `build_customer_dimension(data)` expone `primary_region` (moda), `last_region`, `region_count`, ciudad/estado/código postal principales, pedidos y fechas de primera/última compra.
- `assert_unique_key(data, key, name)` falla si la clave no es única.

### Métricas comerciales y descuentos — `superstore.metrics`

```python
from superstore.metrics import (
    overall_metrics,
    monthly_summary,
    performance_summary,
    product_profitability,
    discount_summary,
    spearman_association,
    fit_discount_models,
)

overall = overall_metrics(clean)
monthly = monthly_summary(clean)
regional = performance_summary(clean, ["region"])
subcategory = performance_summary(clean, ["category", "sub_category"])
products = product_profitability(clean, product_dim)
discounts = discount_summary(clean, settings.discount_bins, settings.discount_labels)
spearman = spearman_association(clean)
models = fit_discount_models(clean)
```

- El margen agregado es siempre `profit / sales`, nunca el promedio simple de márgenes por fila.
- `product_profitability` une el detalle con `product_dim` validando la relación `one_to_one`.
- `spearman_association` devuelve `rho` y `p_value`; `format_p_value` evita presentar underflow como cero exacto.
- `fit_discount_models` estima dos OLS con errores estándar agrupados por `order_id`: principal (`profit ~ discount + region + category + order_year`) y sensibilidad (añade `sales`). Son asociaciones observacionales, no efectos causales.

### RFM y valor de cliente — `superstore.rfm`

```python
from superstore.rfm import (
    build_rfm,
    add_customer_flags,
    validate_rfm,
    summarize_customer_value,
    select_high_value,
    high_value_metrics,
)

rfm = build_rfm(clean, reference_date=settings.reference_date)
rfm = add_customer_flags(
    rfm,
    high_value_quantile=settings.high_value_quantile,
    reference_date=settings.reference_date,
)
validate_rfm(rfm)
high_value = select_high_value(rfm)
concentration = high_value_metrics(rfm)
```

- `recency` = días desde `last_order_date` hasta la fecha de referencia; si es `None`, se usa `max(order_date) + 1 día`.
- `frequency` = número de `order_id` distintos; `monetary` = suma de ventas; `profit` se conserva separado.
- `high_monetary` marca el cuantil superior de `monetary`; `positive_profit` marca `profit > 0`.
- Las validaciones rechazan claves duplicadas, nulos, recencia negativa y frecuencia no positiva.

### Segmentación — `superstore.segmentation`

```python
from superstore.segmentation import (
    prepare_features,
    evaluate_k,
    select_best_k,
    fit_segmentation,
    profile_clusters,
    save_segmentation_artifacts,
    load_segmentation_artifacts,
    predict_clusters,
)

features, scaler, _ = prepare_features(rfm, settings.rfm_variables)
evaluation = evaluate_k(features, k_min=settings.k_min, k_max=settings.k_max)
k = select_best_k(evaluation)
segments, artifacts, pca_variance = fit_segmentation(rfm, features, k=k)
artifacts["scaler"] = scaler
profiles = profile_clusters(segments)
save_segmentation_artifacts(artifacts, settings.model_path)

# Scoring de clientes nuevos con el artefacto guardado
artifacts = load_segmentation_artifacts(settings.model_path)
scored = predict_clusters(new_rfm, artifacts)
```

- `prepare_features`: `log1p` sobre RFM + `StandardScaler`.
- `evaluate_k`: inertia, silhouette y estabilidad bootstrap (ARI) para cada `k`.
- `select_best_k`: maximiza silhouette, desempata por estabilidad y simplicidad.
- `fit_segmentation`: K-Means, asignación de clusters y PCA de 2 componentes.
- `profile_clusters`: tamaño, RFM medio/mediano, ventas, beneficio, margen agregado y participación de alto valor/beneficio positivo.
- `predict_clusters` usa el mismo `scaler` y `kmeans` persistidos para asignar cluster y coordenadas PCA a nuevos clientes.

### Visualización e informes — `superstore.plotting`, `superstore.reporting`

- Diez funciones `plot_*` generan las figuras de `reports/figures/` con tema y paletas uniformes: tendencia mensual, rendimiento regional, ventas por segmento, extremos de subcategorías, descuentos, recencia/frecuencia, valor del cliente, evaluación de K-Means, PCA y perfiles de cluster.
- `render_executive_summary(payload)` y `render_metrics_markdown(payload)` construyen el texto desde el payload; `write_reports(payload, reports_dir)` escribe ambos archivos.

## Ejecución

Instalación editable (requiere Python 3.11+):

```bash
pip install -r requirements.txt
# alternativa: pip install -e ".[dev]" -c constraints.txt
```

Pipeline completo y comando de consola:

```bash
python -m superstore.pipeline
superstore-pipeline --help
```

Opciones CLI (`pipeline.py`):

| Opción | Efecto |
|---|---|
| `--project-root PATH` | Fija la raíz del proyecto en vez de descubrirla. |
| `--offline` | No descarga datos; exige `data/raw/Sample - Superstore.csv`. |
| `--skip-figures` | Omite la generación de figuras. |
| `--reference-date YYYY-MM-DD` | Fecha de referencia para recencia RFM. |
| `--k-min N`, `--k-max N` | Rango de `k` evaluado por K-Means. |

`run_pipeline(settings=None, *, offline=False, make_figures=True)` devuelve el mismo `payload` que se guarda en `reports/metrics.json` y escribe, además, `reports/run_manifest.json` con hashes de entrada/salida, versiones de dependencias y commit.

## Dependencias

Definidas en `pyproject.toml`: `pandas`, `numpy`, `scipy`, `statsmodels`, `scikit-learn`, `joblib`, `matplotlib`, `seaborn` y `kagglehub`. Desarrollo: `pytest`, `pytest-cov`, `ruff`, `pre-commit`, `jupyterlab`, `ipykernel`. Las versiones validadas están restringidas en `constraints.txt`.

## Salidas que produce

| Salida | Origen |
|---|---|
| `data/processed/superstore_clean.csv` | `etl.clean_superstore` |
| `data/final/resumen_calidad.csv`, `product_dim.csv`, `customer_dim.csv` | `etl` |
| `data/final/ventas_mensuales.csv`, `rendimiento_*.csv`, `rentabilidad_*.csv` | `metrics` |
| `data/final/analisis_descuentos.csv`, `modelo_descuentos.csv` | `metrics` |
| `data/final/customer_rfm.csv`, `customer_value_summary.csv`, `high_value_customers.csv` | `rfm` |
| `data/final/kmeans_evaluation.csv`, `customer_segments.csv`, `cluster_profiles.csv` | `segmentation` |
| `data/final/models/segmentation.joblib` | `segmentation` |
| `reports/metrics.json`, `executive_summary.md`, `metrics.md`, `run_manifest.json` | `reporting` / `io` |
| `reports/figures/*.png` | `plotting` |

Los CSV, figuras y modelos están excluidos de Git; se regeneran con el pipeline. La documentación de ejecución y verificación está en el [README principal](../../README.md).
