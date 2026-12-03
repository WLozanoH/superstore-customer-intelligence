"""Pruebas de contrato del pipeline completo sin red."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from superstore.config import Settings
from superstore.io import read_clean
from superstore.pipeline import run_pipeline


def _read_csv(path) -> pd.DataFrame:
    assert path.exists(), f"No se generó {path}"
    return pd.read_csv(path)


def test_pipeline_end_to_end(project_settings: Settings) -> None:
    payload = run_pipeline(
        project_settings,
        offline=True,
        make_figures=False,
    )

    clean = read_clean(project_settings.clean_path)
    assert len(clean) == 16
    assert clean["row_id"].is_unique
    assert str(clean["postal_code"].dtype) == "string"
    assert "06824" in clean["postal_code"].tolist()

    quality = _read_csv(project_settings.quality_path)
    assert "duplicados_negocio_eliminados" in quality["indicador"].tolist()

    product_dim = _read_csv(project_settings.product_dim_path)
    customer_dim = _read_csv(project_settings.customer_dim_path)
    assert product_dim["product_id"].is_unique
    assert customer_dim["customer_id"].is_unique
    assert {"primary_region", "last_region", "region_count"}.issubset(customer_dim.columns)

    rfm = _read_csv(project_settings.rfm_path)
    segments = _read_csv(project_settings.segments_path)
    profiles = _read_csv(project_settings.cluster_profiles_path)
    assert rfm["customer_id"].is_unique
    assert segments["customer_id"].is_unique
    assert segments["cluster"].notna().all()
    assert len(segments) == len(rfm) == 8
    assert profiles["customer_count"].sum() == 8

    assert project_settings.metrics_path.exists()
    assert project_settings.executive_summary_path.exists()
    assert project_settings.metrics_markdown_path.exists()
    assert project_settings.manifest_path.exists()
    assert project_settings.model_path.exists()

    metrics = json.loads(project_settings.metrics_path.read_text(encoding="utf-8"))
    assert metrics["overall"]["ventas"] == pytest.approx(2645.0)
    assert metrics["quality"]["duplicados_eliminados"] == 1
    assert metrics["clusters"]["k"] in {2, 3, 4}
    assert payload["run"]["source_sha256"]
    assert "k" in payload["clusters"]

    manifest = json.loads(project_settings.manifest_path.read_text(encoding="utf-8"))
    assert manifest["source"]["sha256"] == payload["run"]["source_sha256"]
    assert "git_commit" in manifest
    assert manifest["outputs"]


def test_pipeline_offline_without_source_fails(tmp_path) -> None:
    settings = Settings.from_root(tmp_path)
    settings.ensure_dirs()

    with pytest.raises(FileNotFoundError, match="modo offline"):
        run_pipeline(settings, offline=True, make_figures=False)
