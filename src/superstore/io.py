"""Lectura, escritura atómica y metadatos de ejecución."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import pandas as pd

READ_DATE_COLUMNS = ("order_date", "ship_date")


def read_raw(path: Path | str, encoding: str = "cp1252") -> pd.DataFrame:
    """Lee el CSV fuente preservando los identificadores como texto.

    Leer todo como texto evita perder ceros a la izquierda en ``Postal Code``.
    La conversión explícita a fechas y números ocurre en ``etl.clean_superstore``.
    """
    return pd.read_csv(Path(path), encoding=encoding, dtype=str, keep_default_na=True)


def read_clean(path: Path | str) -> pd.DataFrame:
    """Lee el dataset limpio con fechas y código postal tipados."""
    return pd.read_csv(
        Path(path),
        parse_dates=list(READ_DATE_COLUMNS),
        # El código postal debe seguir siendo texto para conservar los ceros.
        dtype={"postal_code": "string"},
    )


def write_csv(data: pd.DataFrame, path: Path | str) -> Path:
    """Escribe un CSV de forma atómica para no dejar archivos parciales."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # El temporal se crea en el mismo directorio para que ``replace`` sea atómico
    # incluso si el destino está en otra unidad o carpeta.
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)

    try:
        data.to_csv(temporary, index=False, date_format="%Y-%m-%d")
        temporary.replace(destination)
    finally:
        # Si la escritura falla, se limpia el temporal sin tocar el archivo previo.
        temporary.unlink(missing_ok=True)

    return destination


def write_json(payload: Any, path: Path | str, *, indent: int = 2) -> Path:
    """Escribe JSON serializable de forma atómica."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)

    try:
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=indent) + "\n",
            encoding="utf-8",
        )
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)

    return destination


def sha256_file(path: Path | str, chunk_size: int = 1024 * 1024) -> str:
    """Calcula el SHA-256 de un archivo por bloques."""
    digest = hashlib.sha256()
    # Se lee por bloques para no cargar archivos grandes completos en memoria.
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit(project_root: Path | str) -> str | None:
    """Devuelve el commit actual o ``None`` si no hay repositorio Git."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(project_root),
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        # El manifiesto debe funcionar también en una copia sin historial Git.
        return None
    return result.stdout.strip() or None


def package_versions() -> dict[str, str]:
    """Versiones de las dependencias relevantes para auditoría."""
    packages = (
        "joblib",
        "kagglehub",
        "matplotlib",
        "numpy",
        "pandas",
        "scikit-learn",
        "scipy",
        "seaborn",
        "statsmodels",
    )
    versions: dict[str, str] = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            # Se registra el estado real en vez de omitir la dependencia.
            versions[package] = "not-installed"
    return versions


def utc_timestamp() -> str:
    """Marca temporal ISO-8601 en UTC."""
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def jsonable(value: Any) -> Any:
    """Convierte tipos de pandas/numpy a tipos serializables en JSON."""
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if value is None:
        return None
    try:
        # ``pd.isna`` cubre NaN, NaT y valores nullable de pandas.
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        # Algunos objetos (listas, arrays) no admiten una comprobación escalar.
        pass
    if hasattr(value, "item"):
        try:
            # Convierte escalares de numpy a tipos nativos de Python.
            return value.item()
        except (ValueError, AttributeError):
            pass
    return value


def _display_path(path: Path, project_root: Path) -> str:
    """Ruta relativa al proyecto cuando sea posible, para manifiestos portables."""
    resolved = path.resolve()
    root = project_root.resolve()
    # Las rutas relativas evitan filtrar la carpeta personal en el manifiesto.
    if resolved.is_relative_to(root):
        return resolved.relative_to(root).as_posix()
    return resolved.as_posix()


def build_manifest(
    *,
    project_root: Path,
    run_id: str,
    source_path: Path,
    outputs: list[Path],
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye un manifiesto reproducible de la ejecución."""
    return {
        "run_id": run_id,
        "generated_at": utc_timestamp(),
        "git_commit": git_commit(project_root),
        "package_versions": package_versions(),
        "source": {
            "path": _display_path(source_path, project_root),
            # El hash permite verificar que la ejecución usó el mismo CSV.
            "sha256": sha256_file(source_path),
            "bytes": source_path.stat().st_size,
        },
        "outputs": {
            _display_path(path, project_root): {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
            for path in outputs
            if path.exists()
        },
        "metadata": jsonable(metadata or {}),
    }
