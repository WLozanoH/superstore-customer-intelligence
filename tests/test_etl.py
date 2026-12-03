"""Pruebas del ETL, validaciones y dimensiones."""

from __future__ import annotations

import pandas as pd
import pytest

from superstore.etl import (
    build_customer_dimension,
    build_product_dimension,
    build_quality_summary,
    clean_superstore,
    normalize_columns,
    normalize_postal_code,
)


def test_normalize_columns_handles_source_names(sample_raw: pd.DataFrame) -> None:
    normalized = normalize_columns(sample_raw)

    assert "row_id" in normalized.columns
    assert "sub_category" in normalized.columns
    assert "customer_id" in normalized.columns
    assert "Postal Code" not in normalized.columns


def test_normalize_columns_rejects_collisions() -> None:
    data = pd.DataFrame({"Sub-Category": [1], "sub_category": [2]})

    with pytest.raises(ValueError, match="nombres duplicados"):
        normalize_columns(data)


def test_postal_code_is_string_and_zero_padded() -> None:
    result = normalize_postal_code(pd.Series(["6824", "06824", "12345-6789", None]))

    assert result.iloc[:3].tolist() == ["06824", "06824", "12345"]
    assert bool(result.isna().iloc[3])
    assert str(result.dtype) == "string"


def test_clean_deduplicates_business_rows(sample_raw: pd.DataFrame) -> None:
    clean, report = clean_superstore(sample_raw)

    assert len(sample_raw) == 17
    assert len(clean) == 16
    assert report["duplicados_eliminados"] == 1
    assert report["filas_fuente"] == 17
    assert report["filas_limpias"] == 16
    assert clean["row_id"].is_unique
    assert 99 not in clean["row_id"].tolist()


def test_clean_preserves_postal_code_as_identifier(clean_sample: pd.DataFrame) -> None:
    assert str(clean_sample["postal_code"].dtype) == "string"
    assert "06824" in clean_sample["postal_code"].tolist()
    assert "02101" in clean_sample["postal_code"].tolist()


def test_clean_rejects_negative_sales(sample_raw: pd.DataFrame) -> None:
    sample_raw.loc[0, "Sales"] = "-1"

    with pytest.raises(ValueError, match="ventas negativas"):
        clean_superstore(sample_raw)


def test_clean_rejects_invalid_discount(sample_raw: pd.DataFrame) -> None:
    sample_raw.loc[0, "Discount"] = "1.5"

    with pytest.raises(ValueError, match="descuentos fuera"):
        clean_superstore(sample_raw)


def test_clean_rejects_missing_columns(sample_raw: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Faltan columnas"):
        clean_superstore(sample_raw.drop(columns=["Profit"]))


def test_product_dimension_uses_canonical_name(clean_sample: pd.DataFrame) -> None:
    dimension = build_product_dimension(clean_sample)
    chair = dimension.loc[dimension["product_id"] == "P1"].iloc[0]

    assert chair["product_name"] == "Chair A"
    assert chair["name_variants"] == 2
    assert dimension["product_id"].is_unique
    assert len(dimension) == 6


def test_customer_dimension_exposes_region_rule(clean_sample: pd.DataFrame) -> None:
    dimension = build_customer_dimension(clean_sample)
    alice = dimension.loc[dimension["customer_id"] == "C1"].iloc[0]

    assert alice["region_count"] == 2
    assert alice["primary_region"] == "East"
    assert alice["last_region"] == "West"
    assert dimension["customer_id"].is_unique


def test_quality_summary_has_expected_indicators(sample_raw: pd.DataFrame) -> None:
    _, report = clean_superstore(sample_raw)
    summary = build_quality_summary(report)

    assert set(summary.columns) == {"indicador", "valor"}
    assert "duplicados_negocio_eliminados" in summary["indicador"].tolist()
    assert summary.loc[summary["indicador"] == "filas_limpias", "valor"].iloc[0] == 16
