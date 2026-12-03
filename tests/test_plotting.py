"""Pruebas de las visualizaciones reutilizables."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from superstore.plotting import (
    plot_cluster_profiles,
    plot_clusters_pca,
    plot_customer_value,
    plot_discounts,
    plot_kmeans_evaluation,
    plot_monthly_trend,
    plot_recency_frequency,
    plot_regional_performance,
    plot_segment_sales,
    plot_subcategory_extremes,
)


def _monthly() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "periodo": ["2024-01", "2024-02", "2024-03"],
            "ventas": [100.0, 150.0, 120.0],
            "beneficio": [20.0, 30.0, 15.0],
        }
    )


def _regional() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "region": ["East", "West", "Central", "South"],
            "ventas": [100.0, 200.0, 150.0, 80.0],
            "beneficio": [20.0, 40.0, 10.0, 12.0],
        }
    )


def _segments() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "segment": ["Consumer", "Corporate", "Home Office"],
            "ventas": [100.0, 80.0, 60.0],
        }
    )


def _subcategories() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "sub_category": [f"Sub {index}" for index in range(12)],
            "beneficio": [float(value) for value in range(-6, 6)],
        }
    )


def _discounts() -> tuple[pd.DataFrame, pd.DataFrame]:
    summary = pd.DataFrame(
        {
            "rango_descuento": ["0-5 %", "5-10 %", "10-20 %"],
            "beneficio": [10.0, -5.0, -20.0],
        }
    )
    lines = pd.DataFrame(
        {
            "rango_descuento": ["0-5 %", "5-10 %", "10-20 %", "0-5 %"],
            "profit": [5.0, -2.0, -8.0, 6.0],
        }
    )
    return summary, lines


def _rfm() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "recency": [1, 10, 30, 60],
            "frequency": [1, 2, 3, 4],
            "monetary": [100.0, 500.0, 900.0, 1200.0],
            "profit": [10.0, 50.0, -20.0, 80.0],
            "high_monetary": [False, False, True, True],
        }
    )


def _evaluation() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "k": [2, 3, 4],
            "inertia": [300.0, 200.0, 150.0],
            "silhouette": [0.4, 0.35, 0.3],
        }
    )


def _clusters() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "pca_1": [0.1, -0.2, 0.3, -0.4],
            "pca_2": [0.2, 0.1, -0.3, -0.2],
            "cluster": [0, 0, 1, 1],
        }
    )


def _profiles() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "cluster": [0, 1],
            "customer_count": [10, 20],
            "aggregate_margin": [0.05, 0.15],
        }
    )


def test_all_plots_write_files(tmp_path) -> None:
    figures = [
        plot_monthly_trend(_monthly(), tmp_path / "monthly.png", dpi=60),
        plot_regional_performance(_regional(), tmp_path / "regional.png", dpi=60),
        plot_segment_sales(_segments(), tmp_path / "segments.png", dpi=60),
        plot_subcategory_extremes(_subcategories(), tmp_path / "subs.png", dpi=60),
        plot_discounts(
            _discounts()[0],
            _discounts()[1],
            tmp_path / "discounts.png",
            dpi=60,
        ),
        plot_recency_frequency(_rfm(), tmp_path / "rfm.png", dpi=60),
        plot_customer_value(_rfm(), tmp_path / "value.png", dpi=60),
        plot_kmeans_evaluation(_evaluation(), tmp_path / "evaluation.png", dpi=60),
        plot_clusters_pca(_clusters(), tmp_path / "clusters.png", dpi=60),
        plot_cluster_profiles(_profiles(), tmp_path / "profiles.png", dpi=60),
    ]

    for figure in figures:
        assert figure is not None
        plt.close(figure)

    for name in (
        "monthly.png",
        "regional.png",
        "segments.png",
        "subs.png",
        "discounts.png",
        "rfm.png",
        "value.png",
        "evaluation.png",
        "clusters.png",
        "profiles.png",
    ):
        assert (tmp_path / name).is_file()
