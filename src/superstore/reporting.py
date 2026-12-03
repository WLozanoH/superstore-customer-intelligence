"""Generación de informes a partir de métricas calculadas, sin cifras manuales."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    formatted = f"{abs(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}${formatted}"


def _number(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def _decimal(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _percent(value: float, digits: int = 2) -> str:
    return f"{value * 100:.{digits}f} %".replace(".", ",")


def _find(records: list[dict[str, Any]], key: str, value: str) -> dict[str, Any] | None:
    return next((record for record in records if str(record.get(key)) == value), None)


def _top(records: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    return max(records, key=lambda item: float(item.get(key, 0))) if records else None


def _bottom(records: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    return min(records, key=lambda item: float(item.get(key, 0))) if records else None


def render_executive_summary(payload: dict[str, Any]) -> str:
    """Construye el resumen ejecutivo con las métricas de la ejecución."""
    overall = payload["overall"]
    quality = payload["quality"]
    regions = payload.get("regions", [])
    categories = payload.get("categories", [])
    subcategories = payload.get("subcategories", [])
    high_value = payload.get("customers", {}).get("high_value", {})
    clusters = payload.get("clusters", {})
    discounts = payload.get("discounts", {})
    spearman = discounts.get("spearman", {})
    models = discounts.get("model", [])

    top_region = _find(regions, "region", "West") or _top(regions, "ventas")
    weak_region = _find(regions, "region", "Central") or _bottom(regions, "margen_agregado")
    technology = _find(categories, "category", "Technology") or _top(categories, "beneficio")
    furniture = _find(categories, "category", "Furniture") or _bottom(categories, "beneficio")
    tables = _find(subcategories, "sub_category", "Tables") or _bottom(subcategories, "beneficio")
    profiles = clusters.get("profiles", [])
    largest_cluster = (
        max(profiles, key=lambda item: item.get("customer_count", 0)) if profiles else None
    )
    primary_model = next(
        (row for row in models if row.get("modelo") == "principal_sin_ventas"),
        models[0] if models else None,
    )

    lines = [
        "# Resumen ejecutivo",
        "",
        "> **Generado automáticamente** por `python -m superstore.pipeline` a partir de",
        "> `reports/metrics.json`. Las cifras de este documento no se editan a mano.",
        "",
        "## Indicadores validados",
        "",
        "| Indicador | Resultado |",
        "|---|---:|",
        f"| Ventas totales | {_money(overall['ventas'])} |",
        f"| Beneficio total | {_money(overall['beneficio'])} |",
        f"| Margen agregado (beneficio / ventas) | {_percent(overall['margen_agregado'])} |",
        (
            f"| Clientes y pedidos distintos | {_number(overall['clientes'])} clientes · "
            f"{_number(overall['pedidos'])} pedidos |"
        ),
        f"| Líneas analíticas | {_number(overall['filas'])} |",
        (
            f"| Duplicados de negocio eliminados | "
            f"{_number(quality.get('duplicados_eliminados', 0))} |"
        ),
        "",
        "## Hallazgos y recomendaciones",
        "",
    ]

    if top_region:
        lines.append(
            f"- **Regiones:** {top_region['region']} lidera ventas "
            f"({_money(top_region['ventas'])}) y beneficio "
            f"({_money(top_region['beneficio'])}). "
            + (
                f"{weak_region['region']} tiene el menor margen regional "
                f"({_percent(weak_region['margen_agregado'])}); revisar mezcla y "
                "condiciones comerciales, sin inferir causalidad."
                if weak_region
                else ""
            )
        )

    if technology and furniture:
        lines.append(
            f"- **Categorías:** {technology['category']} aporta "
            f"{_money(technology['beneficio'])} de beneficio "
            f"({_percent(technology['margen_agregado'])} de margen), mientras "
            f"{furniture['category']} vende {_money(furniture['ventas'])} y aporta "
            f"{_money(furniture['beneficio'])} ({_percent(furniture['margen_agregado'])})."
            + (
                f" {tables['sub_category']} acumula {_money(tables['beneficio'])}."
                if tables
                else ""
            )
        )

    if high_value:
        lines.append(
            f"- **Clientes de alto valor por ventas:** {_number(high_value['clientes'])} "
            f"clientes ({_percent(high_value['porcentaje_clientes'])}) concentran "
            f"{_percent(high_value['participacion_ventas'])} de las ventas y "
            f"{_percent(high_value['participacion_beneficio'])} del beneficio. "
            "Revisar el beneficio individual antes de asignar incentivos."
        )

    if clusters and largest_cluster:
        lines.append(
            f"- **Clusters:** k={clusters['k']} con silhouette "
            f"{_decimal(clusters['silhouette'], 3)} y estabilidad ARI "
            f"{_decimal(clusters.get('stability_ari', 0), 3)}. El cluster "
            f"{int(largest_cluster['cluster'])} agrupa "
            f"{_number(largest_cluster['customer_count'])} clientes; recencia media "
            f"{_decimal(largest_cluster['recency_mean'], 1)} días, "
            f"{_decimal(largest_cluster['frequency_mean'], 2)} pedidos y ventas medias "
            f"{_money(largest_cluster['monetary_mean'])}. Los clusters son perfiles "
            "descriptivos, no predicciones de abandono."
        )

    if spearman:
        lines.append(
            f"- **Descuentos:** Spearman entre descuento y beneficio = "
            f"{_decimal(spearman['rho'], 3)}; p {spearman['p_value_display']}. "
            + (
                f"El modelo observacional principal estima un coeficiente de "
                f"{_money(primary_model['coeficiente'])} por unidad de descuento "
                f"(IC 95 %: {_money(primary_model['ic_95_inferior'])} a "
                f"{_money(primary_model['ic_95_superior'])}; errores agrupados por pedido). "
                if primary_model
                else ""
            )
            + "No demuestra causalidad: pueden intervenir producto, región, momento y "
            "composición de la demanda."
        )

    lines.extend(
        [
            "",
            "### Recomendaciones",
            "",
            "1. Revisar por separado ventas, beneficio y margen en Furniture, "
            "especialmente en Tables, antes de tomar decisiones de precio o descuento.",
            "2. Auditar los productos con beneficio acumulado negativo y priorizar una "
            "revisión de costo, precio y condiciones comerciales.",
            "3. Monitorear el beneficio por cliente junto a ventas y frecuencia; no "
            "etiquetar el cluster de mayor recencia como abandono.",
            "4. Revalidar la segmentación cuando cambie el período de datos y conservar "
            "la versión del modelo y el umbral de alto valor.",
            "5. En Power BI, mostrar ventas y beneficio en visuales separados y "
            "documentar la fecha de referencia RFM y la regla de región por cliente.",
            "",
            "## Limitaciones",
            "",
            "El análisis es observacional y cubre únicamente el período del dataset. "
            "La recencia se calcula respecto de una fecha de referencia explícita; no "
            "existe una etiqueta de abandono. Los clusters no son segmentos permanentes "
            "ni predicen comportamiento futuro. Las asociaciones de descuento no "
            "autorizan conclusiones causales.",
            "",
            "## Reproducibilidad",
            "",
            f"- Ejecución: `{payload.get('run', {}).get('run_id', 'sin run_id')}`.",
            f"- Fuente SHA-256: `{payload.get('run', {}).get('source_sha256', 'no disponible')}`.",
            f"- Fecha de referencia RFM: `{payload.get('run', {}).get('reference_date', 'calculada')}`.",
            "- Métricas completas: [`reports/metrics.json`](metrics.json).",
            "- Manifiesto de ejecución: [`reports/run_manifest.json`](run_manifest.json).",
            "",
        ]
    )
    return "\n".join(lines)


def render_metrics_markdown(payload: dict[str, Any]) -> str:
    """Tabla compacta de métricas para revisión rápida."""
    overall = payload["overall"]
    quality = payload["quality"]
    clusters = payload.get("clusters", {})
    lines = [
        "# Métricas de la ejecución",
        "",
        "> Generado automáticamente desde `reports/metrics.json`.",
        "",
        "## Negocio",
        "",
        "| Métrica | Valor |",
        "|---|---:|",
        f"| Ventas | {_money(overall['ventas'])} |",
        f"| Beneficio | {_money(overall['beneficio'])} |",
        f"| Margen agregado | {_percent(overall['margen_agregado'])} |",
        f"| Pedidos | {_number(overall['pedidos'])} |",
        f"| Clientes | {_number(overall['clientes'])} |",
        f"| Ventas por pedido | {_money(overall['ventas_por_pedido'])} |",
        "",
        "## Calidad",
        "",
        "| Indicador | Valor |",
        "|---|---:|",
        f"| Filas fuente | {_number(quality.get('filas_fuente', 0))} |",
        f"| Filas limpias | {_number(quality.get('filas_limpias', 0))} |",
        f"| Duplicados de negocio eliminados | {_number(quality.get('duplicados_eliminados', 0))} |",
        f"| Clientes únicos | {_number(quality.get('clientes_unicos', 0))} |",
        f"| Pedidos únicos | {_number(quality.get('pedidos_unicos', 0))} |",
        f"| Productos únicos | {_number(quality.get('productos_unicos', 0))} |",
        "",
        "## Segmentación",
        "",
        "| Métrica | Valor |",
        "|---|---:|",
        f"| k seleccionado | {clusters.get('k', 'NA')} |",
        f"| Silhouette | {_decimal(clusters.get('silhouette', 0), 3)} |",
        f"| Estabilidad ARI | {_decimal(clusters.get('stability_ari', 0), 3)} |",
        f"| Varianza PCA (2 componentes) | {_percent(clusters.get('pca_variance', 0))} |",
        "",
    ]
    return "\n".join(lines)


def write_reports(payload: dict[str, Any], reports_dir: Path | str) -> tuple[Path, Path]:
    """Escribe el resumen ejecutivo y la tabla de métricas."""
    directory = Path(reports_dir)
    directory.mkdir(parents=True, exist_ok=True)

    summary_path = directory / "executive_summary.md"
    metrics_path = directory / "metrics.md"
    summary_path.write_text(render_executive_summary(payload), encoding="utf-8")
    metrics_path.write_text(render_metrics_markdown(payload), encoding="utf-8")
    return summary_path, metrics_path
