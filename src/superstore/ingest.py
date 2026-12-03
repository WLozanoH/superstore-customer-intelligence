"""Ingesta del dataset público desde KaggleHub o desde una copia local."""

from __future__ import annotations

import shutil
from pathlib import Path

from superstore.config import Settings


def ensure_source(settings: Settings, *, offline: bool = False) -> Path:
    """Garantiza que exista el CSV fuente en ``data/raw``.

    Si ya existe una copia local se reutiliza. En modo offline nunca se intenta
    descargar: el pipeline falla con un mensaje explícito.
    """
    destination = settings.raw_path
    if destination.is_file() and destination.stat().st_size > 0:
        return destination

    if offline:
        raise FileNotFoundError(
            f"No existe el CSV fuente en {destination} y el modo offline está activo."
        )

    try:
        import kagglehub
    except ImportError as error:  # pragma: no cover - depende del entorno
        raise RuntimeError(
            "KaggleHub no está instalado. Instala las dependencias del proyecto."
        ) from error

    cache_directory = Path(kagglehub.dataset_download(settings.source_dataset))
    source = cache_directory / settings.source_filename
    if not source.is_file():
        raise FileNotFoundError(f"KaggleHub no contiene el archivo esperado: {source}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return destination
