"""Configuración central del proyecto.

Las rutas y parámetros analíticos se definen aquí para evitar duplicarlos en
cada notebook. La precedencia es: overrides explícitos > variables de entorno >
valores por defecto. Las variables de entorno se documentan en ``.env.example``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

PROJECT_MARKER = "pyproject.toml"
DEFAULT_SOURCE_DATASET = "vivek468/superstore-dataset-final"
DEFAULT_SOURCE_FILENAME = "Sample - Superstore.csv"


def discover_project_root(start: Path | None = None) -> Path:
    """Devuelve la raíz del proyecto buscando ``pyproject.toml`` hacia arriba."""
    current = Path(start or Path.cwd()).resolve()
    # Si recibe un archivo, la búsqueda empieza en su carpeta contenedora.
    if current.is_file():
        current = current.parent

    # Se recorre la cadena de padres para no depender de una profundidad fija:
    # así el proyecto funciona igual si se mueve de carpeta o se usa un worktree.
    for candidate in (current, *current.parents):
        if (candidate / PROJECT_MARKER).is_file():
            return candidate
    return current


@dataclass(frozen=True)
class Settings:
    """Configuración inmutable del pipeline y de los notebooks."""

    project_root: Path
    data_dir: Path
    raw_dir: Path
    processed_dir: Path
    final_dir: Path
    figures_dir: Path
    reports_dir: Path
    models_dir: Path

    source_dataset: str = DEFAULT_SOURCE_DATASET
    source_filename: str = DEFAULT_SOURCE_FILENAME
    # ``cp1252`` es la codificación real del CSV publicado en Kaggle.
    encoding: str = "cp1252"

    # Si es ``None``, RFM toma el día siguiente a la última compra del dataset.
    reference_date: str | None = None
    # Cuantil de Monetary que separa al grupo de clientes de alto valor.
    high_value_quantile: float = 0.75
    k_min: int = 2
    k_max: int = 8
    # Semilla y reinicios fijan la reproducibilidad de K-Means.
    random_state: int = 42
    n_init: int = 20
    stability_iterations: int = 10
    # 300 ppp mantiene las figuras legibles al exportarlas o imprimirlas.
    figure_dpi: int = 300

    rfm_variables: tuple[str, ...] = ("recency", "frequency", "monetary")
    # Los bins deben ser crecientes y las etiquetas cubrir cada intervalo.
    discount_bins: tuple[float, ...] = (0.0, 0.05, 0.10, 0.20, 0.30, 0.40, 1.0)
    discount_labels: tuple[str, ...] = (
        "0-5 %",
        "5-10 %",
        "10-20 %",
        "20-30 %",
        "30-40 %",
        "40-100 %",
    )

    def ensure_dirs(self) -> None:
        """Crea los directorios de trabajo si no existen."""
        # ``exist_ok=True`` hace la operación idempotente al reejecutar el pipeline.
        for directory in (
            self.data_dir,
            self.raw_dir,
            self.processed_dir,
            self.final_dir,
            self.figures_dir,
            self.reports_dir,
            self.models_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    # Las rutas derivadas se calculan en un solo lugar para que notebooks,
    # pipeline e informes no repitan nombres de archivo.
    @property
    def raw_path(self) -> Path:
        return self.raw_dir / self.source_filename

    @property
    def clean_path(self) -> Path:
        return self.processed_dir / "superstore_clean.csv"

    @property
    def quality_path(self) -> Path:
        return self.final_dir / "resumen_calidad.csv"

    @property
    def product_dim_path(self) -> Path:
        return self.final_dir / "product_dim.csv"

    @property
    def customer_dim_path(self) -> Path:
        return self.final_dir / "customer_dim.csv"

    @property
    def monthly_path(self) -> Path:
        return self.final_dir / "ventas_mensuales.csv"

    @property
    def regional_path(self) -> Path:
        return self.final_dir / "rendimiento_regional.csv"

    @property
    def segment_performance_path(self) -> Path:
        return self.final_dir / "rendimiento_segmento.csv"

    @property
    def category_path(self) -> Path:
        return self.final_dir / "rentabilidad_categoria.csv"

    @property
    def subcategory_path(self) -> Path:
        return self.final_dir / "rentabilidad_subcategoria.csv"

    @property
    def product_profit_path(self) -> Path:
        return self.final_dir / "rentabilidad_producto.csv"

    @property
    def discount_path(self) -> Path:
        return self.final_dir / "analisis_descuentos.csv"

    @property
    def discount_model_path(self) -> Path:
        return self.final_dir / "modelo_descuentos.csv"

    @property
    def rfm_path(self) -> Path:
        return self.final_dir / "customer_rfm.csv"

    @property
    def value_summary_path(self) -> Path:
        return self.final_dir / "customer_value_summary.csv"

    @property
    def high_value_path(self) -> Path:
        return self.final_dir / "high_value_customers.csv"

    @property
    def kmeans_path(self) -> Path:
        return self.final_dir / "kmeans_evaluation.csv"

    @property
    def segments_path(self) -> Path:
        return self.final_dir / "customer_segments.csv"

    @property
    def cluster_profiles_path(self) -> Path:
        return self.final_dir / "cluster_profiles.csv"

    @property
    def metrics_path(self) -> Path:
        return self.reports_dir / "metrics.json"

    @property
    def executive_summary_path(self) -> Path:
        return self.reports_dir / "executive_summary.md"

    @property
    def metrics_markdown_path(self) -> Path:
        return self.reports_dir / "metrics.md"

    @property
    def manifest_path(self) -> Path:
        return self.reports_dir / "run_manifest.json"

    @property
    def model_path(self) -> Path:
        return self.models_dir / "segmentation.joblib"

    @classmethod
    def from_root(cls, project_root: Path | str, **overrides: object) -> Settings:
        """Construye una configuración con la estructura estándar del repo."""
        root = Path(project_root).resolve()
        data_dir = root / "data"
        base = cls(
            project_root=root,
            data_dir=data_dir,
            raw_dir=data_dir / "raw",
            processed_dir=data_dir / "processed",
            final_dir=data_dir / "final",
            figures_dir=root / "reports" / "figures",
            reports_dir=root / "reports",
            models_dir=data_dir / "final" / "models",
        )
        # ``replace`` conserva la inmutabilidad y solo cambia los valores indicados.
        return replace(base, **overrides)

    def with_data_dir(self, data_dir: Path | str) -> Settings:
        """Mueve todos los directorios de datos bajo una nueva raíz."""
        # Se recalculan las rutas dependientes para no mezclar directorios viejos
        # y nuevos cuando se usa ``SUPERSTORE_DATA_DIR``.
        new_data = Path(data_dir).resolve()
        return replace(
            self,
            data_dir=new_data,
            raw_dir=new_data / "raw",
            processed_dir=new_data / "processed",
            final_dir=new_data / "final",
            models_dir=new_data / "final" / "models",
        )


def load_settings(
    project_root: Path | str | None = None,
    **overrides: object,
) -> Settings:
    """Carga la configuración y aplica variables de entorno conocidas."""
    root = discover_project_root(Path(project_root) if project_root else None)
    settings = Settings.from_root(root)

    # ``SUPERSTORE_DATA_DIR`` redefine la raíz de datos y todas sus subcarpetas.
    data_dir = os.getenv("SUPERSTORE_DATA_DIR")
    if data_dir:
        settings = settings.with_data_dir(data_dir)

    # ``setdefault`` respeta los overrides explícitos del llamador: las variables
    # de entorno solo completan los valores que no se pasaron como argumento.
    if (value := os.getenv("SUPERSTORE_SOURCE_DATASET")) is not None:
        overrides.setdefault("source_dataset", value)
    if (value := os.getenv("SUPERSTORE_SOURCE_FILENAME")) is not None:
        overrides.setdefault("source_filename", value)
    if (value := os.getenv("SUPERSTORE_ENCODING")) is not None:
        overrides.setdefault("encoding", value)
    if (value := os.getenv("SUPERSTORE_REFERENCE_DATE")) is not None:
        overrides.setdefault("reference_date", value)
    if (value := os.getenv("SUPERSTORE_HIGH_VALUE_QUANTILE")) is not None:
        overrides.setdefault("high_value_quantile", float(value))
    if (value := os.getenv("SUPERSTORE_K_MIN")) is not None:
        overrides.setdefault("k_min", int(value))
    if (value := os.getenv("SUPERSTORE_K_MAX")) is not None:
        overrides.setdefault("k_max", int(value))
    if (value := os.getenv("SUPERSTORE_RANDOM_STATE")) is not None:
        overrides.setdefault("random_state", int(value))
    if (value := os.getenv("SUPERSTORE_FIGURE_DPI")) is not None:
        overrides.setdefault("figure_dpi", int(value))

    return replace(settings, **overrides)
