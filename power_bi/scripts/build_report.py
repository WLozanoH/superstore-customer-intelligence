"""Genera las páginas PBIR del informe SuperStoreCustomer.

El script es idempotente: borra y reconstruye las páginas y el tema.
No toca el modelo semántico.

Uso:
    python power_bi/scripts/build_report.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "SuperStoreCustomer.Report" / "definition"
PAGES = REPORT / "pages"
THEME_DIR = ROOT / "SuperStoreCustomer.Report" / "StaticResources" / "RegisteredResources"
THEME_NAME = "SuperstorePremium.json"

SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"

INK = "#0B1F33"
SLATE = "#4A5A6A"
MUTED = "#7C8A98"
CANVAS = "#F7F5F2"
CARD = "#FFFFFF"
LINE = "#E6E1DA"
TEAL = "#1F7A8C"
TEAL_SOFT = "#7FB3C0"
GREEN = "#2A9D8F"
AMBER = "#E0A458"
CORAL = "#D1495B"
PALE = "#C9D6E3"

W, H = 1920, 1080
M = 48
CONTENT_W = W - 2 * M

# ---------------------------------------------------------------- helpers


def L(value):
    return {"expr": {"Literal": {"Value": value}}}


def lit_num(value: float | int):
    return L(f"{value}D")


def lit_int(value: int):
    return L(f"{value}L")


def lit_bool(value: bool):
    return L("true" if value else "false")


def lit_text(value: str):
    return L("'" + value.replace("'", "''") + "'")


def solid(hex_color: str):
    return {"solid": {"color": {"expr": lit_text(hex_color)}}}


def background(hex_color: str, show=True, transparency=0):
    return [
        {
            "properties": {
                "show": lit_bool(show),
                "color": solid(hex_color),
                "transparency": lit_num(transparency),
            }
        }
    ]


def border(show=True, hex_color=LINE, radius=10, width=1):
    return [
        {
            "properties": {
                "show": lit_bool(show),
                "color": solid(hex_color),
                "radius": lit_num(radius),
                "width": lit_num(width),
            }
        }
    ]


def visual_title(text, size=16, hex_color=INK, bold=True, show=True, align="left"):
    return [
        {
            "properties": {
                "show": lit_bool(show),
                "text": lit_text(text),
                "fontSize": lit_num(size),
                "fontColor": solid(hex_color),
                "bold": lit_bool(bold),
                "alignment": lit_text(align),
                "fontFamily": lit_text("Segoe UI Semibold"),
            }
        }
    ]


def container(bg=CARD, show_border=True, radius=10, title=None, title_size=16):
    objects = {
        "background": background(bg),
        "border": border(show_border, radius=radius),
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
    }
    if title:
        objects["title"] = visual_title(title, size=title_size)
    else:
        objects["title"] = visual_title("", show=False)
    return objects


def paragraph(text, size, hex_color=INK, bold=False, family="Segoe UI"):
    style = {
        "fontFamily": family,
        "fontSize": f"{size}pt",
        "color": hex_color,
    }
    if bold:
        style["fontWeight"] = "bold"
    return {"textRuns": [{"value": text, "textStyle": style}]}


def textbox(
    name,
    x,
    y,
    w,
    h,
    paragraphs,
    bg=None,
    show_border=False,
    radius=10,
    z=1000,
    tab=1000,
    transparency=0,
):
    objects = {
        "general": [{"properties": {"paragraphs": paragraphs}}],
    }
    vco = {
        "background": background(bg or CARD, show=bg is not None, transparency=transparency),
        "border": border(show_border, radius=radius),
    }
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "textbox",
            "objects": objects,
            "visualContainerObjects": vco,
            "drillFilterOtherVisuals": True,
        },
        "howCreated": "InsertVisualButton",
    }


def col_field(table, prop):
    return {
        "Column": {
            "Expression": {"SourceRef": {"Entity": table}},
            "Property": prop,
        }
    }


def measure_field(name):
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Entity": "_Medidas"}},
            "Property": name,
        }
    }


def col_projection(table, prop, display=None, active=False):
    p = {
        "field": col_field(table, prop),
        "queryRef": f"{table}.{prop}",
        "nativeQueryRef": display or prop,
    }
    if display:
        p["displayName"] = display
    if active:
        p["active"] = True
    return p


def measure_projection(name, display=None):
    return {
        "field": measure_field(name),
        "queryRef": f"_Medidas.{name}",
        "nativeQueryRef": display or name,
        **({"displayName": display} if display else {}),
    }


def chart(
    name,
    vtype,
    x,
    y,
    w,
    h,
    title,
    categories=None,
    measures=None,
    series=None,
    sort_field=None,
    sort_dir="Descending",
    legend=False,
    labels=True,
    show_value_axis=False,
    label_size=11,
    title_size=16,
    z=1000,
    tab=1000,
):
    state = {}
    if categories is not None:
        state["Category"] = {
            "projections": [col_projection(categories[0], categories[1], active=True)]
        }
    if measures:
        state["Y"] = {"projections": [measure_projection(m) for m in measures]}
    if series is not None:
        state["Series"] = {
            "projections": [col_projection(series[0], series[1])]
        }

    query = {"queryState": state}
    if sort_field is not None:
        kind, value = sort_field
        field = col_field(*value) if kind == "col" else measure_field(value)
        query["sortDefinition"] = {
            "sort": [{"field": field, "direction": sort_dir}]
        }
    else:
        query["sortDefinition"] = {"isDefaultSort": True}

    objects = {
        "labels": [
            {
                "properties": {
                    "show": lit_bool(labels),
                    "fontSize": lit_num(label_size),
                    "fontFamily": lit_text("Segoe UI Semibold"),
                }
            }
        ],
        "legend": [
            {
                "properties": {
                    "show": lit_bool(legend),
                    "position": lit_text("Bottom"),
                    "fontSize": lit_num(11),
                }
            }
        ],
    }
    if vtype in ("clusteredBarChart", "barChart"):
        objects["valueAxis"] = [
            {"properties": {"show": lit_bool(show_value_axis), "showAxisTitle": lit_bool(False)}}
        ]
        objects["categoryAxis"] = [
            {
                "properties": {
                    "show": lit_bool(True),
                    "showAxisTitle": lit_bool(False),
                    "fontSize": lit_num(11),
                }
            }
        ]
    else:
        objects["categoryAxis"] = [
            {
                "properties": {
                    "show": lit_bool(True),
                    "showAxisTitle": lit_bool(False),
                    "fontSize": lit_num(11),
                }
            }
        ]
        objects["valueAxis"] = [
            {"properties": {"show": lit_bool(show_value_axis), "showAxisTitle": lit_bool(False)}}
        ]

    vco = container(title=title, title_size=title_size)
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": vtype,
            "query": query,
            "objects": objects,
            "visualContainerObjects": vco,
            "drillFilterOtherVisuals": True,
        },
    }


def kpi(name, x, y, w, h, label, measure, value_color=INK, value_size=40, tab=1000):
    objects = {
        "labels": [
            {
                "properties": {
                    "fontSize": lit_num(value_size),
                    "color": solid(value_color),
                    "fontFamily": lit_text("Segoe UI Semibold"),
                }
            }
        ],
        "categoryLabels": [
            {
                "properties": {
                    "fontSize": lit_num(1),
                    "color": solid(CARD),
                }
            }
        ],
    }
    vco = container()
    vco["title"] = visual_title(label, size=11, hex_color=TEAL, bold=True)
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": 1200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [measure_projection(measure)]}}},
            "objects": objects,
            "visualContainerObjects": vco,
            "drillFilterOtherVisuals": True,
        },
    }


def conditional_color(measure, kind, threshold="0D", true_color=CORAL, false_color=INK):
    return {
        "solid": {
            "color": {
                "expr": {
                    "Conditional": {
                        "Cases": [
                            {
                                "Condition": {
                                    "Comparison": {
                                        "ComparisonKind": kind,
                                        "Left": measure_field(measure),
                                        "Right": {"Literal": {"Value": threshold}},
                                    }
                                },
                                "Value": {"Literal": {"Value": f"'{true_color}'"}},
                            },
                            {
                                "Condition": {
                                    "Comparison": {
                                        "ComparisonKind": 5,
                                        "Left": measure_field(measure),
                                        "Right": {"Literal": {"Value": threshold}},
                                    }
                                },
                                "Value": {"Literal": {"Value": f"'{false_color}'"}},
                            },
                        ]
                    }
                }
            }
        }
    }


def table(
    name,
    x,
    y,
    w,
    h,
    title,
    cols,
    sort=None,
    topn=None,
    title_size=16,
):
    projections = []
    widths = []
    for c in cols:
        if c["kind"] == "col":
            projections.append(col_projection(c["table"], c["prop"], c.get("display")))
        else:
            projections.append(measure_projection(c["prop"], c.get("display")))
        widths.append(c["width"])

    query = {"queryState": {"Values": {"projections": projections}}}
    if sort is not None:
        kind, value, direction = sort
        field = col_field(*value) if kind == "col" else measure_field(value)
        query["sortDefinition"] = {"sort": [{"field": field, "direction": direction}]}

    objects = {
        "total": [{"properties": {"totals": lit_bool(False)}}],
        "grid": [
            {
                "properties": {
                    "gridVertical": lit_bool(False),
                    "gridHorizontal": lit_bool(True),
                    "gridHorizontalWeight": lit_num(1),
                    "outlineStyle": lit_num(0),
                    "rowPadding": lit_num(5),
                }
            }
        ],
        "columnHeaders": [
            {
                "properties": {
                    "fontSize": lit_num(10),
                    "bold": lit_bool(True),
                    "fontColor": solid(SLATE),
                    "backColor": solid(CANVAS),
                }
            }
        ],
        "values": [
            {
                "properties": {
                    "fontSize": lit_num(10),
                    "fontColor": solid(INK),
                    "backColorPrimary": solid(CARD),
                    "backColorSecondary": solid(CARD),
                }
            }
        ],
        "columnWidth": [
            {
                "properties": {"value": lit_num(width)},
                "selector": {"metadata": f"{c['table']}.{c['prop']}" if c["kind"] == "col" else f"_Medidas.{c['prop']}"},
            }
            for c, width in zip(cols, widths)
        ],
    }

    for c in cols:
        if c.get("negative_color") and c["kind"] == "measure":
            objects["values"].append(
                {
                    "properties": {"color": conditional_color(c["prop"], 2)},
                    "selector": {"metadata": f"_Medidas.{c['prop']}"},
                }
            )

    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": 1000, "height": h, "width": w, "tabOrder": 1000},
        "visual": {
            "visualType": "tableEx",
            "query": query,
            "objects": objects,
            "visualContainerObjects": container(title=title, title_size=title_size),
            "drillFilterOtherVisuals": True,
        },
    }
    if topn:
        visual["filterConfig"] = {"filters": [topn_filter(*topn)]}
    return visual


def topn_filter(entity, prop, measure, n, direction):
    return {
        "name": "Filter" + stable_id("topn", entity, prop, measure, n, direction),
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {
                    "Name": "subquery",
                    "Expression": {
                        "Subquery": {
                            "Query": {
                                "Version": 2,
                                "From": [
                                    {"Name": "f", "Entity": entity, "Type": 0},
                                    {"Name": "_", "Entity": "_Medidas", "Type": 0},
                                ],
                                "Select": [
                                    {
                                        "Column": {
                                            "Expression": {"SourceRef": {"Source": "f"}},
                                            "Property": prop,
                                        },
                                        "Name": "field",
                                    }
                                ],
                                "OrderBy": [
                                    {
                                        "Direction": direction,
                                        "Expression": {
                                            "Measure": {
                                                "Expression": {"SourceRef": {"Source": "_"}},
                                                "Property": measure,
                                            }
                                        },
                                    }
                                ],
                                "Top": n,
                            }
                        }
                    },
                    "Type": 2,
                },
                {"Name": "f", "Entity": entity, "Type": 0},
            ],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [
                                {
                                    "Column": {
                                        "Expression": {"SourceRef": {"Source": "f"}},
                                        "Property": prop,
                                    }
                                }
                            ],
                            "Table": {"SourceRef": {"Source": "subquery"}},
                        }
                    }
                }
            ],
        },
        "howCreated": "User",
    }


# ---------------------------------------------------------------- ids

_counter = {"n": 0}


def stable_id(*parts):
    import hashlib

    seed = "|".join(str(p) for p in parts)
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def page_id(slug):
    return "a" + stable_id("page", slug)[:19]


def vis_id(slug, seq):
    return "b" + stable_id("visual", slug, seq)[:19]


# ---------------------------------------------------------------- pages

pages = []


def new_page(slug, name, title, subtitle, eyebrow):
    pid = page_id(slug)
    seq = {"n": 0}
    visuals = []

    def add(v):
        seq["n"] += 1
        v["name"] = vis_id(slug, seq["n"])
        visuals.append(v)

    add(
        textbox(
            "hdrbg",
            0,
            0,
            W,
            150,
            [paragraph(" ", 6)],
            bg=INK,
            show_border=False,
            radius=0,
            transparency=0,
        )
    )
    add(
        textbox(
            "accent",
            0,
            0,
            0,
            0,
            [paragraph(" ", 6)],
            bg=TEAL,
            show_border=False,
            radius=0,
        )
    )
    # accent is repositioned below (position helper keeps it readable)
    visuals[-1]["position"].update({"x": M, "y": 34, "width": 5, "height": 78})
    visuals[-1]["position"]["z"] = 1001

    add(
        textbox(
            "hdrtext",
            M + 24,
            16,
            W - (M + 24) - 60,
            130,
            [
                paragraph(eyebrow, 10.5, TEAL_SOFT, bold=True),
                paragraph(title, 31, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
                paragraph(subtitle, 13, PALE),
            ],
            bg=None,
            show_border=False,
        )
    )
    visuals[-1]["position"]["z"] = 1002

    add(
        textbox(
            "footer",
            M,
            1032,
            W - 2 * M - 80,
            24,
            [
                paragraph(
                    "Fuente: superstore_clean.csv · 9.993 líneas · Modelo Import · "
                    "03/01/2014 – 30/12/2017 · Reconciliado con metrics.json",
                    8.5,
                    MUTED,
                )
            ],
            bg=None,
            show_border=False,
        )
    )
    add(
        textbox(
            "pagenum",
            W - M - 40,
            1032,
            40,
            24,
            [paragraph(f"{len(pages) + 1:02d}", 9, MUTED, bold=True)],
            bg=None,
            show_border=False,
        )
    )

    page = {
        "slug": slug,
        "id": pid,
        "name": name,
        "add": add,
        "visuals": visuals,
        "seq": seq,
    }
    pages.append(page)
    return page


# ---------------------------------------------------------------- P1

p1 = new_page(
    "resumen",
    "Resumen ejecutivo",
    "2017: ventas +20%, beneficio +14%, margen −0,7 pp",
    "Crecimiento real, pero más caro: el descuento sostiene la venta y erosiona el margen.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 01 · RESUMEN EJECUTIVO",
)

kpis1 = [
    ("VENTAS NETAS · 2014–2017", "Ventas", INK),
    ("BENEFICIO · 2014–2017", "Beneficio", INK),
    ("MARGEN · 2014–2017", "Margen %", INK),
    ("PEDIDOS · 2014–2017", "Pedidos", INK),
    ("CLIENTES · 2014–2017", "Clientes", INK),
]
kw = (CONTENT_W - 4 * 16) // 5
for i, (label, measure, color) in enumerate(kpis1):
    p1["add"](kpi("kpi", M + i * (kw + 16), 174, kw, 124, label, measure, color))

p1["add"](
    chart(
        "ventas_anio",
        "clusteredColumnChart",
        M,
        318,
        760,
        360,
        "Ventas netas por año",
        categories=("DimFecha", "Año"),
        measures=["Ventas"],
        sort_field=("col", ("DimFecha", "Año")),
        sort_dir="Ascending",
        show_value_axis=False,
        label_size=12,
    )
)

p1["add"](
    chart(
        "margen_cat",
        "clusteredBarChart",
        M + 760 + 24,
        318,
        520,
        360,
        "Margen por categoría",
        categories=("DimProducto", "Categoría"),
        measures=["Margen %"],
        sort_field=("measure", "Margen %"),
        sort_dir="Descending",
        label_size=12,
    )
)

p1["add"](
    table(
        "tabla_anio",
        M + 760 + 24 + 520 + 24,
        318,
        496,
        360,
        "Indicadores por año",
        [
            {"kind": "col", "table": "DimFecha", "prop": "Año", "width": 70},
            {"kind": "measure", "prop": "Ventas", "width": 160},
            {"kind": "measure", "prop": "Margen %", "width": 110, "negative_color": True},
            {"kind": "measure", "prop": "Var Ventas YoY %", "width": 130},
        ],
        sort=("col", ("DimFecha", "Año"), "Ascending"),
    )
)

p1["add"](
    table(
        "tabla_cat",
        M,
        702,
        880,
        300,
        "Ventas, beneficio y margen por categoría",
        [
            {"kind": "col", "table": "DimProducto", "prop": "Categoría", "width": 240},
            {"kind": "measure", "prop": "Ventas", "width": 180},
            {"kind": "measure", "prop": "Beneficio", "width": 170, "negative_color": True},
            {"kind": "measure", "prop": "Margen %", "width": 140, "negative_color": True},
            {"kind": "measure", "prop": "% Ventas del total", "width": 130},
        ],
        sort=("measure", "Ventas", "Descending"),
    )
)

p1["add"](
    textbox(
        "insight1",
        M + 880 + 24,
        702,
        920,
        300,
        [
            paragraph("LECTURA EJECUTIVA", 10, TEAL_SOFT, bold=True),
            paragraph("01 · El crecimiento es real, pero menos rentable", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "2017 cierra con ventas +20,4% y beneficio +14,2%. El margen cae 0,7 pp: cada punto de venta extra deja menos resultado.",
                11.5,
                PALE,
            ),
            paragraph("02 · Furniture sostiene la venta, no el resultado", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "Furniture aporta 32,3% de las ventas y solo 6,5% del beneficio. Tables y Bookcases destruyen valor.",
                11.5,
                PALE,
            ),
            paragraph("03 · El valor está concentrado", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "25,1% de los clientes concentra 55,1% de las ventas. Retener ese núcleo vale más que captar volumen.",
                11.5,
                PALE,
            ),
        ],
        bg=INK,
        show_border=False,
        radius=12,
    )
)

# ---------------------------------------------------------------- P2

p2 = new_page(
    "rentabilidad",
    "Rentabilidad comercial",
    "Furniture vende 32% y aporta 6% del beneficio",
    "La categoría que más vende es la que menos margen deja. El problema está en Tables y Bookcases.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 02 · RENTABILIDAD",
)

kpis2 = [
    ("MARGEN GLOBAL", "Margen %", INK),
    ("BENEFICIO", "Beneficio", INK),
    ("PRODUCTOS CON PÉRDIDA", "Productos con beneficio negativo", INK),
    ("VENTAS EN PÉRDIDA", "Ventas productos con beneficio negativo", INK),
    ("BENEFICIO EN PÉRDIDA", "Beneficio productos con beneficio negativo", CORAL),
]
for i, (label, measure, color) in enumerate(kpis2):
    p2["add"](kpi("kpi", M + i * (kw + 16), 174, kw, 124, label, measure, color, value_size=34))

p2["add"](
    chart(
        "ventas_cat2",
        "clusteredBarChart",
        M,
        318,
        880,
        340,
        "Ventas por categoría",
        categories=("DimProducto", "Categoría"),
        measures=["Ventas"],
        sort_field=("measure", "Ventas"),
        sort_dir="Descending",
        label_size=12,
    )
)

p2["add"](
    table(
        "tabla_rent_cat",
        M + 880 + 24,
        318,
        920,
        340,
        "Rentabilidad por categoría",
        [
            {"kind": "col", "table": "DimProducto", "prop": "Categoría", "width": 200},
            {"kind": "measure", "prop": "Ventas", "width": 180},
            {"kind": "measure", "prop": "Beneficio", "width": 170, "negative_color": True},
            {"kind": "measure", "prop": "Margen %", "width": 150, "negative_color": True},
            {"kind": "measure", "prop": "% Ventas del total", "width": 160},
        ],
        sort=("measure", "Ventas", "Descending"),
    )
)

p2["add"](
    chart(
        "margen_subcat",
        "clusteredBarChart",
        M,
        682,
        880,
        320,
        "Las 8 subcategorías con menor margen",
        categories=("DimProducto", "Subcategoría"),
        measures=["Margen %"],
        sort_field=("measure", "Margen %"),
        sort_dir="Ascending",
        labels=True,
        label_size=10,
    )
)
p2["visuals"][-1]["filterConfig"] = {
    "filters": [topn_filter("DimProducto", "Subcategoría", "Margen %", 8, 1)]
}

p2["add"](
    table(
        "productos_perdida",
        M + 880 + 24,
        682,
        920,
        320,
        "Top 10 productos con pérdida",
        [
            {"kind": "col", "table": "DimProducto", "prop": "Producto", "width": 430},
            {"kind": "measure", "prop": "Ventas", "width": 160},
            {"kind": "measure", "prop": "Beneficio", "width": 160, "negative_color": True},
            {"kind": "measure", "prop": "Margen %", "width": 120, "negative_color": True},
        ],
        sort=("measure", "Beneficio", "Ascending"),
        topn=("DimProducto", "product_id", "Beneficio", 10, 1),
    )
)

# ---------------------------------------------------------------- P3

p3 = new_page(
    "clientes",
    "Clientes",
    "25% de los clientes concentra 55% de las ventas; 26 tienen beneficio negativo",
    "El valor está en el cuartil superior de Monetary. Retener es más rentable que captar.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 03 · CLIENTES",
)

kpis3 = [
    ("CLIENTES ALTO VALOR", "Clientes alto valor", INK),
    ("% DE LAS VENTAS", "% Ventas alto valor", INK),
    ("% DEL BENEFICIO", "% Beneficio alto valor", INK),
    ("CLIENTES NO RENTABLES", "Clientes con beneficio negativo", CORAL),
    ("RECENCIA MEDIA", "Recencia media", INK),
]
for i, (label, measure, color) in enumerate(kpis3):
    p3["add"](kpi("kpi", M + i * (kw + 16), 174, kw, 124, label, measure, color, value_size=38))

p3["add"](
    table(
        "tabla_grupo_valor",
        M,
        318,
        560,
        352,
        "Alto valor vs resto",
        [
            {"kind": "col", "table": "DimCliente", "prop": "Grupo de valor", "width": 170},
            {"kind": "measure", "prop": "Clientes", "width": 120},
            {"kind": "measure", "prop": "% Ventas del total", "width": 130},
            {"kind": "measure", "prop": "Margen %", "width": 110, "negative_color": True},
        ],
        sort=("col", ("DimCliente", "Grupo de valor"), "Descending"),
    )
)

p3["add"](
    chart(
        "ventas_segmento",
        "clusteredBarChart",
        M + 560 + 24,
        318,
        600,
        352,
        "Ventas por segmento comercial",
        categories=("DimCliente", "Segmento"),
        measures=["Ventas"],
        sort_field=("measure", "Ventas"),
        sort_dir="Descending",
        label_size=10,
    )
)

p3["add"](
    chart(
        "donut_rentabilidad",
        "donutChart",
        M + 560 + 24 + 600 + 24,
        318,
        616,
        352,
        "Clientes: rentables vs no rentables",
        categories=("DimCliente", "Estado de rentabilidad"),
        measures=["Clientes"],
        legend=True,
        label_size=12,
    )
)

p3["add"](
    chart(
        "top_clientes",
        "clusteredBarChart",
        M,
        694,
        900,
        308,
        "Top 10 clientes por ventas",
        categories=("DimCliente", "Cliente"),
        measures=["Ventas"],
        sort_field=("measure", "Ventas"),
        sort_dir="Descending",
        label_size=10,
    )
)
p3["visuals"][-1]["filterConfig"] = {
    "filters": [topn_filter("DimCliente", "Cliente", "Ventas", 10, 2)]
}

p3["add"](
    textbox(
        "insight3",
        M + 900 + 24,
        694,
        900,
        308,
        [
            paragraph("LA PARADOJA DEL ALTO VALOR", 10, TEAL_SOFT, bold=True),
            paragraph("199 clientes concentran el negocio", 17, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "25,1% de los clientes genera 55,1% de las ventas y 65,6% del beneficio. El núcleo es pequeño y rentable.",
                12,
                PALE,
            ),
            paragraph("26 de ellos tienen beneficio negativo", 15, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "No todo volumen alto es valor. 155 clientes (19,5%) destruyen beneficio: la acción debe ser selectiva.",
                12,
                PALE,
            ),
        ],
        bg=INK,
        show_border=False,
        radius=12,
    )
)

# ---------------------------------------------------------------- P4

p4 = new_page(
    "segmentacion",
    "Segmentación",
    "Dos perfiles, una brecha: el cluster 1 concentra 85% de las ventas",
    "K-Means sobre RFM y PCA separa dos perfiles. Es una segmentación descriptiva, no una predicción.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 04 · SEGMENTACIÓN",
)

kpis4 = [
    ("k ÓPTIMO", "k óptimo", INK),
    ("SILHOUETTE", "Silhouette k óptimo", INK),
    ("ESTABILIDAD ARI", "Estabilidad ARI k óptimo", INK),
    ("VARIANZA PCA", "Varianza PCA", INK),
]
kw4 = (CONTENT_W - 3 * 16) // 4
for i, (label, measure, color) in enumerate(kpis4):
    p4["add"](kpi("kpi", M + i * (kw4 + 16), 174, kw4, 124, label, measure, color, value_size=38))

p4["add"](
    chart(
        "ventas_cluster",
        "clusteredBarChart",
        M,
        318,
        880,
        352,
        "Ventas por perfil de cluster",
        categories=("DimCliente", "Perfil cluster"),
        measures=["Ventas"],
        sort_field=("measure", "Ventas"),
        sort_dir="Descending",
        label_size=11,
    )
)

p4["add"](
    table(
        "tabla_cluster",
        M + 880 + 24,
        318,
        920,
        352,
        "Comparativa de perfiles",
        [
            {"kind": "col", "table": "DimCliente", "prop": "Perfil cluster", "width": 220},
            {"kind": "measure", "prop": "Clientes", "width": 110},
            {"kind": "measure", "prop": "% Ventas del total", "width": 130},
            {"kind": "measure", "prop": "Margen %", "width": 120, "negative_color": True},
            {"kind": "measure", "prop": "Recencia media", "width": 140},
            {"kind": "measure", "prop": "Monetary medio", "width": 160},
        ],
        sort=("measure", "Ventas", "Descending"),
    )
)

p4["add"](
    chart(
        "indice_cluster",
        "clusteredBarChart",
        M,
        694,
        880,
        308,
        "Índice Monetary vs media (1,00 = media)",
        categories=("DimCliente", "Perfil cluster"),
        measures=["Índice Monetary vs media"],
        sort_field=("measure", "Índice Monetary vs media"),
        sort_dir="Descending",
        label_size=12,
    )
)

p4["add"](
    textbox(
        "insight4",
        M + 880 + 24,
        694,
        920,
        308,
        [
            paragraph("CÓMO LEER LA SEGMENTACIÓN", 10, TEAL_SOFT, bold=True),
            paragraph("k=2, silhouette 0,350, ARI 0,917", 17, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "K-Means sobre Recencia, Frecuencia, Monetary y dos componentes PCA (87,5% de varianza). El corte es estable.",
                12,
                PALE,
            ),
            paragraph("El cluster 1 es el negocio", 15, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "509 clientes, 85,4% de las ventas y margen 12,9%. El cluster 0 (284 clientes) vende 14,7% con margen 9,9%.",
                12,
                PALE,
            ),
            paragraph(
                "Es descriptivo, no predictivo. No usar para crédito, precios ni decisiones individuales.",
                10.5,
                TEAL_SOFT,
            ),
        ],
        bg=INK,
        show_border=False,
        radius=12,
    )
)

# ---------------------------------------------------------------- P5

p5 = new_page(
    "metodo",
    "Método y calidad",
    "Método y calidad: 52 checks y cero diferencias",
    "Pipeline reproducible, modelo en estrella y reconciliación automática contra metrics.json.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 05 · MÉTODO Y CALIDAD",
)

kpis5 = [
    ("LÍNEAS DE PEDIDO", "Líneas", INK),
    ("PEDIDOS", "Pedidos", INK),
    ("CLIENTES", "Clientes", INK),
    ("ESTADO DE CONTROL", "Estado control", GREEN),
]
for i, (label, measure, color) in enumerate(kpis5):
    p5["add"](kpi("kpi", M + i * (kw4 + 16), 174, kw4, 124, label, measure, color, value_size=38))

p5["add"](
    table(
        "tabla_control",
        M,
        318,
        920,
        352,
        "Reconciliación de la última ejecución",
        [
            {"kind": "col", "table": "ControlPipeline", "prop": "indicador", "width": 170},
            {"kind": "col", "table": "ControlPipeline", "prop": "ventas", "width": 180},
            {"kind": "col", "table": "ControlPipeline", "prop": "beneficio", "width": 170},
            {"kind": "col", "table": "ControlPipeline", "prop": "pedidos", "width": 120},
            {"kind": "col", "table": "ControlPipeline", "prop": "clientes", "width": 120},
            {"kind": "col", "table": "ControlPipeline", "prop": "lineas", "width": 120},
        ],
    )
)

p5["add"](
    textbox(
        "decisiones",
        M + 920 + 24,
        318,
        880,
        352,
        [
            paragraph("DECISIONES DE MODELADO", 10, TEAL, bold=True),
            paragraph("Un hecho, tres dimensiones", 15.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph(
                "FactVentas a grano de línea (9.993 filas). DimFecha, DimProducto y DimCliente conformadas; claves ocultas y medidas explícitas.",
                11.5,
                SLATE,
            ),
            paragraph("Sin agregaciones implícitas", 15.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph(
                "Los campos numéricos del hecho no se resumen. Todo KPI pasa por una medida con formato, descripción y carpeta.",
                11.5,
                SLATE,
            ),
            paragraph("Evidencia separada", 15.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph(
                "ModeloDescuentos, EvaluacionKMeans, ControlPipeline y ParametrosModelo son tablas desconectadas de evidencia.",
                11.5,
                SLATE,
            ),
        ],
        bg=CARD,
        show_border=True,
        radius=10,
    )
)

p5["add"](
    textbox(
        "pipeline",
        M,
        694,
        880,
        308,
        [
            paragraph("PIPELINE REPRODUCIBLE", 10, TEAL, bold=True),
            paragraph("01 · Limpieza e imputación", 13.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph("superstore_clean.csv · 9.993 líneas · 21 columnas", 10.5, SLATE),
            paragraph("02 · Dimensiones y RFM", 13.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph("customer_dim, customer_rfm, customer_segments y product_dim", 10.5, SLATE),
            paragraph("03 · Segmentación y modelo", 13.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph("K-Means k=2 · OLS de descuentos con errores clusterizados", 10.5, SLATE),
            paragraph("04 · Validación automática", 13.5, INK, bold=True, family="Segoe UI Semibold"),
            paragraph("52 checks contra metrics.json · Estado control = OK", 10.5, GREEN, bold=True),
        ],
        bg=CARD,
        show_border=True,
        radius=10,
    )
)

p5["add"](
    textbox(
        "modelo_desc",
        M + 880 + 24,
        694,
        920,
        308,
        [
            paragraph("MODELO DE DESCUENTOS · EVIDENCIA", 10, TEAL_SOFT, bold=True),
            paragraph("−US$ 2,50 por punto porcentual", 26, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
            paragraph(
                "Coeficiente −US$ 249,67 por unidad de descuento. IC 95%: −US$ 2,15 a −US$ 2,85 por pp. p < 0,001 · R² = 0,057.",
                11.5,
                PALE,
            ),
            paragraph("Asociación observacional, no causal", 14, AMBER, bold=True, family="Segoe UI Semibold"),
            paragraph(
                "El descuento se concentra en Furniture y Technology. La evidencia sirve para priorizar revisión de política, no para afirmar un efecto causal.",
                11.5,
                PALE,
            ),
        ],
        bg=INK,
        show_border=False,
        radius=12,
    )
)

# ---------------------------------------------------------------- write

if PAGES.exists():
    shutil.rmtree(PAGES)
PAGES.mkdir(parents=True)

# rewrite the injected names for textboxes that used placeholders
for page in pages:
    for visual in page["visuals"]:
        pass

# pages + visuals
for page in pages:
    pdir = PAGES / page["id"]
    pdir.mkdir(parents=True)
    page_json = {
        "$schema": SCHEMA_PAGE,
        "name": page["id"],
        "displayName": page["name"],
        "displayOption": "FitToPage",
        "height": H,
        "width": W,
    }
    (pdir / "page.json").write_text(
        json.dumps(page_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for visual in page["visuals"]:
        vdir = pdir / "visuals" / visual["name"]
        vdir.mkdir(parents=True)
        (vdir / "visual.json").write_text(
            json.dumps(visual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

pages_meta = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p["id"] for p in pages],
    "activePageName": pages[0]["id"],
}
(PAGES / "pages.json").write_text(
    json.dumps(pages_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

# theme
THEME_DIR.mkdir(parents=True, exist_ok=True)
theme = {
    "name": "Superstore Premium",
    "dataColors": [
        TEAL,
        CORAL,
        GREEN,
        AMBER,
        SLATE,
        INK,
        "#8FB8C0",
        "#F2C6B4",
        "#9BC7BE",
        "#F0D3A6",
    ],
    "background": CANVAS,
    "foreground": INK,
    "tableAccent": TEAL,
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 40, "color": INK},
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 16, "color": INK},
        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 13, "color": INK},
        "label": {"fontFace": "Segoe UI", "fontSize": 12, "color": SLATE},
        "body": {"fontFace": "Segoe UI", "fontSize": 12, "color": SLATE},
    },
    "visualStyles": {
        "page": {
            "*": {
                "background": [
                    {"color": {"solid": {"color": CANVAS}}, "transparency": 0}
                ],
                "outspace": [
                    {"color": {"solid": {"color": "#EFEBE5"}}, "transparency": 0}
                ],
            }
        },
        "*": {
            "*": {
                "background": [
                    {"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}
                ],
                "border": [
                    {
                        "show": True,
                        "color": {"solid": {"color": LINE}},
                        "radius": 10,
                        "width": 1,
                    }
                ],
                "title": [
                    {
                        "show": True,
                        "fontSize": 16,
                        "fontFamily": "Segoe UI Semibold",
                        "color": {"solid": {"color": INK}},
                        "alignment": "left",
                    }
                ],
                "dropShadow": [{"show": False}],
                "labels": [
                    {
                        "fontSize": 11,
                        "fontFamily": "Segoe UI",
                        "color": {"solid": {"color": INK}},
                    }
                ],
                "categoryAxis": [
                    {
                        "fontSize": 11,
                        "fontFamily": "Segoe UI",
                        "labelColor": {"solid": {"color": SLATE}},
                    }
                ],
                "valueAxis": [
                    {
                        "fontSize": 10,
                        "fontFamily": "Segoe UI",
                        "labelColor": {"solid": {"color": MUTED}},
                        "gridlineColor": {"solid": {"color": LINE}},
                        "gridlineShow": True,
                    }
                ],
                "legend": [
                    {
                        "fontSize": 11,
                        "fontFamily": "Segoe UI",
                        "labelColor": {"solid": {"color": SLATE}},
                    }
                ],
            }
        },
    },
}
(THEME_DIR / THEME_NAME).write_text(
    json.dumps(theme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

# report.json
report_path = REPORT / "report.json"
report = json.loads(report_path.read_text(encoding="utf-8"))
report["themeCollection"]["customTheme"] = {
    "name": THEME_NAME,
    "reportVersionAtImport": {
        "visual": "2.15.0",
        "report": "3.4.0",
        "page": "2.3.1",
    },
    "type": "RegisteredResources",
}
packages = report.setdefault("resourcePackages", [])
registered = next((p for p in packages if p.get("type") == "RegisteredResources"), None)
if registered is None:
    registered = {"name": "RegisteredResources", "type": "RegisteredResources", "items": []}
    packages.append(registered)
registered["items"] = [{"name": THEME_NAME, "path": THEME_NAME, "type": "CustomTheme"}]
report_path.write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

print(f"Páginas generadas: {len(pages)}")
for p in pages:
    print(f"  - {p['name']}: {len(p['visuals'])} visuales ({p['id']})")
print(f"Tema: {THEME_DIR / THEME_NAME}")
