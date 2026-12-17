# Pruebas (`tests/`)

Suite de pruebas con `pytest` que valida los contratos del ETL, las métricas de negocio, RFM, segmentación, persistencia del modelo, salidas del pipeline, configuración y estructura de los notebooks. No depende de Kaggle ni de la red: usa un dataset sintético y el modo `--offline`.

## Ejecución

Requisitos: entorno instalado en modo editable (`pip install -r requirements.txt` o `pip install -e ".[dev]" -c constraints.txt`).

```bash
# Suite completa
pytest

# Con cobertura y umbral mínimo del 80 % (igual que CI)
pytest --cov=superstore --cov-report=term-missing --cov-fail-under=80

# Un archivo o una prueba concreta
pytest tests/test_etl.py
pytest tests/test_contracts.py::test_pipeline_end_to_end
```

Lint y formato (también se aplican a los notebooks):

```bash
ruff check src tests notebooks
ruff format --check src tests notebooks
```

## Cobertura por archivo

| Archivo | Qué valida |
|---|---|
| `conftest.py` | Fixtures compartidas: `sample_raw` (8 clientes, 16 pedidos y 1 duplicado de negocio), `clean_sample`, `rfm_sample` y `project_settings` (proyecto temporal con `k_max=4`, 2 iteraciones de estabilidad y DPI reducido). |
| `test_config.py` | Descubrimiento de la raíz desde subdirectorios, rutas derivadas de `Settings`, `with_data_dir`, lectura de variables de entorno y overrides explícitos. |
| `test_etl.py` | Normalización de columnas y detección de colisiones, código postal como texto con ceros, deduplicación por clave de negocio, rechazo de ventas negativas/descuentos inválidos/faltantes de columnas, dimensión canónica de producto, regla de región en `customer_dim` y resumen de calidad. |
| `test_metrics.py` | Indicadores generales, serie mensual, rendimiento por región, rentabilidad por producto con dimensión canónica, rangos de descuento, formato de p-valores, Spearman y modelos OLS con intervalos de confianza. |
| `test_rfm.py` | Frecuencia por pedidos distintos, separación de `profit`, fecha de referencia por defecto, rechazo de entradas inválidas, flags de alto valor y beneficio positivo, unicidad de `customer_id` y resumen de concentración. |
| `test_segmentation.py` | `log1p` + escalado, rechazo de variables faltantes, evaluación de `k` con silhouette/ARI, selección del mejor `k`, ajuste y perfiles de clusters, validaciones de tamaño mínimo y guardado/carga/scoring con `joblib`. |
| `test_io.py` | Lectura cruda preservando identificadores como texto, escritura atómica de CSV/JSON, SHA-256, conversión JSON de tipos NumPy/fechas y manifiesto con hashes de fuente y salidas. |
| `test_plotting.py` | Las diez funciones de visualización escriben archivos PNG válidos. |
| `test_notebooks.py` | Los notebooks tienen código válido, outputs renderizados y usan el paquete `superstore` en lugar de reimplementar la lógica. |
| `test_contracts.py` | Pipeline completo de extremo a extremo con datos sintéticos (`--offline`) y fallo explícito cuando falta el CSV fuente en modo offline. |

## Convenciones y notas

- Las pruebas que escriben archivos usan `tmp_path` o `project_settings`, nunca el directorio real del repositorio.
- `MPLBACKEND=Agg` se fija en `conftest.py` para ejecutar gráficos sin ventana.
- `pyproject.toml` trata `FutureWarning` y `DeprecationWarning` como errores, con `--strict-markers` activado.
- La cobertura se mide sobre `superstore` con ramas (`branch = true`) y `fail_under = 80`.
- La CI (`.github/workflows/ci.yml`) ejecuta lint, formato, `python -m superstore.pipeline --help` y la suite con cobertura en Python 3.11, 3.12 y 3.13.

## Resultado local de referencia

La última ejecución local verificada en este repositorio devuelve **58 pruebas superadas** (`pytest -q`) y `ruff check src tests notebooks` sin errores. Vuelve a ejecutar la suite después de cambiar `src/superstore/`, los notebooks o los contratos de datos.
