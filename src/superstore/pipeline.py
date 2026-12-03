"""Orquestación del pipeline analítico y CLI."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd

from superstore.config import Settings, load_settings
from superstore.etl import (
    build_customer_dimension,
    build_product_dimension,
    build_quality_summary,
    clean_superstore,
)
from superstore.ingest import ensure_source
from superstore.io import (
    build_manifest,
    git_commit,
    jsonable,
    package_versions,
    read_raw,
    sha256_file,
    write_csv,
    write_json,
)
from superstore.metrics import (
    discount_summary,
    fit_discount_models,
    monthly_summary,
    overall_metrics,
    performance_summary,
    product_profitability,
    spearman_association,
)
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
from superstore.reporting import write_reports
from superstore.rfm import (
    add_customer_flags,
    build_rfm,
    high_value_metrics,
    select_high_value,
    summarize_customer_value,
    validate_rfm,
)
from superstore.segmentation import (
    evaluate_k,
    fit_segmentation,
    prepare_features,
    profile_clusters,
    save_segmentation_artifacts,
    select_best_k,
)


def _run_id(project_root: Path) -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    commit = git_commit(project_root)
    return f"{timestamp}-{commit[:7]}" if commit else timestamp


def _discount_lines(clean: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    return clean.assign(
        rango_descuento=pd.cut(
            clean["discount"],
            bins=list(settings.discount_bins),
            labels=list(settings.discount_labels),
            include_lowest=True,
        )
    )


def _build_payload(
    *,
    settings: Settings,
    run_id: str,
    source_path: Path | str,
    source_sha256: str,
    clean_report: dict[str, Any],
    overall: dict[str, Any],
    monthly: pd.DataFrame,
    regional: pd.DataFrame,
    segment_performance: pd.DataFrame,
    category: pd.DataFrame,
    subcategory: pd.DataFrame,
    products: pd.DataFrame,
    discounts: pd.DataFrame,
    spearman: dict[str, Any],
    models: pd.DataFrame,
    rfm: pd.DataFrame,
    value_summary: pd.DataFrame,
    high_value: dict[str, Any],
    evaluation: pd.DataFrame,
    profiles: pd.DataFrame,
    pca_variance: float,
    k: int,
) -> dict[str, Any]:
    selected = evaluation.loc[evaluation["k"] == k].iloc[0]
    reference_date = str(rfm["reference_date"].iloc[0])
    payload = {
        "run": {
            "run_id": run_id,
            "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
            "source_path": str(source_path),
            "source_sha256": source_sha256,
            "source_dataset": settings.source_dataset,
            "reference_date": reference_date,
            "git_commit": git_commit(settings.project_root),
            "package_versions": package_versions(),
        },
        "overall": overall,
        "quality": clean_report,
        "regions": regional.sort_values("ventas", ascending=False).to_dict("records"),
        "segments": segment_performance.sort_values("ventas", ascending=False).to_dict("records"),
        "categories": category.sort_values("beneficio", ascending=False).to_dict("records"),
        "subcategories": subcategory.sort_values("beneficio", ascending=False).to_dict("records"),
        "products": {
            "count": len(products),
            "top_profit": products.head(10).to_dict("records"),
            "bottom_profit": products.tail(10).to_dict("records"),
        },
        "monthly": monthly.to_dict("records"),
        "discounts": {
            "bins": discounts.to_dict("records"),
            "spearman": spearman,
            "model": models.to_dict("records"),
        },
        "customers": {
            "count": len(rfm),
            "high_value": high_value,
            "summary": value_summary.to_dict("records"),
        },
        "clusters": {
            "k": int(k),
            "silhouette": float(selected["silhouette"]),
            "stability_ari": float(selected.get("stability_ari", float("nan"))),
            "pca_variance": float(pca_variance),
            "profiles": profiles.to_dict("records"),
            "evaluation": evaluation.to_dict("records"),
        },
    }
    return jsonable(payload)


def run_pipeline(
    settings: Settings | None = None,
    *,
    offline: bool = False,
    make_figures: bool = True,
) -> dict[str, Any]:
    """Ejecuta ingesta, ETL, EDA, RFM, segmentación e informes."""
    settings = settings or load_settings()
    settings.ensure_dirs()

    source_path = ensure_source(settings, offline=offline)
    source_hash = sha256_file(source_path)
    run_id = _run_id(settings.project_root)
    source_display = (
        source_path.relative_to(settings.project_root)
        if source_path.is_relative_to(settings.project_root)
        else source_path
    )

    raw = read_raw(source_path, encoding=settings.encoding)
    clean, clean_report = clean_superstore(raw)
    outputs: list[Path] = []

    outputs.append(write_csv(clean, settings.clean_path))
    outputs.append(write_csv(build_quality_summary(clean_report), settings.quality_path))

    product_dim = build_product_dimension(clean)
    customer_dim = build_customer_dimension(clean)
    outputs.append(write_csv(product_dim, settings.product_dim_path))
    outputs.append(write_csv(customer_dim, settings.customer_dim_path))

    monthly = monthly_summary(clean)
    regional = performance_summary(clean, ["region"])
    segment_performance = performance_summary(clean, ["segment"])
    category = performance_summary(clean, ["category"])
    subcategory = performance_summary(clean, ["category", "sub_category"])
    products = product_profitability(clean, product_dim)
    discounts = discount_summary(
        clean,
        settings.discount_bins,
        settings.discount_labels,
    )
    spearman = spearman_association(clean)
    models = fit_discount_models(clean)

    outputs.append(write_csv(monthly, settings.monthly_path))
    outputs.append(write_csv(regional, settings.regional_path))
    outputs.append(write_csv(segment_performance, settings.segment_performance_path))
    outputs.append(write_csv(category, settings.category_path))
    outputs.append(write_csv(subcategory, settings.subcategory_path))
    outputs.append(write_csv(products, settings.product_profit_path))
    outputs.append(write_csv(discounts, settings.discount_path))
    outputs.append(write_csv(models, settings.discount_model_path))

    if make_figures:
        figures = [
            plot_monthly_trend(
                monthly,
                settings.figures_dir / "tendencia_ventas_beneficio.png",
                dpi=settings.figure_dpi,
            ),
            plot_regional_performance(
                regional,
                settings.figures_dir / "rendimiento_regional.png",
                dpi=settings.figure_dpi,
            ),
            plot_segment_sales(
                segment_performance,
                settings.figures_dir / "ventas_por_segmento.png",
                dpi=settings.figure_dpi,
            ),
            plot_subcategory_extremes(
                subcategory,
                settings.figures_dir / "beneficio_subcategorias_extremos.png",
                dpi=settings.figure_dpi,
            ),
            plot_discounts(
                discounts,
                _discount_lines(clean, settings),
                settings.figures_dir / "descuentos_y_beneficio.png",
                dpi=settings.figure_dpi,
            ),
        ]
        for figure in figures:
            plt.close(figure)

    rfm = build_rfm(clean, settings.reference_date)
    rfm = add_customer_flags(
        rfm,
        high_value_quantile=settings.high_value_quantile,
        reference_date=settings.reference_date,
    )
    validate_rfm(rfm)
    value_summary = summarize_customer_value(rfm)
    high_value = select_high_value(rfm)
    high_value_summary = high_value_metrics(rfm)

    outputs.append(write_csv(rfm, settings.rfm_path))
    outputs.append(write_csv(value_summary, settings.value_summary_path))
    outputs.append(write_csv(high_value, settings.high_value_path))

    if make_figures:
        figures = [
            plot_recency_frequency(
                rfm,
                settings.figures_dir / "distribucion_recencia_frecuencia.png",
                dpi=settings.figure_dpi,
            ),
            plot_customer_value(
                rfm,
                settings.figures_dir / "ventas_beneficio_por_cliente.png",
                dpi=settings.figure_dpi,
            ),
        ]
        for figure in figures:
            plt.close(figure)

    features, scaler, _ = prepare_features(rfm, settings.rfm_variables)
    evaluation = evaluate_k(
        features,
        k_min=settings.k_min,
        k_max=settings.k_max,
        random_state=settings.random_state,
        n_init=settings.n_init,
        stability_iterations=settings.stability_iterations,
    )
    outputs.append(write_csv(evaluation, settings.kmeans_path))

    k = select_best_k(evaluation)
    segments, artifacts, pca_variance = fit_segmentation(
        rfm,
        features,
        k=k,
        random_state=settings.random_state,
        n_init=settings.n_init,
        variables=settings.rfm_variables,
    )
    artifacts["scaler"] = scaler
    profiles = profile_clusters(segments)
    outputs.append(write_csv(segments, settings.segments_path))
    outputs.append(write_csv(profiles, settings.cluster_profiles_path))
    outputs.append(save_segmentation_artifacts(artifacts, settings.model_path))

    if make_figures:
        figures = [
            plot_kmeans_evaluation(
                evaluation,
                settings.figures_dir / "evaluacion_kmeans.png",
                dpi=settings.figure_dpi,
            ),
            plot_clusters_pca(
                segments,
                settings.figures_dir / "clusters_pca.png",
                dpi=settings.figure_dpi,
            ),
            plot_cluster_profiles(
                profiles,
                settings.figures_dir / "perfil_clusters.png",
                dpi=settings.figure_dpi,
            ),
        ]
        for figure in figures:
            plt.close(figure)

    payload = _build_payload(
        settings=settings,
        run_id=run_id,
        source_path=source_display,
        source_sha256=source_hash,
        clean_report=clean_report,
        overall=overall_metrics(clean),
        monthly=monthly,
        regional=regional,
        segment_performance=segment_performance,
        category=category,
        subcategory=subcategory,
        products=products,
        discounts=discounts,
        spearman=spearman,
        models=models,
        rfm=rfm,
        value_summary=value_summary,
        high_value=high_value_summary,
        evaluation=evaluation,
        profiles=profiles,
        pca_variance=pca_variance,
        k=k,
    )

    outputs.append(write_json(payload, settings.metrics_path))
    summary_path, metrics_path = write_reports(payload, settings.reports_dir)
    outputs.extend([summary_path, metrics_path])

    manifest = build_manifest(
        project_root=settings.project_root,
        run_id=run_id,
        source_path=source_path,
        outputs=outputs,
        metadata={
            "rows": len(clean),
            "customers": int(clean["customer_id"].nunique()),
            "orders": int(clean["order_id"].nunique()),
            "k": k,
            "reference_date": str(rfm["reference_date"].iloc[0]),
        },
    )
    write_json(manifest, settings.manifest_path)
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ejecuta el pipeline de Superstore Customer Intelligence."
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="Raíz del proyecto. Por defecto se descubre desde el directorio actual.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="No descarga datos; exige que el CSV fuente ya exista en data/raw.",
    )
    parser.add_argument(
        "--skip-figures",
        action="store_true",
        help="Omite la generación de figuras.",
    )
    parser.add_argument(
        "--reference-date",
        default=None,
        help="Fecha de referencia RFM en formato YYYY-MM-DD.",
    )
    parser.add_argument("--k-min", type=int, default=None)
    parser.add_argument("--k-max", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    overrides: dict[str, Any] = {}
    if args.reference_date:
        overrides["reference_date"] = args.reference_date
    if args.k_min is not None:
        overrides["k_min"] = args.k_min
    if args.k_max is not None:
        overrides["k_max"] = args.k_max

    settings = load_settings(args.project_root, **overrides)
    payload = run_pipeline(
        settings,
        offline=args.offline,
        make_figures=not args.skip_figures,
    )
    print(json.dumps(payload["overall"], ensure_ascii=False, indent=2))
    print(f"k seleccionado: {payload['clusters']['k']}")
    print(f"Métricas: {settings.metrics_path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
