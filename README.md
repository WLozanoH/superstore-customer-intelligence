# Superstore Customer Intelligence

**End-to-End Data Analytics · ETL · Customer Segmentation · Business Intelligence**

Proyecto de analítica observacional para evaluar ventas y beneficios, estudiar el comportamiento de compra y construir segmentos de clientes con RFM y K-Means. El trabajo analítico y sus funciones viven en notebooks; no se crea un pipeline de producción en archivos `.py`.

## Objetivo y alcance

- Separar ventas (`Sales`) de beneficios (`Profit`): volumen de compra no equivale a rentabilidad.
- Medir RFM por cliente: recencia en días, frecuencia como pedidos distintos y valor monetario como ventas acumuladas.
- Mantener el beneficio acumulado por cliente como dimensión adicional, no como sustituto de Monetary.
- Describir asociaciones de forma observacional; no atribuir causalidad a los descuentos.
- No estimar abandono: el dataset no identifica clientes que hayan dejado de comprar definitivamente.
- Preparar tablas exportables a Power BI. El archivo `.pbix` se construirá en una etapa posterior.

## Tecnología

Python, Pandas, NumPy, SciPy, Statsmodels, scikit-learn, Matplotlib, Seaborn, KaggleHub, Jupyter, Pytest y Ruff. No se usa una base de datos.

## Inicio rápido

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
jupyter lab
```

Abre los notebooks desde la raíz del repositorio y ejecútalos en orden. El primer notebook descarga el dataset público `vivek468/superstore-dataset-final` con KaggleHub. No guardes credenciales de Kaggle en el repositorio; si Kaggle solicita autenticación en tu entorno, configúrala fuera de este proyecto.

## Flujo de trabajo

1. `notebooks/01_data_quality.ipynb`: descarga el CSV, revisa esquema y calidad, y genera `data/processed/superstore_clean.csv`.
2. `notebooks/02_exploratory_analysis.ipynb`: ventas, beneficios, productos, regiones, categorías y asociación observacional con descuentos.
3. `notebooks/03_customer_analytics.ipynb`: métricas de cliente y tabla RFM con fecha de referencia explícita.
4. `notebooks/04_customer_segmentation.ipynb`: escalamiento, K-Means, inertia, silhouette, PCA y perfil comercial de clusters.

Los notebooks se mantienen sin resultados guardados para que sean reproducibles. Los CSV derivados se escriben en `data/processed/` y `data/final/`; las figuras se generan en `reports/figures/`. Esos artefactos locales están excluidos de Git. Ejecuta el notebook 01 antes de los demás.

## Estructura

```text
.github/workflows/ci.yml
 data/raw/                 # CSV fuente local, no versionado
 data/processed/           # dataset limpio, no versionado
 data/final/               # tablas analíticas para BI, no versionadas
 notebooks/                # flujo analítico documentado en español
 reports/figures/          # visualizaciones generadas
 reports/technical_documentation.md
 reports/executive_summary.md
 dashboard/README.md       # modelo de datos y especificación del dashboard
 src/README.md             # decisión de mantener la lógica en notebooks
 tests/                    # pruebas de integridad y comportamiento
 pyproject.toml
 requirements.txt
 .env.example
 README.md
```

## Verificación local

```bash
pytest
ruff check notebooks tests
```

La integración continua valida sintaxis de notebooks, calidad estática y pruebas; no descarga datos de Kaggle. El dataset puede no estar disponible en entornos sin conectividad o sin la configuración de acceso que Kaggle requiera.

## Informes y metodología

- [Documentación técnica](reports/technical_documentation.md)
- [Resumen ejecutivo](reports/executive_summary.md)
- [Especificación de Power BI](dashboard/README.md)

Consulta allí las definiciones de métricas, limitaciones, pasos de ejecución y el estado de los entregables.
