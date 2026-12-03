"""Pruebas de métricas comerciales y asociación de descuentos."""

from __future__ import annotations

import pandas as pd
import pytest

from superstore.etl import build_product_dimension
from superstore.metrics import (
    discount_summary,
    fit_discount_models,
    format_p_value,
    monthly_summary,
    overall_metrics,
    performance_summary,
    product_profitability,
    spearman_association,
)


def test_overall_metrics(clean_sample: pd.DataFrame) -> None:
    metrics = overall_metrics(clean_sample)

    assert metrics["filas"] == 16
    assert metrics["clientes"] == 8
    assert metrics["pedidos"] == 16
    assert metrics["ventas"] == pytest.approx(2645.0)
    assert metrics["beneficio"] == pytest.approx(375.0)
    assert metrics["margen_agregado"] == pytest.approx(375.0 / 2645.0)


def test_monthly_summary_has_one_row_per_month(clean_sample: pd.DataFrame) -> None:
    monthly = monthly_summary(clean_sample)

    assert len(monthly) == 8
    assert monthly["periodo"].is_monotonic_increasing
    assert monthly["ventas"].sum() == pytest.approx(2645.0)


def test_performance_summary_by_region(clean_sample: pd.DataFrame) -> None:
    regional = performance_summary(clean_sample, ["region"])

    assert len(regional) == 4
    assert regional["ventas"].sum() == pytest.approx(2645.0)
    assert regional["margen_agregado"].notna().all()


def test_product_profitability_uses_product_dimension(
    clean_sample: pd.DataFrame,
) -> None:
    dimension = build_product_dimension(clean_sample)
    products = product_profitability(clean_sample, dimension)

    assert len(products) == 6
    assert products["product_id"].is_unique
    assert products["product_name"].notna().all()
    assert "margen_agregado" in products.columns


def test_discount_summary_has_all_ranges(clean_sample: pd.DataFrame) -> None:
    bins = (0.0, 0.05, 0.10, 0.20, 0.30, 0.40, 1.0)
    labels = ("0-5 %", "5-10 %", "10-20 %", "20-30 %", "30-40 %", "40-100 %")
    summary = discount_summary(clean_sample, bins, labels)

    assert 5 <= len(summary) <= 6
    assert summary["lineas"].sum() == 16
    assert summary["ventas"].sum() == pytest.approx(2645.0)


def test_format_p_value() -> None:
    assert format_p_value(0.0) == "< 1e-300 (límite numérico)"
    assert format_p_value(0.012345) == "0.0123"
    assert format_p_value(float("nan")) == "NA"


def test_spearman_association(clean_sample: pd.DataFrame) -> None:
    result = spearman_association(clean_sample)

    assert -1 <= result["rho"] <= 1
    assert 0 <= result["p_value"] <= 1
    assert isinstance(result["p_value_display"], str)


def test_discount_models_include_confidence_intervals(
    clean_sample: pd.DataFrame,
) -> None:
    models = fit_discount_models(clean_sample)

    assert set(models["modelo"]) == {"principal_sin_ventas", "sensibilidad_con_ventas"}
    assert {"coeficiente", "error_estandar_cluster", "ic_95_inferior"}.issubset(models.columns)
