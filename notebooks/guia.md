# Guía de los notebooks

Esta guía explica cómo se desarrolla el proyecto desde los notebooks, qué hace cada
bloque y cómo leer las tablas y figuras que se generan. Los notebooks son la capa de
narrativa y revisión: la lógica reutilizable vive en `src/superstore/` y el pipeline
completo se ejecuta con `python -m superstore.pipeline`.

Los notebooks se versionan **con outputs y execution counts** para que los resultados,
tablas y gráficos puedan revisarse sin re-ejecutarlos. Si cambias código del paquete,
vuelve a ejecutar el notebook correspondiente para actualizar sus salidas.

## 1. Preparación del entorno

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

El proyecto debe estar instalado en modo editable para que los notebooks puedan
importar `superstore`:

```bash
pip install -e ".[dev]" -c constraints.txt
```

Abre Jupyter desde la raíz del repositorio o desde `notebooks/`. El notebook 01 ajusta
la raíz cuando detecta que el kernel se inició en `notebooks/`; los demás usan
`load_settings()`, que busca `pyproject.toml` hacia arriba.

## 2. Orden de ejecución y flujo de datos

Ejecuta los notebooks en orden. Cada uno consume lo que produce el anterior:

| Notebook | Entrada principal | Salidas principales | Propósito |
|---|---|---|---|
| `01_data_quality.ipynb` | `data/raw/Sample - Superstore.csv` | `data/processed/superstore_clean.csv`, `data/final/product_dim.csv`, `data/final/customer_dim.csv`, `data/final/resumen_calidad.csv` | Ingesta, inspección, limpieza, validaciones y dimensiones. |
| `02_exploratory_analysis.ipynb` | `data/processed/superstore_clean.csv`, `data/final/product_dim.csv` | Tablas agregadas en `data/final/` y figuras en `reports/figures/` | Desempeño comercial, rentabilidad y descuentos. |
| `03_customer_analytics.ipynb` | `data/processed/superstore_clean.csv` | `customer_rfm.csv`, `customer_value_summary.csv`, `high_value_customers.csv` y figuras | RFM y valor de cliente. |
| `04_customer_segmentation.ipynb` | `data/final/customer_rfm.csv` | `kmeans_evaluation.csv`, `customer_segments.csv`, `cluster_profiles.csv`, `segmentation.joblib` y figuras | K-Means, PCA y perfiles de segmento. |

Flujo resumido:

```text
CSV fuente
   │
   ▼
01 · limpieza y validaciones ──► data/processed/superstore_clean.csv
   │
   ├──► 02 · métricas comerciales y descuentos ──► tablas + figuras
   ├──► 03 · RFM por cliente ────────────────────► tablas + figuras
   └──► 04 · segmentación K-Means ───────────────► clusters + modelo + figuras
```

## 3. Notebook 01 · Ingesta y calidad de datos

**Qué hace:** descarga el dataset público con KaggleHub, conserva una copia local,
inspecciona el esquema, normaliza columnas, convierte tipos, valida reglas de negocio y
genera el CSV limpio que consumen los notebooks 02–04.

**Bloques:**

1. **Entorno y rutas:** define `data/raw`, `data/processed` y `data/final`, y ajusta la
   raíz del proyecto si el kernel se abrió desde `notebooks/`.
2. **Descarga y carga:** reutiliza la caché de KaggleHub y copia el CSV a `data/raw/`.
   La codificación de origen es `cp1252`.
3. **Inspección y normalización:** muestra tipos, nulos y valores únicos; convierte los
   nombres de columna a `snake_case`.
4. **Limpieza y validaciones:** convierte fechas y métricas, normaliza el código postal
   como texto de 5 dígitos, comprueba nulos críticos, ventas negativas, cantidades no
   positivas, descuentos fuera de `[0, 1]` y envíos anteriores al pedido.
5. **Deduplicación:** primero elimina filas exactamente iguales y después aplica la
   clave de negocio (todas las columnas salvo `row_id`). `row_id` es un sustituto único;
   incluirlo impediría detectar el duplicado real de la fuente.
6. **Dimensiones:** `product_dim` fija un nombre canónico por `product_id` y conserva
   `name_variants`; `customer_dim` expone `primary_region`, `last_region` y
   `region_count` para documentar que la región es un atributo de pedido.
7. **Exportación:** guarda el CSV limpio, las dos dimensiones y un resumen de calidad
   con filas de origen, filas limpias, duplicados, clientes, pedidos y fechas.

**Qué revisar en la salida:** que `filas_limpias` sea menor o igual que `filas_fuente`,
que `duplicados_negocio_eliminados` sea coherente, que no haya nulos en campos críticos
y que el rango de fechas coincida con el período esperado.

## 4. Notebook 02 · Análisis exploratorio del desempeño comercial

**Qué hace:** agrega ventas y beneficio por mes, región, segmento, categoría,
subcategoría y producto; calcula márgenes; analiza descuentos y ajusta modelos
observacionales con errores agrupados por pedido.

**Tablas principales:**

- `ventas_mensuales.csv`: ventas, beneficio, pedidos, clientes y margen por mes.
- `rendimiento_regional.csv`, `rendimiento_segmento.csv`: desempeño por dimensión.
- `rentabilidad_categoria.csv`, `rentabilidad_subcategoria.csv`,
  `rentabilidad_producto.csv`: dónde se gana o se pierde dinero.
- `analisis_descuentos.csv`: líneas, ventas, beneficio y margen por rango de descuento.
- `modelo_descuentos.csv`: coeficiente de descuento, error estándar agrupado, p-valor,
  intervalo de confianza, observaciones y R² de dos modelos.

**Figuras y lectura:**

- `tendencia_ventas_beneficio.png`: dos paneles con ventas y beneficio por mes. Sirve
  para detectar estacionalidad y meses con ventas altas pero beneficio bajo o negativo.
- `rendimiento_regional.png`: ventas y beneficio por región. Compara volumen con
  rentabilidad; una región puede vender mucho y aportar poco beneficio.
- `ventas_por_segmento.png`: ventas por segmento comercial. Muestra qué segmento
  concentra el volumen, no necesariamente el beneficio.
- `beneficio_subcategorias_extremos.png`: subcategorías con mayor y menor beneficio
  acumulado. Las barras rojas son candidatas a revisión de precio, descuento o coste.
- `descuentos_y_beneficio.png`: a la izquierda, beneficio acumulado por rango de
  descuento; a la derecha, distribución del beneficio por línea. La lectura es
  observacional: los descuentos altos se asocian con peor beneficio, pero el gráfico no
  demuestra causalidad.

## 5. Notebook 03 · Analítica de clientes y RFM

**Qué hace:** construye una fila por cliente con las tres variables RFM y conserva el
beneficio como dimensión adicional.

**Definiciones:**

- **Recency:** días desde la última compra hasta la fecha de referencia. Si no se fija
  `SUPERSTORE_REFERENCE_DATE`, se usa el día siguiente a la última compra del dataset.
- **Frequency:** número de pedidos distintos (`order_id` únicos), no número de líneas.
- **Monetary:** suma de ventas acumuladas del cliente.
- **Profit:** suma de beneficio acumulado; se mantiene separado de Monetary.
- **`high_monetary`:** clientes en el cuantil superior de Monetary (75 % por defecto).
- **`positive_profit`:** indica si el beneficio acumulado del cliente es positivo.

**Tablas principales:** `customer_rfm.csv`, `customer_value_summary.csv` y
`high_value_customers.csv`.

**Figuras y lectura:**

- `distribucion_recencia_frecuencia.png`: histograma de recencia (con curva de densidad
  y mediana) e histograma de frecuencia de pedidos. Muestra si la base es reciente o
  antigua y cómo se distribuye la recurrencia.
- `ventas_beneficio_por_cliente.png`: dispersión de Monetary frente a beneficio, con
  color para alto valor y tamaño para frecuencia. La línea horizontal en cero separa
  clientes con beneficio positivo y negativo. Un cliente con ventas altas puede tener
  beneficio negativo: por eso se conserva `profit`.

## 6. Notebook 04 · Segmentación con K-Means

**Qué hace:** transforma RFM con `log1p`, estandariza, evalúa varios valores de `k`,
selecciona el mejor por silhouette (desempatando por estabilidad y simplicidad), ajusta
K-Means, proyecta con PCA y perfila cada cluster.

**Cómo se elige `k`:**

- **Inertia:** mide la compacidad interna; siempre baja al aumentar `k`, por eso no se
  usa sola.
- **Silhouette:** mide separación y cohesión; cuanto más alto, mejor.
- **Estabilidad ARI:** compara etiquetas originales con remuestreos bootstrap; valores
  más altos indican clusters más estables.

**Tablas principales:** `kmeans_evaluation.csv`, `customer_segments.csv`,
`cluster_profiles.csv` y `data/final/models/segmentation.joblib`.

**Figuras y lectura:**

- `evaluacion_kmeans.png`: inertia y silhouette por `k`. La línea vertical y la
  anotación marcan el `k` seleccionado. Busca el punto donde silhouette deja de mejorar
  y la solución sigue siendo interpretable.
- `clusters_pca.png`: clientes proyectados en dos componentes principales, coloreados
  por cluster. PCA resume las variables estandarizadas; la separación visual es
  descriptiva, no una frontera de negocio.
- `perfil_clusters.png`: número de clientes y margen agregado por cluster. El margen es
  beneficio total / ventas totales del cluster. Sirve para decidir qué segmentos
  priorizar y cuáles revisar.

**Lectura correcta:** los clusters son perfiles estadísticos descriptivos, no
predicciones de abandono ni segmentos permanentes. La etiqueta numérica no tiene
significado comercial por sí sola; se interpreta con `cluster_profiles.csv`.

## 7. Catálogo rápido de figuras

| Archivo | Notebook | Pregunta que responde |
|---|---|---|
| `tendencia_ventas_beneficio.png` | 02 | ¿Cómo evolucionan ventas y beneficio mes a mes? |
| `rendimiento_regional.png` | 02 | ¿Qué regiones venden y cuánto beneficio aportan? |
| `ventas_por_segmento.png` | 02 | ¿Qué segmento concentra las ventas? |
| `beneficio_subcategorias_extremos.png` | 02 | ¿Qué subcategorías destruyen o generan más beneficio? |
| `descuentos_y_beneficio.png` | 02 | ¿Cómo se asocia el descuento con el beneficio? |
| `distribucion_recencia_frecuencia.png` | 03 | ¿Cómo se distribuyen recencia y frecuencia? |
| `ventas_beneficio_por_cliente.png` | 03 | ¿Los clientes de mayor venta son también los más rentables? |
| `evaluacion_kmeans.png` | 04 | ¿Qué `k` equilibra separación y estabilidad? |
| `clusters_pca.png` | 04 | ¿Cómo se separan los clusters en el espacio RFM? |
| `perfil_clusters.png` | 04 | ¿Cuántos clientes y qué margen aporta cada cluster? |

Todas las figuras se generan con `superstore.plotting`, que aplica un tema uniforme de
Seaborn (`sns.set_theme`), paletas consistentes, formato monetario y anotaciones de
valores para facilitar la lectura.

## 8. Decisiones de datos que afectan la lectura

- **Duplicados:** se deduplica con todas las columnas salvo `row_id`; la fuente tiene un
  duplicado de negocio real.
- **Código postal:** es un identificador, se conserva como texto de 5 dígitos para no
  perder ceros a la izquierda.
- **Productos:** `product_id` es la clave; `product_dim.csv` fija un nombre canónico y
  conserva `name_variants` para auditar variantes.
- **Región del cliente:** `region` es un atributo de pedido; `customer_dim.csv` expone
  `primary_region`, `last_region` y `region_count`.
- **Beneficio negativo:** es válido y se conserva; no se elimina ni se imputa.
- **Descuentos:** el análisis es observacional; no se interpreta como efecto causal.

## 9. Regenerar las salidas

Desde la raíz del repositorio:

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_quality.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_exploratory_analysis.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_customer_analytics.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/04_customer_segmentation.ipynb
```

También puedes usar **Restart Kernel and Run All Cells** en Jupyter. Ejecuta en orden:
el 04 depende de `customer_rfm.csv` y el 02 de `product_dim.csv`.

Para regenerar todo el proyecto con la lógica canónica del paquete:

```bash
python -m superstore.pipeline
```

## 10. Problemas comunes

- **`ModuleNotFoundError: superstore`:** instala el proyecto en modo editable con
  `pip install -e ".[dev]" -c constraints.txt`.
- **KaggleHub no descarga:** comprueba la conexión o coloca el CSV en
  `data/raw/Sample - Superstore.csv`; el pipeline admite `--offline`.
- **Rutas inesperadas:** ejecuta desde la raíz del repositorio o desde `notebooks/`; el
  notebook 01 ajusta la raíz automáticamente.
- **Figuras desactualizadas:** vuelve a ejecutar el notebook; las imágenes se guardan en
  `reports/figures/` y también quedan embebidas en los outputs del notebook.
- **Caracteres raros al leer el CSV:** la fuente usa `cp1252`; no cambies la codificación
  sin revisar los acentos.

## 11. Limitaciones

El análisis es observacional y cubre solo el período del dataset. La recencia depende de
una fecha de referencia explícita y no existe una etiqueta de abandono. Los clusters son
perfiles descriptivos, no predicciones. Las asociaciones de descuento no autorizan
conclusiones causales.
