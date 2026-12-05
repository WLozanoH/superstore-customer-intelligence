"""Valida el modelo semántico de Power BI contra los CSV del pipeline.

El script no necesita Power BI Desktop: reproduce los agregados que alimentan
FactVentas y las dimensiones, y los compara con reports/metrics.json.

Uso:
    python power_bi/scripts/validate_model.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
DOCS = ROOT / "power_bi" / "docs"

FACT_PATH = DATA / "processed" / "superstore_clean.csv"
PRODUCT_PATH = DATA / "final" / "product_dim.csv"
CUSTOMER_PATH = DATA / "final" / "customer_dim.csv"
RFM_PATH = DATA / "final" / "customer_rfm.csv"
SEGMENTS_PATH = DATA / "final" / "customer_segments.csv"
DISCOUNT_PATH = DATA / "final" / "modelo_descuentos.csv"
KMEANS_PATH = DATA / "final" / "kmeans_evaluation.csv"
METRICS_PATH = REPORTS / "metrics.json"


@dataclass
class Check:
    area: str
    check: str
    expected: str
    actual: str
    passed: bool


def fmt_money(value: float) -> str:
    return f"US$ {value:,.2f}"


def fmt_pct(value: float, decimals: int = 2) -> str:
    return f"{value * 100:.{decimals}f}%"


def close(actual: float, expected: float, tolerance: float = 0.01) -> bool:
    return abs(actual - expected) <= tolerance


def main() -> int:
    fact = pd.read_csv(FACT_PATH, parse_dates=["order_date", "ship_date"])
    product = pd.read_csv(PRODUCT_PATH)
    customer = pd.read_csv(CUSTOMER_PATH)
    rfm = pd.read_csv(RFM_PATH)
    segments = pd.read_csv(SEGMENTS_PATH)
    discounts = pd.read_csv(DISCOUNT_PATH)
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    overall = metrics["overall"]
    checks: list[Check] = []

    def add(area: str, check: str, expected, actual, passed: bool) -> None:
        checks.append(Check(area, check, str(expected), str(actual), passed))

    # ------------------------------------------------------------------
    # 1. Hecho y reconciliación con metrics.json
    # ------------------------------------------------------------------
    add("Hecho", "Líneas de pedido", overall["filas"], len(fact), len(fact) == overall["filas"])
    add("Hecho", "Pedidos distintos", overall["pedidos"], fact["order_id"].nunique(), fact["order_id"].nunique() == overall["pedidos"])
    add("Hecho", "Clientes distintos", overall["clientes"], fact["customer_id"].nunique(), fact["customer_id"].nunique() == overall["clientes"])
    add("Hecho", "Productos distintos", 1862, fact["product_id"].nunique(), fact["product_id"].nunique() == 1862)
    add("Hecho", "Ventas", fmt_money(overall["ventas"]), fmt_money(fact["sales"].sum()), close(fact["sales"].sum(), overall["ventas"]))
    add("Hecho", "Beneficio", fmt_money(overall["beneficio"]), fmt_money(fact["profit"].sum()), close(fact["profit"].sum(), overall["beneficio"]))
    margin = fact["profit"].sum() / fact["sales"].sum()
    add("Hecho", "Margen agregado", fmt_pct(overall["margen_agregado"], 4), fmt_pct(margin, 4), close(margin, overall["margen_agregado"], 0.0001))
    add("Hecho", "Fecha mínima", "2014-01-03", str(fact["order_date"].min().date()), str(fact["order_date"].min().date()) == "2014-01-03")
    add("Hecho", "Fecha máxima", "2017-12-30", str(fact["order_date"].max().date()), str(fact["order_date"].max().date()) == "2017-12-30")
    add("Hecho", "Nulos en claves", 0, int(fact[["order_id", "customer_id", "product_id", "order_date", "sales", "profit"]].isna().sum().sum()), fact[["order_id", "customer_id", "product_id", "order_date", "sales", "profit"]].isna().sum().sum() == 0)

    # ------------------------------------------------------------------
    # 2. Dimensiones y integridad referencial
    # ------------------------------------------------------------------
    add("Dimensiones", "Filas DimProducto", 1862, len(product), len(product) == 1862)
    add("Dimensiones", "product_id único", 0, int(product["product_id"].duplicated().sum()), product["product_id"].duplicated().sum() == 0)
    add("Dimensiones", "Nombres de producto repetidos", 44, int(product["product_name"].duplicated().sum()), product["product_name"].duplicated().sum() == 44)
    add("Dimensiones", "Filas DimCliente", 793, len(customer), len(customer) == 793)
    add("Dimensiones", "customer_id único", 0, int(customer["customer_id"].duplicated().sum()), customer["customer_id"].duplicated().sum() == 0)
    add("Dimensiones", "RFM: una fila por cliente", 793, len(rfm), len(rfm) == 793 and rfm["customer_id"].is_unique)
    add("Dimensiones", "Segmentos: una fila por cliente", 793, len(segments), len(segments) == 793 and segments["customer_id"].is_unique)

    missing_products = int((~fact["product_id"].isin(product["product_id"])).sum())
    missing_customers = int((~fact["customer_id"].isin(customer["customer_id"])).sum())
    missing_rfm = int((~customer["customer_id"].isin(rfm["customer_id"])).sum())
    missing_segments = int((~customer["customer_id"].isin(segments["customer_id"])).sum())
    add("Integridad", "Líneas sin producto en DimProducto", 0, missing_products, missing_products == 0)
    add("Integridad", "Líneas sin cliente en DimCliente", 0, missing_customers, missing_customers == 0)
    add("Integridad", "Clientes sin RFM", 0, missing_rfm, missing_rfm == 0)
    add("Integridad", "Clientes sin segmento", 0, missing_segments, missing_segments == 0)

    # ------------------------------------------------------------------
    # 3. RFM, alto valor y clusters
    # ------------------------------------------------------------------
    p75 = float(np.percentile(rfm["monetary"], 75))
    high_value = rfm[rfm["high_monetary"] == True]  # noqa: E712
    high_value_metrics = metrics["customers"]["high_value"]
    add("RFM", "Umbral P75 de Monetary", 3785.28, round(p75, 2), close(p75, 3785.276, 0.01))
    add("RFM", "Clientes alto valor", high_value_metrics["clientes"], len(high_value), len(high_value) == high_value_metrics["clientes"])
    add("RFM", "% clientes alto valor", fmt_pct(high_value_metrics["porcentaje_clientes"], 2), fmt_pct(len(high_value) / len(rfm), 2), close(len(high_value) / len(rfm), high_value_metrics["porcentaje_clientes"], 0.0001))
    add("RFM", "Clientes con beneficio negativo", 155, int((rfm["profit"] < 0).sum()), int((rfm["profit"] < 0).sum()) == 155)
    add("RFM", "Alto valor con beneficio negativo", 26, int(((rfm["high_monetary"] == True) & (rfm["profit"] < 0)).sum()), int(((rfm["high_monetary"] == True) & (rfm["profit"] < 0)).sum()) == 26)

    cluster_counts = segments["cluster"].value_counts().to_dict()
    add("Clusters", "Cluster 0: clientes", 284, int(cluster_counts.get(0, 0)), int(cluster_counts.get(0, 0)) == 284)
    add("Clusters", "Cluster 1: clientes", 509, int(cluster_counts.get(1, 0)), int(cluster_counts.get(1, 0)) == 509)
    add("Clusters", "k elegido", metrics["clusters"]["k"], 2, metrics["clusters"]["k"] == 2)
    add("Clusters", "Silhouette", round(metrics["clusters"]["silhouette"], 3), 0.350, close(metrics["clusters"]["silhouette"], 0.350101, 0.001))
    add("Clusters", "Estabilidad ARI", round(metrics["clusters"]["stability_ari"], 3), 0.917, close(metrics["clusters"]["stability_ari"], 0.916606, 0.001))
    add("Clusters", "Varianza PCA", fmt_pct(metrics["clusters"]["pca_variance"], 1), "87.5%", close(metrics["clusters"]["pca_variance"], 0.874990, 0.0001))

    # ------------------------------------------------------------------
    # 4. Lecturas de negocio que se usarán en el informe
    # ------------------------------------------------------------------
    fact["year"] = fact["order_date"].dt.year
    by_year = fact.groupby("year").agg(ventas=("sales", "sum"), beneficio=("profit", "sum"))
    by_year["margen"] = by_year["beneficio"] / by_year["ventas"]
    sales_yoy = by_year.loc[2017, "ventas"] / by_year.loc[2016, "ventas"] - 1
    profit_yoy = by_year.loc[2017, "beneficio"] / by_year.loc[2016, "beneficio"] - 1
    margin_pp = (by_year.loc[2017, "margen"] - by_year.loc[2016, "margen"]) * 100
    add("Negocio", "Ventas 2017 vs 2016", "+20.36%", fmt_pct(sales_yoy, 2), close(sales_yoy, 0.203560, 0.0001))
    add("Negocio", "Beneficio 2017 vs 2016", "+14.24%", fmt_pct(profit_yoy, 2), close(profit_yoy, 0.142357, 0.0001))
    add("Negocio", "Margen 2017 vs 2016", "-0.68 pp", f"{margin_pp:+.2f} pp", close(margin_pp, -0.6828, 0.01))

    by_category = fact.groupby("category").agg(ventas=("sales", "sum"), beneficio=("profit", "sum"))
    by_category["share_sales"] = by_category["ventas"] / by_category["ventas"].sum()
    by_category["share_profit"] = by_category["beneficio"] / by_category["beneficio"].sum()
    furniture = by_category.loc["Furniture"]
    add("Negocio", "Furniture: % ventas", "32.29%", fmt_pct(furniture["share_sales"], 2), close(furniture["share_sales"], 0.322919, 0.0001))
    add("Negocio", "Furniture: % beneficio", "6.45%", fmt_pct(furniture["share_profit"], 2), close(furniture["share_profit"], 0.064465, 0.0001))

    by_region = fact.groupby("region").agg(ventas=("sales", "sum"), beneficio=("profit", "sum"))
    by_region["margen"] = by_region["beneficio"] / by_region["ventas"]
    expected_region_margin = {"Central": 0.0792, "East": 0.1349, "South": 0.1193, "West": 0.1494}
    for region, expected in expected_region_margin.items():
        actual = float(by_region.loc[region, "margen"])
        add("Negocio", f"Margen {region}", fmt_pct(expected, 2), fmt_pct(actual, 2), close(actual, expected, 0.0001))

    product_profit = fact.groupby("product_id").agg(ventas=("sales", "sum"), beneficio=("profit", "sum"))
    raw_negative_products = product_profit[product_profit["beneficio"] < 0]
    negative_products = product_profit[product_profit["beneficio"] < -0.01]
    add("Negocio", "Productos con pérdida material (< -US$0.01)", 299, len(negative_products), len(negative_products) == 299)
    add("Negocio", "Ventas de productos con pérdida material", fmt_money(543_386.62), fmt_money(negative_products["ventas"].sum()), close(negative_products["ventas"].sum(), 543_386.62))
    add("Negocio", "Beneficio de productos con pérdida material", fmt_money(-76_721.13), fmt_money(negative_products["beneficio"].sum()), close(negative_products["beneficio"].sum(), -76_721.13))
    add("Negocio", "Productos con beneficio negativo (raw < 0)", 301, len(raw_negative_products), len(raw_negative_products) == 301)

    # ------------------------------------------------------------------
    # 5. Modelo de descuentos
    # ------------------------------------------------------------------
    main_model = discounts[(discounts["modelo"] == "principal_sin_ventas") & (discounts["termino"] == "discount")].iloc[0]
    add("Descuentos", "Coeficiente principal", "-249.6729", f"{main_model['coeficiente']:.4f}", close(main_model["coeficiente"], -249.672892, 0.0001))
    add("Descuentos", "IC 95% inferior", "-284.5236", f"{main_model['ic_95_inferior']:.4f}", close(main_model["ic_95_inferior"], -284.523574, 0.0001))
    add("Descuentos", "IC 95% superior", "-214.8222", f"{main_model['ic_95_superior']:.4f}", close(main_model["ic_95_superior"], -214.822210, 0.0001))
    add("Descuentos", "R²", "0.0571", f"{main_model['r2']:.4f}", close(main_model["r2"], 0.057106, 0.0001))
    add("Descuentos", "Observaciones", 9993, int(main_model["observaciones"]), int(main_model["observaciones"]) == 9993)

    # ------------------------------------------------------------------
    # 6. Evaluación K-Means
    # ------------------------------------------------------------------
    kmeans = pd.read_csv(KMEANS_PATH)
    best = kmeans.loc[kmeans["silhouette"].idxmax()]
    add("K-Means", "k con mayor silhouette", 2, int(best["k"]), int(best["k"]) == 2)
    add("K-Means", "Silhouette del k óptimo", 0.350, round(float(best["silhouette"]), 3), close(float(best["silhouette"]), 0.350101, 0.001))

    passed = sum(1 for c in checks if c.passed)
    failed = len(checks) - passed
    status = "OK" if failed == 0 else "REVISAR"

    DOCS.mkdir(parents=True, exist_ok=True)
    lines = [
        "# QA del modelo semántico",
        "",
        "Validación reproducible entre los CSV del pipeline, el modelo de Power BI y `reports/metrics.json`.",
        "",
        f"- **Resultado:** {status}",
        f"- **Checks:** {passed}/{len(checks)} correctos",
        f"- **Generado por:** `power_bi/scripts/validate_model.py`",
        "",
        "## Resumen",
        "",
        "| Área | Check | Esperado | Obtenido | Estado |",
        "|---|---|---:|---:|---|",
    ]
    for c in checks:
        mark = "OK" if c.passed else "FALLA"
        lines.append(f"| {c.area} | {c.check} | {c.expected} | {c.actual} | {mark} |")

    lines += [
        "",
        "## Criterios",
        "",
        "- Tolerancia monetaria: US$ 0.01.",
        "- Tolerancia porcentual: 0.01 puntos porcentuales salvo indicación.",
        "- El hecho se valida a grano de línea; pedidos y clientes se validan con `DISTINCTCOUNT`.",
        "- La integridad referencial exige que el 100% de las claves del hecho existan en sus dimensiones.",
        "- El umbral de alto valor es el percentil 75 de Monetary del snapshot RFM.",
        "",
        "## Notas",
        "",
        "- `reports/metrics.json` es la fuente de verdad de la última ejecución del pipeline.",
        "- `FactVentas` se refresca en Power BI Desktop desde `data/processed/superstore_clean.csv`.",
        "- `DimCliente` combina `customer_dim.csv`, `customer_rfm.csv` y `customer_segments.csv`.",
        "- Las tablas `ModeloDescuentos`, `EvaluacionKMeans`, `ControlPipeline` y `ParametrosModelo` son desconectadas y solo alimentan evidencia y control.",
        "- Dos productos tienen beneficio de -1.8e-15 y -7.1e-15 (ruido de coma flotante). El informe usa pérdida material (< -US$0.01): 299 productos y US$543,386.62 en ventas. El conteo estricto `< 0` del pipeline es 301 y US$548,418.13.",
        "",
    ]
    (DOCS / "qa.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"QA: {status} ({passed}/{len(checks)} checks)")
    if failed:
        for c in checks:
            if not c.passed:
                print(f"  FALLA: [{c.area}] {c.check}: esperado={c.expected}, obtenido={c.actual}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
