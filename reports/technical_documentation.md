# Documentación técnica

## Arquitectura

El proyecto separa la lógica reutilizable (`src/superstore/`) de la narrativa de análisis (`notebooks/`). Los notebooks importan funciones del paquete; no contienen la implementación del ETL, de las métricas ni de la segmentación. El pipeline se puede ejecutar completo sin abrir Jupyter.

```text
ingest → etl → metrics ─┬→ reporting → metrics.json / informes
                        ├→ rfm → segmentation → modelo joblib
                        └→ plotting → reports/figures
```

| Módulo | Responsabilidad |
|---|---|
| `superstore.config` | Rutas, parámetros, descubrimiento de raíz y variables de entorno. |
| `superstore.ingest` | Descarga con KaggleHub o uso de la copia local. |
| `superstore.io` | Lectura tipada, escritura atómica, SHA-256 y manifiesto. |
| `superstore.etl` | Normalización, validaciones, deduplicación y dimensiones. |
| `superstore.metrics` | Agregados, descuentos y modelos con errores agrupados. |
| `superstore.rfm` | RFM, umbral de alto valor y resumen por cliente. |
| `superstore.segmentation` | `log1p`, escalado, K-Means, PCA, estabilidad y persistencia. |
| `superstore.plotting` | Figuras reutilizables con Seaborn. |
| `superstore.reporting` | Informes generados desde métricas, sin cifras manuales. |
| `superstore.pipeline` | Orquestación y CLI. |

## Fuente y reproducibilidad

- Fuente: dataset público `vivek468/superstore-dataset-final` de Kaggle.
- Archivo esperado: `Sample - Superstore.csv`, leído como `cp1252`.
- Descarga: `kagglehub.dataset_download(...)`; si el CSV ya existe en `data/raw/`, se reutiliza.
- El pipeline calcula SHA-256 del CSV fuente, versiones de dependencias y commit de Git.
- Cada ejecución escribe `reports/run_manifest.json` con hashes de las salidas y metadatos.
- Los CSV y figuras se escriben de forma atómica para evitar archivos parciales.
- Los CSV, figuras y modelos están excluidos de Git. Los informes agregados se pueden versionar como evidencia; los notebooks se versionan con outputs para que los resultados y gráficos sean revisables sin re-ejecutarlos.

Comandos:

```bash
python -m superstore.pipeline              # descarga si hace falta
python -m superstore.pipeline --offline    # exige el CSV local
python -m superstore.pipeline --skip-figures
```

## Calidad y ETL

El ETL normaliza columnas a `snake_case`, recorta espacios, convierte fechas y medidas, y aplica validaciones de contrato antes de exportar:

- columnas obligatorias presentes y sin colisiones tras normalizar;
- fechas válidas, `ship_date >= order_date`;
- ventas no negativas, cantidades enteras positivas y descuentos en `[0, 1]`;
- nulos en campos críticos, dimensionales y código postal;
- consistencia de `order_id` con `customer_id` y `order_date`;
- consistencia de `product_id` con `category` y `sub_category`;
- consistencia de `customer_id` con `customer_name` y `segment`;
- unicidad de `row_id` después de deduplicar.

### Duplicados de negocio

`row_id` es un sustituto único, por lo que `drop_duplicates()` sobre todas las columnas nunca elimina duplicados reales. La deduplicación usa la clave de negocio formada por todas las columnas **excepto** `row_id`. En la fuente esto elimina una fila duplicada real (`row_id` 3406/3407), pasando de 9.994 a 9.993 líneas.

### Código postal

El código postal se lee como texto y se normaliza a cinco dígitos con ceros a la izquierda (`"6824"` → `"06824"`). No se convierte a número porque perdería información y rompería análisis geográficos.

### Dimensión de producto

`product_id` es la clave autoritativa. La fuente contiene 32 identificadores con más de un nombre (337 filas). `product_dim.csv` fija un nombre canónico por producto —el más frecuente, con desempate alfabético— y conserva `name_variants` para auditar la fuente. La tabla de rentabilidad se une a esta dimensión con validación `one_to_one`.

### Dimensión de cliente

`region` es un atributo de pedido y no es estable por cliente; hay clientes con pedidos en varias regiones. `customer_dim.csv` no oculta el problema: expone `primary_region` (moda), `last_region` (último pedido), `region_count`, ciudad/estado/código postal principales, número de pedidos y fechas de primera y última compra. Cualquier consumidor debe documentar qué regla usa.

## Definiciones analíticas

- **Ventas:** suma de `sales`.
- **Beneficio:** suma de `profit`; puede ser negativo y se conserva.
- **Margen agregado:** beneficio total dividido entre ventas totales. No es el promedio simple de márgenes por fila.
- **Pedidos:** conteo distinto de `order_id`.
- **Clientes:** conteo distinto de `customer_id`.
- **Recency:** días entre la última compra del cliente y la fecha de referencia.
- **Frequency:** número de `order_id` distintos por cliente; las líneas de un mismo pedido cuentan una vez.
- **Monetary:** suma de `sales` por cliente.
- **Beneficio del cliente:** suma separada de `profit`.
- **Fecha de referencia RFM:** `max(order_date) + 1 día`, salvo que se configure `--reference-date` o `SUPERSTORE_REFERENCE_DATE`.
- **Alto valor:** clientes en el cuantil 0,75 de Monetary; el umbral se recalcula en cada ejecución.

## Descuentos y causalidad

Se calcula la correlación de Spearman entre descuento y beneficio por línea. Además se ajustan dos modelos OLS con errores estándar agrupados por `order_id`:

1. **Principal:** `profit ~ discount + región + categoría + año`, sin `sales` porque puede ser un mediador entre descuento y beneficio.
2. **Sensibilidad:** incluye `sales` para mostrar cuánto cambia la asociación.

Los modelos son observacionales. No identifican un efecto causal: producto, región, momento, cantidad y composición de la demanda pueden confundir la asociación.

## Segmentación

La segmentación usa Recency, Frequency y Monetary. El beneficio se conserva para describir los clusters, pero no se usa como variable del algoritmo ni se mezcla con Monetary.

1. `log1p` sobre las variables RFM.
2. Estandarización con `StandardScaler`.
3. K-Means para `k` entre 2 y 8, con `n_init=20` y semilla fija.
4. Evaluación con inertia, silhouette y estabilidad bootstrap (ARI).
5. Selección de `k` por silhouette, desempatando por estabilidad y simplicidad.
6. PCA de dos componentes para visualización.
7. Persistencia de scaler, K-Means y PCA en `data/final/models/segmentation.joblib`.

Los clusters son perfiles estadísticos que requieren interpretación comercial. No son segmentos permanentes ni predicen abandono.

## Resultados de la última ejecución

Estas cifras se generan en `reports/metrics.json`; el resumen ejecutivo se construye desde ese archivo.

| Indicador | Valor |
|---|---:|
| Filas fuente / limpias | 9.994 / 9.993 |
| Duplicados de negocio eliminados | 1 |
| Clientes / pedidos distintos | 793 / 5.009 |
| Ventas | $2.296.919,49 |
| Beneficio | $286.409,08 |
| Margen agregado | 12,47 % |
| Productos únicos | 1.862 |
| Período | 2014-01-03 a 2017-12-30 |

- **Alto valor:** 199 clientes (25,09 %) concentran 55,12 % de las ventas y 65,59 % del beneficio. P75 de Monetary: $3.785,28.
- **Segmentación:** `k=2`, silhouette 0,350, estabilidad ARI 0,917. PCA explica 87,5 % de la varianza en dos componentes. El cluster 1 agrupa 509 clientes; el cluster 0, 284.
- **Descuentos:** Spearman rho = -0,543 (p < 1e-300, límite numérico). El modelo principal estima -$249,67 por unidad de descuento (IC 95 %: -$284,52 a -$214,82; errores agrupados por pedido). El modelo con `sales` estima -$236,74. Son asociaciones, no efectos causales.

## Pruebas y calidad

```bash
pytest
ruff check src tests notebooks
ruff format --check src tests notebooks
```

Las pruebas cubren:

- contratos del ETL, deduplicación, código postal y dimensiones;
- métricas RFM, alto valor y validaciones;
- agregados comerciales, descuentos y modelos;
- segmentación, estabilidad, persistencia y scoring;
- lectura/escritura atómica, hashes y manifiesto;
- configuración y descubrimiento de raíz;
- pipeline completo de extremo a extremo con un dataset sintético y modo offline;
- estructura de los notebooks, sin outputs y usando el paquete.

La integración continua ejecuta lint, formato, `--help` de la CLI y pruebas con cobertura en Python 3.11–3.13. No descarga datos de Kaggle.

## Power BI

El dashboard está implementado como proyecto Power BI (`.pbip`) en `power_bi/`. La documentación operativa —páginas, KPIs, filtros, modelo, validación 52/52 y checklist de capturas— está en [`power_bi/README.md`](../power_bi/README.md); `dashboard/README.md` conserva el contrato de datos original.
