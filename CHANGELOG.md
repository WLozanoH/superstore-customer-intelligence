# Changelog

Todas las versiones relevantes del proyecto se documentan en este archivo.
El formato sigue una adaptación de [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado semántico.

## [0.3.0] - 2026-12-04

Primer baseline estable de la fase analítica, previo al desarrollo del dashboard
de Power BI.

### Añadido

- Pipeline end-to-end con ingesta desde KaggleHub o copia local, ETL validado,
  métricas comerciales, RFM, segmentación K-Means y generación de informes.
- Análisis de ventas, beneficio, márgenes, regiones, segmentos, categorías,
  subcategorías, productos y descuentos.
- Métricas RFM por cliente, umbral de alto valor y tabla de clientes de alto
  valor con beneficio individual.
- Segmentación con `log1p`, escalado, evaluación de `k`, silhouette, estabilidad
  por bootstrap, PCA y perfiles de cluster.
- Manifiesto de ejecución con hashes, versiones de dependencias y commit de Git.
- Notebooks con outputs y execution counts visibles, más `notebooks/guia.md`
  con el flujo, las tablas y la lectura de cada figura.
- Especificación de Power BI en `dashboard/README.md`.
- CI con lint, formato, pruebas, cobertura y matriz de Python 3.11–3.13.

### Cambiado

- Figuras reutilizables migradas a un tema uniforme de Seaborn, con paletas
  semánticas, formato monetario y anotaciones de valores.
- Notebook 01 alineado con las decisiones del ETL: deduplicación por clave de
  negocio, código postal como texto de 5 dígitos y generación de dimensiones.
- Código de `config`, `etl`, `ingest` e `io` documentado en español.
- `figure_dpi` elevado a 300 para mejorar la legibilidad de las figuras.

### Corregido

- Notebook 01 ahora es reproducible en orden desde un clon limpio y genera
  `product_dim.csv` y `customer_dim.csv` para los notebooks siguientes.
- Prueba de integridad de notebooks actualizada para aceptar outputs
  versionados; se retiró `nbstripout` del pre-commit.
- Documentación técnica sincronizada con el versionado de outputs.

### Verificación

- `pytest -q` → 58 pruebas superadas.
- `ruff check src tests notebooks` → sin errores.
- `ruff format --check src tests notebooks` → sin cambios pendientes.
- CI de GitHub Actions en Python 3.11, 3.12 y 3.13 → en verde.

### Siguiente paso

- Construir el dashboard de Power BI sobre las tablas de `data/final/` y el
  modelo documentado en `dashboard/README.md`.
