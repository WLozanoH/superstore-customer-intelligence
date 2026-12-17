# `src/superstore`

Paquete Python con la lógica reutilizable del proyecto. Los notebooks de `notebooks/` son la capa de narrativa y presentación; no contienen la implementación de las transformaciones.

Consulta la documentación técnica detallada del paquete en [`src/superstore/README.md`](superstore/README.md): API pública, entradas/salidas, ejemplos de uso y relación con el pipeline.

## Módulos

| Módulo | Responsabilidad |
|---|---|
| `config.py` | Rutas, parámetros, variables de entorno y descubrimiento de la raíz. |
| `ingest.py` | Descarga con KaggleHub o reutilización de la copia local. |
| `io.py` | Lectura, escritura atómica, hashes y manifiesto de ejecución. |
| `etl.py` | Normalización, limpieza, validaciones y dimensiones de producto/cliente. |
| `metrics.py` | Agregaciones comerciales, descuentos y modelos observacionales. |
| `rfm.py` | Construcción de RFM, umbral de alto valor y resumen de cliente. |
| `segmentation.py` | `log1p`, escalado, K-Means, PCA, estabilidad y persistencia. |
| `plotting.py` | Figuras reutilizables. |
| `reporting.py` | Generación de `metrics.json` y del resumen ejecutivo. |
| `pipeline.py` | Orquestación y CLI (`python -m superstore.pipeline`). |

## Uso

```bash
pip install -e ".[dev]"
python -m superstore.pipeline
pytest
ruff check src tests notebooks
```
