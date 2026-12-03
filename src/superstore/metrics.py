"""Métricas comerciales, agregaciones y asociación de descuentos."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import spearmanr


def overall_metrics(data: pd.DataFrame) -> dict[str, Any]:
    """Indicadores generales del negocio."""
    sales = float(data["sales"].sum())
    profit = float(data["profit"].sum())
    orders = int(data["order_id"].nunique())
    customers = int(data["customer_id"].nunique())

    return {
        "filas": len(data),
        "clientes": customers,
        "pedidos": orders,
        "ventas": sales,
        "beneficio": profit,
        "margen_agregado": profit / sales if sales else float("nan"),
        "ventas_por_pedido": sales / orders if orders else float("nan"),
    }


def monthly_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Ventas, beneficio, pedidos y clientes por mes."""
    monthly = (
        data.assign(periodo=data["order_date"].dt.to_period("M").astype(str))
        .groupby("periodo", as_index=False, observed=True)
        .agg(
            ventas=("sales", "sum"),
            beneficio=("profit", "sum"),
            pedidos=("order_id", "nunique"),
            clientes=("customer_id", "nunique"),
        )
        .sort_values("periodo")
        .reset_index(drop=True)
    )
    monthly["margen_agregado"] = monthly["beneficio"] / monthly["ventas"]
    return monthly


def performance_summary(
    data: pd.DataFrame,
    dimensions: Sequence[str],
) -> pd.DataFrame:
    """Resume ventas, beneficio, pedidos, clientes y margen por dimensión."""
    missing = [column for column in dimensions if column not in data.columns]
    if missing:
        raise ValueError(f"Faltan dimensiones para el resumen: {missing}")

    summary = (
        data.groupby(list(dimensions), as_index=False, observed=True)
        .agg(
            ventas=("sales", "sum"),
            beneficio=("profit", "sum"),
            pedidos=("order_id", "nunique"),
            clientes=("customer_id", "nunique"),
        )
        .reset_index(drop=True)
    )
    summary["margen_agregado"] = summary["beneficio"] / summary["ventas"]
    return summary


def product_profitability(
    data: pd.DataFrame,
    product_dimension: pd.DataFrame,
) -> pd.DataFrame:
    """Rentabilidad por ``product_id`` enriquecida con la dimensión canónica."""
    grouped = (
        data.groupby("product_id", as_index=False, observed=True)
        .agg(
            ventas=("sales", "sum"),
            beneficio=("profit", "sum"),
            unidades=("quantity", "sum"),
        )
        .reset_index(drop=True)
    )
    result = grouped.merge(
        product_dimension[["product_id", "product_name", "category", "sub_category"]],
        on="product_id",
        how="left",
        validate="one_to_one",
    )
    result["margen_agregado"] = result["beneficio"] / result["ventas"]
    return result[
        [
            "product_id",
            "product_name",
            "category",
            "sub_category",
            "ventas",
            "beneficio",
            "unidades",
            "margen_agregado",
        ]
    ].sort_values("beneficio", ascending=False, ignore_index=True)


def discount_summary(
    data: pd.DataFrame,
    bins: Sequence[float],
    labels: Sequence[str],
) -> pd.DataFrame:
    """Resumen de líneas, ventas, beneficio y margen por rango de descuento."""
    work = data.assign(
        rango_descuento=pd.cut(
            data["discount"],
            bins=list(bins),
            labels=list(labels),
            include_lowest=True,
        )
    )
    summary = (
        work.groupby("rango_descuento", as_index=False, observed=True)
        .agg(
            lineas=("order_id", "size"),
            ventas=("sales", "sum"),
            beneficio=("profit", "sum"),
            beneficio_medio=("profit", "mean"),
            descuento_medio=("discount", "mean"),
        )
        .reset_index(drop=True)
    )
    summary["margen_agregado"] = summary["beneficio"] / summary["ventas"]
    return summary


def format_p_value(p_value: float) -> str:
    """Formatea un p-valor evitando presentar underflow como cero exacto."""
    if pd.isna(p_value):
        return "NA"
    if p_value == 0.0:
        return "< 1e-300 (límite numérico)"
    return f"{p_value:.3g}"


def spearman_association(data: pd.DataFrame) -> dict[str, Any]:
    """Correlación de Spearman entre descuento y beneficio por línea."""
    rho, p_value = spearmanr(data["discount"], data["profit"])
    return {
        "rho": float(rho),
        "p_value": float(p_value),
        "p_value_display": format_p_value(float(p_value)),
    }


def _discount_formula(data: pd.DataFrame, *, include_sales: bool) -> str:
    terms = ["discount"]
    for column in ("region", "category"):
        if data[column].nunique(dropna=True) > 1:
            terms.append(f"C({column})")
    if data["order_year"].nunique(dropna=True) > 1:
        terms.append("C(order_year)")
    if include_sales:
        terms.append("sales")
    return "profit ~ " + " + ".join(terms)


def fit_discount_models(data: pd.DataFrame) -> pd.DataFrame:
    """Ajusta modelos observacionales con errores agrupados por pedido.

    El modelo principal evita ``sales`` porque puede ser un mediador entre
    descuento y beneficio. El modelo de sensibilidad lo incluye para mostrar
    cuánto cambia la asociación. Ninguno identifica un efecto causal.
    """
    columns = [
        "profit",
        "discount",
        "sales",
        "region",
        "category",
        "order_id",
        "order_date",
    ]
    work = data[columns].copy()
    work["order_year"] = work["order_date"].dt.year.astype("int64")
    work = work.dropna(subset=["profit", "discount", "sales", "region", "category", "order_id"])
    if work.empty:
        raise ValueError("No hay datos suficientes para ajustar el modelo de descuentos.")

    rows: list[dict[str, Any]] = []
    for name, include_sales in (("principal_sin_ventas", False), ("sensibilidad_con_ventas", True)):
        formula = _discount_formula(work, include_sales=include_sales)
        model = smf.ols(formula, data=work).fit(
            cov_type="cluster",
            cov_kwds={"groups": work["order_id"]},
        )
        confidence = model.conf_int()
        for term in model.params.index:
            if not term.startswith("discount"):
                continue
            rows.append(
                {
                    "modelo": name,
                    "formula": formula,
                    "termino": term,
                    "coeficiente": float(model.params[term]),
                    "error_estandar_cluster": float(model.bse[term]),
                    "p_valor": float(model.pvalues[term]),
                    "ic_95_inferior": float(confidence.loc[term, 0]),
                    "ic_95_superior": float(confidence.loc[term, 1]),
                    "observaciones": int(model.nobs),
                    "r2": float(model.rsquared),
                }
            )

    return pd.DataFrame(rows)
