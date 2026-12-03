"""Métricas RFM y valor de cliente."""

from __future__ import annotations

from typing import Any

import pandas as pd

RFM_COLUMNS = (
    "customer_id",
    "recency",
    "frequency",
    "monetary",
    "profit",
    "last_order_date",
)


def build_rfm(
    data: pd.DataFrame,
    reference_date: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Calcula recencia, pedidos distintos, ventas y beneficio por cliente."""
    required = {"customer_id", "order_id", "order_date", "sales", "profit"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Faltan columnas para RFM: {sorted(missing)}")

    transactions = data[sorted(required)].copy()
    transactions["order_date"] = pd.to_datetime(transactions["order_date"], errors="coerce")
    if transactions.empty:
        raise ValueError("No hay transacciones para calcular RFM.")
    if transactions[list(required)].isna().any().any():
        raise ValueError("RFM requiere valores completos en sus campos esenciales.")

    if reference_date is None:
        reference = transactions["order_date"].max() + pd.Timedelta(days=1)
    else:
        reference = pd.Timestamp(reference_date)

    if reference < transactions["order_date"].max():
        raise ValueError("La fecha de referencia no puede ser anterior a la última compra.")

    summary = transactions.groupby("customer_id", as_index=False, observed=True).agg(
        recency_last_order=("order_date", "max"),
        frequency=("order_id", "nunique"),
        monetary=("sales", "sum"),
        profit=("profit", "sum"),
    )
    summary["recency"] = (reference - summary["recency_last_order"]).dt.days
    summary = summary.rename(columns={"recency_last_order": "last_order_date"})
    return summary[list(RFM_COLUMNS)].sort_values("customer_id", ignore_index=True)


def add_customer_flags(
    rfm: pd.DataFrame,
    *,
    high_value_quantile: float = 0.75,
    reference_date: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Añade umbral de alto valor, beneficio positivo y fecha de referencia."""
    if not 0 < high_value_quantile < 1:
        raise ValueError("high_value_quantile debe estar entre 0 y 1.")
    if rfm[["monetary", "profit"]].isna().any().any():
        raise ValueError("RFM contiene valores faltantes en monetary o profit.")

    result = rfm.copy()
    threshold = result["monetary"].quantile(high_value_quantile)
    result["high_monetary"] = result["monetary"].ge(threshold)
    result["positive_profit"] = result["profit"].gt(0)
    if reference_date is None:
        reference = pd.Timestamp(result["last_order_date"].max()) + pd.Timedelta(days=1)
    else:
        reference = pd.Timestamp(reference_date)
    result["reference_date"] = reference.date().isoformat()
    return result


def validate_rfm(rfm: pd.DataFrame) -> None:
    """Comprueba el contrato mínimo de la tabla RFM."""
    required = set(RFM_COLUMNS).union({"high_monetary", "positive_profit", "reference_date"})
    missing = required.difference(rfm.columns)
    if missing:
        raise ValueError(f"Faltan columnas en RFM: {sorted(missing)}")
    if rfm["customer_id"].duplicated().any():
        raise ValueError("customer_id debe ser único en RFM.")
    if rfm[["recency", "frequency", "monetary", "profit"]].isna().any().any():
        raise ValueError("RFM contiene valores faltantes.")
    if (rfm["recency"] < 0).any():
        raise ValueError("recency no puede ser negativa.")
    if (rfm["frequency"] <= 0).any():
        raise ValueError("frequency debe ser positiva.")


def summarize_customer_value(rfm: pd.DataFrame) -> pd.DataFrame:
    """Compara clientes de alto y bajo valor monetario."""
    summary = (
        rfm.groupby("high_monetary", as_index=False, observed=True)
        .agg(
            clientes=("customer_id", "nunique"),
            ventas_totales=("monetary", "sum"),
            ventas_medias=("monetary", "mean"),
            beneficio_total=("profit", "sum"),
            frecuencia_media=("frequency", "mean"),
            proporcion_beneficio_positivo=("positive_profit", "mean"),
        )
        .reset_index(drop=True)
    )
    return summary


def select_high_value(rfm: pd.DataFrame) -> pd.DataFrame:
    """Devuelve los clientes del cuartil superior de Monetary."""
    return (
        rfm.loc[rfm["high_monetary"]]
        .sort_values("monetary", ascending=False)
        .reset_index(drop=True)
    )


def high_value_metrics(rfm: pd.DataFrame) -> dict[str, Any]:
    """Resumen de concentración de ventas y beneficio del grupo alto."""
    high = rfm.loc[rfm["high_monetary"]]
    total_sales = float(rfm["monetary"].sum())
    total_profit = float(rfm["profit"].sum())
    return {
        "clientes": len(high),
        "porcentaje_clientes": float(len(high) / len(rfm)),
        "ventas": float(high["monetary"].sum()),
        "beneficio": float(high["profit"].sum()),
        "participacion_ventas": float(high["monetary"].sum() / total_sales)
        if total_sales
        else float("nan"),
        "participacion_beneficio": float(high["profit"].sum() / total_profit)
        if total_profit
        else float("nan"),
    }
