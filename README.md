# Superstore Customer Intelligence

**Analítica comercial · ETL · RFM · Segmentación de clientes · Business Intelligence**

Proyecto de analítica observacional sobre el dataset público Superstore. El objetivo es separar ventas de beneficio, medir el valor de cada cliente con RFM y construir segmentos descriptivos con K-Means. La lógica reutilizable vive en el paquete `src/superstore/`; los notebooks son una capa de narrativa y revisión, no la implementación del pipeline.

## Objetivo y alcance

- Separar ventas (`sales`) de beneficio (`profit`): volumen de compra no equivale a rentabilidad.
- Calcular RFM por cliente: recencia en días, frecuencia como pedidos distintos y valor monetario como ventas acumuladas.
- Mantener el beneficio acumulado por cliente como dimensión adicional, no como sustituto de Monetary.
- Describir asociaciones de descuento de forma observacional; no atribuir causalidad.
- No estimar abandono: el dataset no identifica clientes que hayan dejado de comprar definitivamente.
- Generar tablas exportables a Power BI. El archivo `.pbix` se construirá en una etapa posterior.

## Arquitectura

```text
data/raw/                  CSV fuente (no versionado)
        │
        ▼
superstore.ingest          KaggleHub o copia local
        │
        ▼
superstore.etl             limpieza, validaciones y dimensiones
        │
        ├── metrics        agregaciones, descuentos y modelos
        ├── rfm            métricas por cliente y alto valor
        └── segmentation   K-Means, PCA y estabilidad
        │
        ▼
superstore.reporting       metrics.json + informes
        │
        ▼
data/processed, data/final, reports/figures
```

| Módulo | Responsabilidad |
|---|---|
| `config.py` | Rutas, parámetros y variables de entorno. |
| `ingest.py` | Descarga con KaggleHub o reutilización de la copia local. |
| `io.py` | Lectura, escritura atómica, hashes y manifiesto de ejecución. |
| `etl.py` | Normalización, limpieza, contratos y dimensiones. |
| `metrics.py` | Agregaciones comerciales, descuentos y regresión. |
| `rfm.py` | RFM, umbral de alto valor y resumen de cliente. |
| `segmentation.py` | `log1p`, escalado, K-Means, PCA y persistencia. |
| `plotting.py` | Figuras reutilizables con Seaborn. |
| `reporting.py` | `metrics.json`, resumen ejecutivo y tabla de métricas. |
| `pipeline.py` | Orquestación y CLI. |

## Inicio rápido

Requiere Python 3.11 o superior.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` instala el paquete en modo editable con las dependencias de desarrollo y las restricciones de `constraints.txt`.

### Pipeline completo

```bash
python -m superstore.pipeline
```

Si `data/raw/Sample - Superstore.csv` ya existe, se reutiliza. En caso contrario se descarga el dataset público con KaggleHub. Para ejecutar sin red:

```bash
python -m superstore.pipeline --offline
```

Opciones útiles:

```bash
python -m superstore.pipeline --skip-figures
python -m superstore.pipeline --reference-date 2017-12-31
python -m superstore.pipeline --k-min 2 --k-max 8
python -m superstore.pipeline --help
```

También está disponible el comando `superstore-pipeline` tras la instalación editable.

### Notebooks

Los notebooks de `notebooks/` importan el paquete y muestran los resultados. Se ejecutan en orden, después de instalar el proyecto:

1. `01_data_quality.ipynb`: ingesta, ETL, validaciones y dimensiones.
2. `02_exploratory_analysis.ipynb`: desempeño comercial y descuentos.
3. `03_customer_analytics.ipynb`: RFM y valor de cliente.
4. `04_customer_segmentation.ipynb`: K-Means, PCA, estabilidad y perfiles.

Los notebooks se versionan con outputs y execution counts para que los resultados, tablas y gráficos puedan revisarse sin re-ejecutarlos. Consulta la [`guía de los notebooks`](notebooks/guia.md) para entender el flujo, las tablas y la lectura de cada figura.

## Decisiones de datos

- **Duplicados de negocio:** se deduplica con todas las columnas salvo `row_id`, porque `row_id` es un sustituto único. La fuente tiene una fila duplicada real (`row_id` 3406/3407).
- **Código postal:** se conserva como texto de 5 dígitos (`"06824"`, no `6824`). Es un identificador, no una medida.
- **Productos:** `product_id` es la clave autoritativa. `product_dim.csv` fija un nombre canónico (el más frecuente) y expone `name_variants` para auditar la fuente.
- **Región del cliente:** `region` es un atributo de pedido y no es estable por cliente. `customer_dim.csv` expone `primary_region` (moda), `last_region` (último pedido) y `region_count`; el consumidor debe elegir y documentar la regla.
- **Beneficio negativo:** es válido y se conserva. No se elimina ni se imputa.
- **Fechas:** `order_date` y `ship_date` se validan; no se permiten envíos anteriores al pedido.

## Salidas generadas

| Ruta | Contenido |
|---|---|
| `data/processed/superstore_clean.csv` | Detalle limpio y deduplicado. |
| `data/final/resumen_calidad.csv` | Indicadores de calidad del ETL. |
| `data/final/product_dim.csv` | Dimensión de producto con nombre canónico. |
| `data/final/customer_dim.csv` | Dimensión de cliente con reglas de región. |
| `data/final/*.csv` | Agregados comerciales, RFM, clusters y modelos. |
| `data/final/models/segmentation.joblib` | Scaler, K-Means y PCA para scoring. |
| `reports/metrics.json` | Métricas completas de la ejecución. |
| `reports/executive_summary.md` | Resumen ejecutivo generado. |
| `reports/metrics.md` | Tabla compacta de métricas. |
| `reports/run_manifest.json` | Hashes, versiones y trazabilidad. |
| `reports/figures/*.png` | Visualizaciones. |

Los CSV, figuras y modelos están excluidos de Git. Los informes agregados (`reports/metrics.json`, `reports/metrics.md` y `reports/executive_summary.md`) se generan desde el pipeline y no se editan a mano; puedes versionarlos como evidencia de la última ejecución.

## Verificación local

```bash
pytest
ruff check src tests notebooks
ruff format --check src tests notebooks
```

La integración continua ejecuta lint, formato, verificación de la CLI y pruebas con cobertura en Python 3.11–3.13. No descarga datos de Kaggle: las pruebas usan un dataset sintético y el modo `--offline`.

## Limitaciones

El análisis es observacional y cubre únicamente el período del dataset. La recencia depende de una fecha de referencia explícita y no existe una etiqueta de abandono. Los clusters son perfiles estadísticos, no segmentos permanentes ni predicciones. Las asociaciones de descuento no autorizan conclusiones causales.

## Informes y documentación

- [Changelog](CHANGELOG.md)
- [Guía de los notebooks](notebooks/guia.md)
- [Documentación técnica](reports/technical_documentation.md)
- [Resumen ejecutivo generado](reports/executive_summary.md)
- [Métricas de la ejecución](reports/metrics.json)
- [Especificación de Power BI](dashboard/README.md)
- [Atribución de datos](NOTICE.md)

## Atribución

Dataset: [Superstore Dataset Final](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) de `vivek468` en Kaggle. Consulta `NOTICE.md` para los términos de uso de los datos.
