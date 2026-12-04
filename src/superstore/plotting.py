"""Visualizaciones reutilizables del análisis comercial."""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

# Paleta semántica para distinguir resultados positivos y negativos.
POSITIVE_COLOR = "#2ca02c"
NEGATIVE_COLOR = "#d62728"
NEUTRAL_COLOR = "#4c72b0"


def _prepare() -> None:
    """Aplica un tema uniforme de Seaborn a todas las figuras del proyecto."""
    sns.set_theme(style="whitegrid", palette="deep", context="notebook")
    plt.rcParams.update(
        {
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "axes.edgecolor": "#4a4a4a",
            "axes.linewidth": 0.8,
            "grid.alpha": 0.35,
            "legend.frameon": True,
            "legend.framealpha": 0.9,
        }
    )


def _save(figure: plt.Figure, path: Path | str, dpi: int) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(destination, dpi=dpi, bbox_inches="tight")
    return destination


def _currency_axis(axis: plt.Axes, name: str = "y") -> None:
    """Formatea un eje como importe monetario sin decimales."""
    formatter = mticker.FuncFormatter(lambda value, _: f"${value:,.0f}")
    getattr(axis, f"{name}axis").set_major_formatter(formatter)


def _annotate_bars(axis: plt.Axes, *, fmt: str = "${:,.0f}", fontsize: int = 8) -> None:
    """Añade etiquetas numéricas a las barras ya dibujadas por Seaborn."""
    for container in axis.containers:
        axis.bar_label(container, fmt=fmt, padding=3, fontsize=fontsize)


def _profit_palette(values: pd.Series, labels: pd.Series) -> dict[object, str]:
    """Asigna verde a beneficios positivos y rojo a los negativos."""
    return {
        label: POSITIVE_COLOR if value >= 0 else NEGATIVE_COLOR
        for label, value in zip(labels, values, strict=True)
    }


def plot_monthly_trend(
    monthly: pd.DataFrame,
    path: Path | str,
    *,
    dpi: int = 160,
) -> plt.Figure:
    _prepare()
    figure, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True)

    sns.lineplot(
        data=monthly,
        x="periodo",
        y="ventas",
        marker="o",
        markersize=5,
        linewidth=2.2,
        color=NEUTRAL_COLOR,
        ax=axes[0],
    )
    axes[0].set(title="Ventas por mes", xlabel="", ylabel="Ventas")
    _currency_axis(axes[0])

    sns.lineplot(
        data=monthly,
        x="periodo",
        y="beneficio",
        marker="o",
        markersize=5,
        linewidth=2.2,
        color="darkorange",
        ax=axes[1],
    )
    axes[1].axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[1].set(title="Beneficio por mes", xlabel="Mes", ylabel="Beneficio")
    _currency_axis(axes[1])

    for axis in axes:
        axis.tick_params(axis="x", labelrotation=60)
        sns.despine(ax=axis)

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

    by_sales = regional.sort_values("ventas", ascending=False)
    sns.barplot(
        data=by_sales,
        x="region",
        y="ventas",
        hue="region",
        palette="Blues",
        legend=False,
        ax=axes[0],
    )
    axes[0].set(title="Ventas por región", xlabel="Región", ylabel="Ventas")
    _currency_axis(axes[0])
    _annotate_bars(axes[0])

    by_profit = regional.sort_values("beneficio", ascending=False)
    sns.barplot(
        data=by_profit,
        x="region",
        y="beneficio",
        hue="region",
        palette=_profit_palette(by_profit["beneficio"], by_profit["region"]),
        legend=False,
        ax=axes[1],
    )
    axes[1].axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[1].set(title="Beneficio por región", xlabel="Región", ylabel="Beneficio")
    _currency_axis(axes[1])
    _annotate_bars(axes[1])

    for axis in axes:
        axis.tick_params(axis="x", labelrotation=20)
        sns.despine(ax=axis)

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
    ordered = segments.sort_values("ventas")
    sns.barplot(
        data=ordered,
        x="ventas",
        y="segment",
        hue="segment",
        palette="crest",
        legend=False,
        ax=axis,
    )
    axis.set(
        title="Ventas por segmento comercial",
        xlabel="Ventas",
        ylabel="Segmento",
    )
    _currency_axis(axis, "x")
    _annotate_bars(axis)
    axis.margins(x=0.12)
    sns.despine(ax=axis)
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
        palette={"Menor beneficio": NEGATIVE_COLOR, "Mayor beneficio": POSITIVE_COLOR},
        dodge=False,
        ax=axis,
    )
    axis.axvline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axis.set(
        title="Subcategorías con beneficios extremos",
        xlabel="Beneficio acumulado",
        ylabel="Subcategoría",
    )
    _currency_axis(axis, "x")
    _annotate_bars(axis)
    axis.margins(x=0.12)
    axis.legend(title="Grupo", loc="lower left")
    sns.despine(ax=axis)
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

    ordered_summary = summary.copy()
    sns.barplot(
        data=ordered_summary,
        x="rango_descuento",
        y="beneficio",
        hue="rango_descuento",
        palette=_profit_palette(ordered_summary["beneficio"], ordered_summary["rango_descuento"]),
        legend=False,
        ax=axes[0],
    )
    axes[0].axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[0].set(
        title="Beneficio acumulado por rango de descuento",
        xlabel="Rango de descuento",
        ylabel="Beneficio",
    )
    axes[0].tick_params(axis="x", labelrotation=35)
    _currency_axis(axes[0])
    _annotate_bars(axes[0])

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
            hue="rango_descuento",
            palette="vlag",
            showfliers=False,
            legend=False,
            ax=axes[1],
        )
    axes[1].axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[1].set(
        title="Distribución del beneficio por rango",
        xlabel="Rango de descuento",
        ylabel="Beneficio por línea",
    )
    axes[1].tick_params(axis="x", labelrotation=35)
    _currency_axis(axes[1])

    for axis in axes:
        sns.despine(ax=axis)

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

    sns.histplot(
        data=rfm,
        x="recency",
        bins=25,
        kde=True,
        color=NEUTRAL_COLOR,
        edgecolor="white",
        linewidth=0.4,
        ax=axes[0],
    )
    axes[0].axvline(
        rfm["recency"].median(),
        color=NEGATIVE_COLOR,
        linestyle="--",
        linewidth=1.4,
        label=f"Mediana: {rfm['recency'].median():.0f} días",
    )
    axes[0].set(
        title="Recencia de clientes",
        xlabel="Días desde la última compra",
        ylabel="Clientes",
    )
    axes[0].legend()

    sns.histplot(
        data=rfm,
        x="frequency",
        discrete=True,
        color="slateblue",
        edgecolor="white",
        linewidth=0.4,
        ax=axes[1],
    )
    axes[1].axvline(
        rfm["frequency"].median(),
        color=NEGATIVE_COLOR,
        linestyle="--",
        linewidth=1.4,
        label=f"Mediana: {rfm['frequency'].median():.0f} pedidos",
    )
    axes[1].set(
        title="Frecuencia de pedidos distintos",
        xlabel="Pedidos por cliente",
        ylabel="Clientes",
    )
    axes[1].legend()

    for axis in axes:
        sns.despine(ax=axis)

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
        size="frequency",
        sizes=(30, 240),
        palette={False: NEUTRAL_COLOR, True: "darkorange"},
        alpha=0.75,
        edgecolor="white",
        linewidth=0.4,
        ax=axis,
    )
    axis.axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axis.set(
        title="Ventas acumuladas y beneficio por cliente",
        xlabel="Monetary: ventas acumuladas",
        ylabel="Beneficio acumulado",
    )
    _currency_axis(axis, "x")
    _currency_axis(axis, "y")
    axis.legend(title="Alto valor / pedidos", loc="upper left")
    sns.despine(ax=axis)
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

    sns.lineplot(
        data=evaluation,
        x="k",
        y="inertia",
        marker="o",
        markersize=6,
        linewidth=2,
        color=NEUTRAL_COLOR,
        ax=axes[0],
    )
    axes[0].set(title="Inertia por número de clusters", xlabel="k", ylabel="Inertia")

    sns.lineplot(
        data=evaluation,
        x="k",
        y="silhouette",
        marker="o",
        markersize=6,
        linewidth=2,
        color="darkorange",
        ax=axes[1],
    )
    best = evaluation.loc[evaluation["silhouette"].idxmax()]
    axes[1].axvline(best["k"], color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[1].scatter(
        best["k"],
        best["silhouette"],
        s=110,
        color="darkorange",
        edgecolor="black",
        zorder=5,
    )
    axes[1].annotate(
        f"k={int(best['k'])}\nsilhouette={best['silhouette']:.3f}",
        xy=(best["k"], best["silhouette"]),
        xytext=(8, 8),
        textcoords="offset points",
        fontsize=8,
    )
    axes[1].set(
        title="Silhouette por número de clusters",
        xlabel="k",
        ylabel="Silhouette",
    )

    for axis in axes:
        sns.despine(ax=axis)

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
        s=55,
        edgecolor="white",
        linewidth=0.4,
        ax=axis,
    )
    axis.set(
        title="Clusters RFM proyectados con PCA",
        xlabel="Componente principal 1",
        ylabel="Componente principal 2",
    )
    axis.legend(title="Cluster", loc="best")
    sns.despine(ax=axis)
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
        palette="mako",
        legend=False,
        ax=axes[0],
    )
    axes[0].set(title="Clientes por cluster", xlabel="Cluster", ylabel="Clientes")
    _annotate_bars(axes[0], fmt="{:,.0f}")

    sns.barplot(
        data=profiles,
        x="cluster",
        y="aggregate_margin",
        hue="cluster",
        palette="mako",
        legend=False,
        ax=axes[1],
    )
    axes[1].axhline(0, color="black", linewidth=1, linestyle="--", alpha=0.6)
    axes[1].yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1.0, decimals=1))
    axes[1].set(
        title="Margen agregado por cluster",
        xlabel="Cluster",
        ylabel="Beneficio / ventas",
    )
    _annotate_bars(axes[1], fmt="{:.1%}")

    for axis in axes:
        sns.despine(ax=axis)

    _save(figure, path, dpi)
    return figure
