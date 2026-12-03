"""Visualizaciones reutilizables del análisis comercial."""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def _prepare() -> None:
    sns.set_theme(style="whitegrid", palette="deep")


def _save(figure: plt.Figure, path: Path | str, dpi: int) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(destination, dpi=dpi, bbox_inches="tight")
    return destination


def plot_monthly_trend(
    monthly: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True)
    sns.lineplot(data=monthly, x="periodo", y="ventas", ax=axes[0])
    axes[0].set(title="Ventas por mes", xlabel="", ylabel="Ventas")
    sns.lineplot(
        data=monthly,
        x="periodo",
        y="beneficio",
        ax=axes[1],
        color="darkorange",
    )
    axes[1].set(title="Beneficio por mes", xlabel="Mes", ylabel="Beneficio")
    for axis in axes:
        axis.tick_params(axis="x", labelrotation=60)
    _save(figure, path, dpi)
    return figure


def plot_regional_performance(
    regional: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.barplot(data=regional, x="region", y="ventas", ax=axes[0], color="steelblue")
    axes[0].set(title="Ventas por región", xlabel="Región", ylabel="Ventas")
    sns.barplot(
        data=regional,
        x="region",
        y="beneficio",
        ax=axes[1],
        color="darkorange",
    )
    axes[1].set(title="Beneficio por región", xlabel="Región", ylabel="Beneficio")
    _save(figure, path, dpi)
    return figure


def plot_segment_sales(
    segments: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axis = plt.subplots(figsize=(9, 5))
    sns.barplot(
        data=segments,
        x="segment",
        y="ventas",
        ax=axis,
        color="slateblue",
    )
    axis.set(
        title="Ventas por segmento comercial",
        xlabel="Segmento",
        ylabel="Ventas",
    )
    _save(figure, path, dpi)
    return figure


def plot_subcategory_extremes(
    subcategories: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
    limit: int = 10,
) -> plt.Figure:
    _prepare()
    extremes = pd.concat(
        [
            subcategories.nsmallest(limit, "beneficio").assign(grupo="Menor beneficio"),
            subcategories.nlargest(limit, "beneficio").assign(grupo="Mayor beneficio"),
        ]
    ).sort_values("beneficio")

    figure, axis = plt.subplots(figsize=(11, 8))
    sns.barplot(
        data=extremes,
        x="beneficio",
        y="sub_category",
        hue="grupo",
        ax=axis,
    )
    axis.set(
        title="Subcategorías con beneficios extremos",
        xlabel="Beneficio acumulado",
        ylabel="Subcategoría",
    )
    _save(figure, path, dpi)
    return figure


def plot_discounts(
    summary: pd.DataFrame,
    lines: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.barplot(
        data=summary,
        x="rango_descuento",
        y="beneficio",
        ax=axes[0],
        color="darkorange",
    )
    axes[0].set(
        title="Beneficio acumulado por rango de descuento",
        xlabel="Rango de descuento",
        ylabel="Beneficio",
    )
    axes[0].tick_params(axis="x", labelrotation=35)
    with warnings.catch_warnings():
        # Seaborn todavía pasa ``vert`` a matplotlib 3.11; ocultamos solo ese aviso.
        warnings.filterwarnings(
            "ignore",
            message="vert: bool was deprecated",
            category=DeprecationWarning,
        )
        sns.boxplot(
            data=lines,
            x="rango_descuento",
            y="profit",
            showfliers=False,
            ax=axes[1],
        )
    axes[1].set(
        title="Distribución del beneficio por rango",
        xlabel="Rango de descuento",
        ylabel="Beneficio por línea",
    )
    axes[1].tick_params(axis="x", labelrotation=35)
    _save(figure, path, dpi)
    return figure


def plot_recency_frequency(
    rfm: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.histplot(data=rfm, x="recency", bins=25, ax=axes[0], color="steelblue")
    axes[0].set(
        title="Recencia de clientes",
        xlabel="Días desde la última compra",
        ylabel="Clientes",
    )
    sns.histplot(
        data=rfm,
        x="frequency",
        discrete=True,
        ax=axes[1],
        color="slateblue",
    )
    axes[1].set(
        title="Frecuencia de pedidos distintos",
        xlabel="Pedidos por cliente",
        ylabel="Clientes",
    )
    _save(figure, path, dpi)
    return figure


def plot_customer_value(
    rfm: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axis = plt.subplots(figsize=(10, 6))
    sns.scatterplot(
        data=rfm,
        x="monetary",
        y="profit",
        hue="high_monetary",
        palette={False: "steelblue", True: "darkorange"},
        alpha=0.75,
        ax=axis,
    )
    axis.axhline(0, color="black", linewidth=1, linestyle="--")
    axis.set(
        title="Ventas acumuladas y beneficio por cliente",
        xlabel="Monetary: ventas acumuladas",
        ylabel="Beneficio acumulado",
    )
    _save(figure, path, dpi)
    return figure


def plot_kmeans_evaluation(
    evaluation: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sns.lineplot(data=evaluation, x="k", y="inertia", marker="o", ax=axes[0])
    axes[0].set(title="Inertia por número de clusters", xlabel="k", ylabel="Inertia")
    sns.lineplot(
        data=evaluation,
        x="k",
        y="silhouette",
        marker="o",
        ax=axes[1],
        color="darkorange",
    )
    axes[1].set(
        title="Silhouette por número de clusters",
        xlabel="k",
        ylabel="Silhouette",
    )
    _save(figure, path, dpi)
    return figure


def plot_clusters_pca(
    segments: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axis = plt.subplots(figsize=(10, 7))
    sns.scatterplot(
        data=segments,
        x="pca_1",
        y="pca_2",
        hue="cluster",
        palette="viridis",
        alpha=0.8,
        s=45,
        ax=axis,
    )
    axis.set(
        title="Clusters RFM proyectados con PCA",
        xlabel="Componente principal 1",
        ylabel="Componente principal 2",
    )
    _save(figure, path, dpi)
    return figure


def plot_cluster_profiles(
    profiles: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.barplot(
        data=profiles,
        x="cluster",
        y="customer_count",
        hue="cluster",
        legend=False,
        ax=axes[0],
    )
    axes[0].set(title="Clientes por cluster", xlabel="Cluster", ylabel="Clientes")
    sns.barplot(
        data=profiles,
        x="cluster",
        y="aggregate_margin",
        hue="cluster",
        legend=False,
        ax=axes[1],
    )
    axes[1].axhline(0, color="black", linewidth=1, linestyle="--")
    axes[1].set(
        title="Margen agregado por cluster",
        xlabel="Cluster",
        ylabel="Beneficio / ventas",
    )
    _save(figure, path, dpi)
    return figure
