"""Pruebas de configuración y descubrimiento de raíz."""

from __future__ import annotations

from pathlib import Path

from superstore.config import Settings, discover_project_root, load_settings


def test_discover_project_root_from_nested_directory(tmp_path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    nested = tmp_path / "src" / "nested"
    nested.mkdir(parents=True)

    assert discover_project_root(nested) == tmp_path.resolve()


def test_settings_paths_and_directories(tmp_path) -> None:
    settings = Settings.from_root(tmp_path)

    assert settings.raw_path == tmp_path / "data" / "raw" / "Sample - Superstore.csv"
    assert settings.clean_path == tmp_path / "data" / "processed" / "superstore_clean.csv"
    assert settings.metrics_path == tmp_path / "reports" / "metrics.json"

    settings.ensure_dirs()
    for directory in (
        settings.raw_dir,
        settings.processed_dir,
        settings.final_dir,
        settings.figures_dir,
        settings.reports_dir,
        settings.models_dir,
    ):
        assert directory.is_dir()


def test_with_data_dir_moves_data_subdirectories(tmp_path) -> None:
    settings = Settings.from_root(tmp_path)
    moved = settings.with_data_dir(tmp_path / "alternative")

    assert moved.data_dir == (tmp_path / "alternative").resolve()
    assert moved.raw_dir == moved.data_dir / "raw"
    assert moved.models_dir == moved.data_dir / "final" / "models"


def test_load_settings_reads_environment(tmp_path, monkeypatch) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    monkeypatch.setenv("SUPERSTORE_K_MIN", "3")
    monkeypatch.setenv("SUPERSTORE_K_MAX", "6")
    monkeypatch.setenv("SUPERSTORE_REFERENCE_DATE", "2024-08-11")

    settings = load_settings(tmp_path)

    assert settings.k_min == 3
    assert settings.k_max == 6
    assert settings.reference_date == "2024-08-11"


def test_load_settings_accepts_overrides(tmp_path) -> None:
    settings = load_settings(tmp_path, k_min=4, k_max=10)

    assert settings.k_min == 4
    assert settings.k_max == 10
    assert Path(settings.project_root) == tmp_path.resolve()
