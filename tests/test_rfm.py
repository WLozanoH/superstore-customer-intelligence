"""Pruebas de métricas RFM y valor de cliente."""

from __future__ import annotations

import pandas as pd
import pytest

from superstore.rfm import (
    add_customer_flags,
    build_rfm,
    high_value_metrics,
    select_high_value,
    summarize_customer_value,
    validate_rfm,
)


def test_rfm_counts_distinct_orders_and_keeps_profit_separate(
    clean_sample: pd.DataFrame,
) -> None:
    rfm = build_rfm(clean_sample, reference_date="2024-08-11").set_index("customer_id")

    assert rfm.loc["C1", "frequency"] == 2
    assert rfm.loc["C1", "monetary"] == pytest.approx(220.0)
    assert rfm.loc["C1", "profit"] == pytest.approx(50.0)
    assert rfm.loc["C8", "recency"] == 1
    assert rfm.loc["C8", "frequency"] == 2


def test_rfm_default_reference_date_is_day_after_last_order(
    clean_sample: pd.DataFrame,
) -> None:
    rfm = build_rfm(clean_sample)

    assert rfm["recency"].min() == 1
    assert rfm["last_order_date"].max().date().isoformat() == "2024-08-10"


def test_rfm_rejects_missing_columns(clean_sample: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Faltan columnas"):
        build_rfm(clean_sample.drop(columns=["profit"]))


def test_rfm_rejects_reference_before_last_purchase(
    clean_sample: pd.DataFrame,
) -> None:
    with pytest.raises(ValueError, match="fecha de referencia"):
        build_rfm(clean_sample, reference_date="2024-01-01")


def test_rfm_rejects_empty_data(clean_sample: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="No hay transacciones"):
        build_rfm(clean_sample.iloc[0:0])


def test_customer_flags_and_high_value_summary(rfm_sample: pd.DataFrame) -> None:
    validate_rfm(rfm_sample)
    summary = summarize_customer_value(rfm_sample)
    high = select_high_value(rfm_sample)
    metrics = high_value_metrics(rfm_sample)

    assert set(summary["high_monetary"]) == {False, True}
    assert len(high) == metrics["clientes"]
    assert metrics["clientes"] > 0
    assert 0 <= metrics["participacion_ventas"] <= 1
    assert rfm_sample["reference_date"].nunique() == 1
    assert rfm_sample["reference_date"].iloc[0] == "2024-08-11"


def test_add_flags_rejects_invalid_quantile(rfm_sample: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="high_value_quantile"):
        add_customer_flags(rfm_sample, high_value_quantile=1.5)


def test_validate_rfm_rejects_duplicate_customer(rfm_sample: pd.DataFrame) -> None:
    duplicated = pd.concat([rfm_sample, rfm_sample.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError, match="customer_id"):
        validate_rfm(duplicated)


def test_validate_rfm_rejects_negative_recency(rfm_sample: pd.DataFrame) -> None:
    invalid = rfm_sample.copy()
    invalid.loc[0, "recency"] = -1

    with pytest.raises(ValueError, match="recency"):
        validate_rfm(invalid)
