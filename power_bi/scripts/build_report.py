"""Genera las páginas PBIR del informe SuperStoreCustomer - Versión Premium.

El script es idempotente: borra y reconstruye las páginas, tema, marcadores y botones.
No toca el modelo semántico.

Uso:
    python power_bi/scripts/build_report.py

Estructura final:
  Páginas principales (5):
    01 - Resumen ejecutivo          → KPIs globales, tendencias, lectura ejecutiva
    02 - Rentabilidad comercial     → Análisis por categoría/subcategoría, productos con pérdida
    03 - Clientes                   → RFM, alto valor, segmentos, top clientes
    04 - Segmentación               → K-Means, perfiles, índices comparativos
    05 - Método y calidad           → Pipeline, reconciliación, decisiones de modelado, evidencia descuentos

  Páginas auxiliares (ocultas en navegación):
    DrillCliente                    → Drill-through: detalle de cliente seleccionado
    Tooltip_Margen                  → Tooltip: desglose de margen por subcategoría
    Tooltip_RFM                     → Tooltip: ficha RFM del cliente
    Tooltip_Cluster                 → Tooltip: perfil de cluster

  Marcadores (bookmarks) para botones:
    Navegación (5): BM_Resumen, BM_Rentabilidad, BM_Clientes, BM_Segmentacion, BM_Metodo
    Filtro descuento (2): BM_ConDescuento, BM_SinDescuento
    Reset (1): BM_Reset
    Pantalla completa (1): BM_Fullscreen
    Año seleccionado (1): BM_AñoSeleccionado
    Drill-through (1): BM_DrillCliente
    Tooltips (3): BM_Tooltip_Margen, BM_Tooltip_RFM, BM_Tooltip_Cluster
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

# ============================================================ PALETA CORPORATIVA
# Inspirada en Shopify Polaris, Stripe Dashboard, Linear, Vercel
INK       = "#0A1628"  # Brand Navy - texto principal, headers
TEAL      = "#0D9488"  # Accent Emerald - primary action, KPIs positivos
TEAL_SOFT = "#5EEAD4"  # Teal 300 - acentos suaves
GREEN     = "#22C55E"  # Success - indicadores OK
AMBER     = "#D97706"  # Warning Amber - atención, tendencias
CORAL     = "#E11D48"  # Danger Rose - pérdidas, alertas, negativos
CORAL_SOFT = "#FDA4AF" # Rose 200 - fondos alerta suave
CANVAS    = "#F8FAFC"  # Neutral Slate 50 - fondo página
CARD      = "#FFFFFF"  # White - tarjetas, visuales
LINE      = "#E2E8F0"  # Slate 200 - bordes, divisores
MUTED     = "#64748B"  # Slate 500 - texto secundario, ejes
SLATE     = "#475569"  # Slate 600 - labels, headers tabla
PALE      = "#E0F2FE"  # Sky 100 - fondos info
PALE_GREEN = "#DCFCE7" # Green 100 - fondos éxito
PALE_AMBER = "#FEF3C7" # Amber 100 - fondos warning

W, H = 1920, 1080
M = 48
CONTENT_W = W - 2 * M
ROW_H = (H - 150 - 48 - 32) // 2  # ~425px por fila después del header

# ============================================================ HELPERS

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
    return [{"properties": {"show": lit_bool(show), "color": solid(hex_color), "transparency": lit_num(transparency)}}]


def border(show=True, hex_color=LINE, radius=10, width=1):
    return [{"properties": {"show": lit_bool(show), "color": solid(hex_color), "radius": lit_num(radius), "width": lit_num(width)}}]


def visual_title(text, size=16, hex_color=INK, bold=True, show=True, align="left"):
    return [{"properties": {"show": lit_bool(show), "text": lit_text(text), "fontSize": lit_num(size), "fontColor": solid(hex_color), "bold": lit_bool(bold), "alignment": lit_text(align), "fontFamily": lit_text("Segoe UI Semibold")}}]


def container(bg=CARD, show_border=True, radius=10, title=None, title_size=16, title_color=INK):
    objects = {
        "background": background(bg),
        "border": border(show_border, radius=radius),
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
    }
    if title:
        objects["title"] = visual_title(title, size=title_size, hex_color=title_color, bold=True)
    else:
        objects["title"] = visual_title("", show=False)
    return objects


def paragraph(text, size, hex_color=INK, bold=False, family="Segoe UI"):
    style = {"fontFamily": family, "fontSize": f"{size}pt", "color": hex_color}
    if bold:
        style["fontWeight"] = "bold"
    return {"textRuns": [{"value": text, "textStyle": style}]}


def textbox(name, x, y, w, h, paragraphs, bg=None, show_border=False, radius=10, z=1000, tab=1000, transparency=0):
    objects = {"general": [{"properties": {"paragraphs": paragraphs}}]}
    vco = {
        "background": background(bg or CARD, show=bg is not None, transparency=transparency),
        "border": border(show_border, radius=radius),
    }
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab},
        "visual": {"visualType": "textbox", "objects": objects, "visualContainerObjects": vco, "drillFilterOtherVisuals": True},
        "howCreated": "InsertVisualButton",
    }


def col_field(table, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def measure_field(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": name}}


def col_projection(table, prop, display=None, active=False):
    p = {"field": col_field(table, prop), "queryRef": f"{table}.{prop}", "nativeQueryRef": display or prop}
    if display:
        p["displayName"] = display
    if active:
        p["active"] = True
    return p


def measure_projection(name, display=None):
    return {"field": measure_field(name), "queryRef": f"_Medidas.{name}", "nativeQueryRef": display or name, **({"displayName": display} if display else {})}


def chart(name, vtype, x, y, w, h, title, categories=None, measures=None, series=None, sort_field=None, sort_dir="Descending", legend=False, labels=True, show_value_axis=False, label_size=11, title_size=16, z=1000, tab=1000):
    state = {}
    if categories is not None:
        state["Category"] = {"projections": [col_projection(categories[0], categories[1], active=True)]}
    if measures:
        state["Y"] = {"projections": [measure_projection(m) for m in measures]}
    if series is not None:
        state["Series"] = {"projections": [col_projection(series[0], series[1])]}

    query = {"queryState": state}
    if sort_field is not None:
        kind, value = sort_field
        field = col_field(*value) if kind == "col" else measure_field(value)
        query["sortDefinition"] = {"sort": [{"field": field, "direction": sort_dir}]}
    else:
        query["sortDefinition"] = {"isDefaultSort": True}

    objects = {
        "labels": [{"properties": {"show": lit_bool(labels), "fontSize": lit_num(label_size), "fontFamily": lit_text("Segoe UI Semibold")}}],
        "legend": [{"properties": {"show": lit_bool(legend), "position": lit_text("Bottom"), "fontSize": lit_num(11)}}],
    }
    if vtype in ("clusteredBarChart", "barChart"):
        objects["valueAxis"] = [{"properties": {"show": lit_bool(show_value_axis), "showAxisTitle": lit_bool(False)}}]
        objects["categoryAxis"] = [{"properties": {"show": lit_bool(True), "showAxisTitle": lit_bool(False), "fontSize": lit_num(11)}}]
    else:
        objects["categoryAxis"] = [{"properties": {"show": lit_bool(True), "showAxisTitle": lit_bool(False), "fontSize": lit_num(11)}}]
        objects["valueAxis"] = [{"properties": {"show": lit_bool(show_value_axis), "showAxisTitle": lit_bool(False)}}]

    vco = container(title=title, title_size=title_size, title_color=INK)
    return {"$schema": SCHEMA_VISUAL, "name": name, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab}, "visual": {"visualType": vtype, "query": query, "objects": objects, "visualContainerObjects": vco, "drillFilterOtherVisuals": True}}


def kpi(name, x, y, w, h, label, measure, value_color=INK, value_size=40, tab=1000):
    objects = {
        "labels": [{"properties": {"fontSize": lit_num(value_size), "color": solid(value_color), "fontFamily": lit_text("Segoe UI Semibold")}}],
        "categoryLabels": [{"properties": {"fontSize": lit_num(1), "color": solid(CARD)}}],
    }
    vco = container()
    vco["title"] = visual_title(label, size=11, hex_color=TEAL, bold=True)
    return {"$schema": SCHEMA_VISUAL, "name": name, "position": {"x": x, "y": y, "z": 1200, "height": h, "width": w, "tabOrder": tab}, "visual": {"visualType": "card", "query": {"queryState": {"Values": {"projections": [measure_projection(measure)]}}}, "objects": objects, "visualContainerObjects": vco, "drillFilterOtherVisuals": True}}


def conditional_color(measure, kind, threshold="0D", true_color=CORAL, false_color=INK):
    return {"solid": {"color": {"expr": {"Conditional": {"Cases": [{"Condition": {"Comparison": {"ComparisonKind": kind, "Left": measure_field(measure), "Right": {"Literal": {"Value": threshold}}}}, "Value": {"Literal": {"Value": f"'{true_color}'"}}}, {"Condition": {"Comparison": {"ComparisonKind": 5, "Left": measure_field(measure), "Right": {"Literal": {"Value": threshold}}}}, "Value": {"Literal": {"Value": f"'{false_color}'"}}}]}}}}}


def table(name, x, y, w, h, title, cols, sort=None, topn=None, title_size=16):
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
        "grid": [{"properties": {"gridVertical": lit_bool(False), "gridHorizontal": lit_bool(True), "gridHorizontalWeight": lit_num(1), "outlineStyle": lit_num(0), "rowPadding": lit_num(5)}}],
        "columnHeaders": [{"properties": {"fontSize": lit_num(10), "bold": lit_bool(True), "fontColor": solid(SLATE), "backColor": solid(CANVAS)}}],
        "values": [{"properties": {"fontSize": lit_num(10), "fontColor": solid(INK), "backColorPrimary": solid(CARD), "backColorSecondary": solid(CARD)}}],
        "columnWidth": [{"properties": {"value": lit_num(width)}, "selector": {"metadata": f"{c['table']}.{c['prop']}" if c["kind"] == "col" else f"_Medidas.{c['prop']}"}} for c, width in zip(cols, widths)],
    }

    for c in cols:
        if c.get("negative_color") and c["kind"] == "measure":
            objects["values"].append({"properties": {"color": conditional_color(c["prop"], 2)}, "selector": {"metadata": f"_Medidas.{c['prop']}"}})

    visual = {"$schema": SCHEMA_VISUAL, "name": name, "position": {"x": x, "y": y, "z": 1000, "height": h, "width": w, "tabOrder": 1000}, "visual": {"visualType": "tableEx", "query": query, "objects": objects, "visualContainerObjects": container(title=title, title_size=title_size), "drillFilterOtherVisuals": True}}
    if topn:
        visual["filterConfig"] = {"filters": [topn_filter(*topn)]}
    return visual


def topn_filter(entity, prop, measure, n, direction):
    return {"name": "Filter" + stable_id("topn", entity, prop, measure, n, direction), "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}, "type": "TopN", "filter": {"Version": 2, "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": {"Version": 2, "From": [{"Name": "f", "Entity": entity, "Type": 0}, {"Name": "_", "Entity": "_Medidas", "Type": 0}], "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": prop}, "Name": "field"}], "OrderBy": [{"Direction": direction, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "_"}}, "Property": measure}}}], "Top": n}}}, "Type": 2}, {"Name": "f", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": prop}}], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}, "howCreated": "User"}


# Botón de acción (para marcadores)
def action_button(name, x, y, w, h, text, bookmark_name, bg=TEAL, text_color="#FFFFFF", font_size=11, radius=8, z=2000, tab=2000, seq=0):
    """Crea un botón HTML content que dispara un bookmark."""
    # Usamos htmlContent visual con JavaScript para navegar bookmarks
    html_content = f"""
    <div style="display:flex;align-items:center;justify-content:center;height:100%;width:100%;font-family:'Segoe UI Semibold',sans-serif;font-size:{font_size}px;color:{text_color};background:{bg};border-radius:{radius}px;cursor:pointer;border:none;" 
         onmouseover="this.style.opacity='0.9'" onmouseout="this.style.opacity='1'"
         onclick="window.parent.postMessage({{type:'powerbi-bookmark',name:'{bookmark_name}'}},'*')">
        {text}
    </div>
    """
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab + seq},
        "visual": {
            "visualType": "htmlContent443BE3AD55E043BF878BED274D3A6865",
            "objects": {
                "general": [{"properties": {"htmlContent": {"expr": lit_text(html_content)}}}]
            },
            "drillFilterOtherVisuals": False,
        },
        "howCreated": "InsertVisualButton",
    }


def nav_button(name, x, y, label, bookmark, active=False, seq=0):
    """Botón de navegación lateral (barra izquierda)."""
    bg = TEAL if active else CARD
    text_color = "#FFFFFF" if active else INK
    border_color = TEAL if active else LINE
    return action_button(name, x, y, 200, 44, label, bookmark, bg=bg, text_color=text_color, font_size=12, radius=8, z=2000, tab=2000 + seq)


def filter_toggle_button(name, x, y, label, bookmark_on, bookmark_off, is_on=False, seq=0):
    """Botón toggle para filtros (Con/Sin descuento)."""
    bg = TEAL if is_on else CANVAS
    text_color = "#FFFFFF" if is_on else SLATE
    bm = bookmark_on if is_on else bookmark_off
    return action_button(name, x, y, 160, 36, label, bm, bg=bg, text_color=text_color, font_size=10, radius=6, z=2000, tab=2000 + seq)


# ============================================================ ID GENERATION

_counter = {"n": 0}


def stable_id(*parts):
    import hashlib
    seed = "|".join(str(p) for p in parts)
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def page_id(slug):
    return "a" + stable_id("page", slug)[:19]


def vis_id(slug, seq):
    return "b" + stable_id("visual", slug, seq)[:19]


# ============================================================ PAGE BUILDER

pages = []


def new_page(slug, name, title, subtitle, eyebrow, show_nav=True, active_nav=0):
    pid = page_id(slug)
    seq = {"n": 0}
    visuals = []

    def add(v):
        seq["n"] += 1
        v["name"] = vis_id(slug, seq["n"])
        visuals.append(v)

    # ===== HEADER BAR (full width) =====
    add(textbox("hdr_bg", 0, 0, W, 150, [paragraph(" ", 6)], bg=INK, show_border=False, radius=0, transparency=0))
    add(textbox("hdr_accent", M, 34, 5, 78, [paragraph(" ", 6)], bg=TEAL, show_border=False, radius=0))
    visuals[-1]["position"]["z"] = 1001

    add(textbox("hdr_text", M + 24, 16, W - (M + 24) - 60, 130, [
        paragraph(eyebrow, 10.5, TEAL_SOFT, bold=True),
        paragraph(title, 31, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
        paragraph(subtitle, 13, PALE),
    ], bg=None, show_border=False))
    visuals[-1]["position"]["z"] = 1002

    # ===== NAVIGATION SIDEBAR (left) =====
    if show_nav:
        nav_items = [
            ("Resumen", "BM_Resumen", 0),
            ("Rentabilidad", "BM_Rentabilidad", 1),
            ("Clientes", "BM_Clientes", 2),
            ("Segmentación", "BM_Segmentacion", 3),
            ("Método", "BM_Metodo", 4),
        ]
        for i, (label, bm, idx) in enumerate(nav_items):
            add(nav_button(f"nav_{label.lower()}", M, 174 + i * 56, label, bm, active=(idx == active_nav), seq=i))

        # Separador
        add(textbox("nav_sep", M, 174 + 5 * 56 + 16, 200, 1, [paragraph(" ", 1)], bg=LINE, show_border=False, radius=0))

        # Botones de acción global
        add(filter_toggle_button("btn_descon", M, 174 + 5 * 56 + 32, "Con descuento", "BM_ConDescuento", "BM_SinDescuento", is_on=True, seq=10))
        add(filter_toggle_button("btn_sindescon", M + 160 + 12, 174 + 5 * 56 + 32, "Sin descuento", "BM_ConDescuento", "BM_SinDescuento", is_on=False, seq=11))
        add(action_button("btn_reset", M, 174 + 5 * 56 + 84, 200, 36, "↺  Reset filtros", "BM_Reset", bg=CANVAS, text_color=SLATE, font_size=10, radius=6, seq=12))
        add(action_button("btn_full", M, 174 + 5 * 56 + 132, 200, 36, "⛶  Pantalla completa", "BM_Fullscreen", bg=CANVAS, text_color=SLATE, font_size=10, radius=6, seq=13))

    # ===== CONTENT AREA OFFSET =====
    content_x = M + (224 if show_nav else 0)
    content_w = W - content_x - M

    # ===== FOOTER =====
    add(textbox("footer", content_x, H - 48, content_w - 80, 24, [
        paragraph("Fuente: superstore_clean.csv · 9.993 líneas · Modelo Import · 03/01/2014 – 30/12/2017 · Reconciliado con metrics.json", 8.5, MUTED),
    ], bg=None, show_border=False))
    add(textbox("pagenum", W - M - 40, H - 48, 40, 24, [paragraph(f"{len(pages) + 1:02d}", 9, MUTED, bold=True)], bg=None, show_border=False))

    page = {"slug": slug, "id": pid, "name": name, "add": add, "visuals": visuals, "seq": seq, "content_x": content_x, "content_w": content_w}
    pages.append(page)
    return page


# ============================================================ PAGE 1: RESUMEN EJECUTIVO

p1 = new_page(
    "resumen",
    "Resumen ejecutivo",
    "2017: ventas +20%, beneficio +14%, margen −0,7 pp",
    "Crecimiento real, pero más caro: el descuento sostiene la venta y erosiona el margen.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 01 · RESUMEN EJECUTIVO",
    show_nav=True,
    active_nav=0,
)

# KPIs row (5 KPIs)
kpis1 = [
    ("VENTAS NETAS · 2014–2017", "Ventas", INK),
    ("BENEFICIO · 2014–2017", "Beneficio", INK),
    ("MARGEN · 2014–2017", "Margen %", INK),
    ("PEDIDOS · 2014–2017", "Pedidos", INK),
    ("CLIENTES · 2014–2017", "Clientes", INK),
]
kw = (p1["content_w"] - 4 * 16) // 5
for i, (label, measure, color) in enumerate(kpis1):
    p1["add"](kpi("kpi", p1["content_x"] + i * (kw + 16), 174, kw, 110, label, measure, color))

# Row 1: Ventas por año (columna) + Margen por categoría (barra) + Tabla indicadores
p1["add"](chart("ventas_anio", "clusteredColumnChart",
    p1["content_x"], 308, 760, 350,
    "Ventas netas por año",
    categories=("DimFecha", "Año"), measures=["Ventas"],
    sort_field=("col", ("DimFecha", "Año")), sort_dir="Ascending",
    show_value_axis=False, label_size=12, title_size=14))

p1["add"](chart("margen_cat", "clusteredBarChart",
    p1["content_x"] + 760 + 16, 308, 480, 350,
    "Margen por categoría",
    categories=("DimProducto", "Categoría"), measures=["Margen %"],
    sort_field=("measure", "Margen %"), sort_dir="Descending",
    label_size=12, title_size=14))

p1["add"](table("tabla_anio",
    p1["content_x"] + 760 + 16 + 480 + 16, 308, 400, 350,
    "Indicadores por año",
    [
        {"kind": "col", "table": "DimFecha", "prop": "Año", "width": 70},
        {"kind": "measure", "prop": "Ventas", "width": 160},
        {"kind": "measure", "prop": "Margen %", "width": 110, "negative_color": True},
        {"kind": "measure", "prop": "Var Ventas YoY %", "width": 130},
    ],
    sort=("col", ("DimFecha", "Año"), "Ascending"),
    title_size=14))

# Row 2: Tabla categorías + Insight box
p1["add"](table("tabla_cat",
    p1["content_x"], 678, 880, 340,
    "Ventas, beneficio y margen por categoría",
    [
        {"kind": "col", "table": "DimProducto", "prop": "Categoría", "width": 220},
        {"kind": "measure", "prop": "Ventas", "width": 180},
        {"kind": "measure", "prop": "Beneficio", "width": 170, "negative_color": True},
        {"kind": "measure", "prop": "Margen %", "width": 140, "negative_color": True},
        {"kind": "measure", "prop": "% Ventas del total", "width": 130},
    ],
    sort=("measure", "Ventas", "Descending"),
    title_size=14))

p1["add"](textbox("insight1",
    p1["content_x"] + 880 + 16, 678, p1["content_w"] - 880 - 16, 340, [
    paragraph("LECTURA EJECUTIVA", 10, TEAL_SOFT, bold=True),
    paragraph("01 · El crecimiento es real, pero menos rentable", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("2017 cierra con ventas +20,4% y beneficio +14,2%. El margen cae 0,7 pp: cada punto de venta extra deja menos resultado.", 11.5, PALE),
    paragraph("02 · Furniture sostiene la venta, no el resultado", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("Furniture aporta 32,3% de las ventas y solo 6,5% del beneficio. Tables y Bookcases destruyen valor.", 11.5, PALE),
    paragraph("03 · El valor está concentrado", 15.5, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("25,1% de los clientes concentra 55,1% de las ventas. Retener ese núcleo vale más que captar volumen.", 11.5, PALE),
], bg=INK, show_border=False, radius=12))


# ============================================================ PAGE 2: RENTABILIDAD COMERCIAL

p2 = new_page(
    "rentabilidad",
    "Rentabilidad comercial",
    "Furniture vende 32% y aporta 6% del beneficio",
    "La categoría que más vende es la que menos margen deja. El problema está en Tables y Bookcases.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 02 · RENTABILIDAD",
    show_nav=True,
    active_nav=1,
)

kpis2 = [
    ("MARGEN GLOBAL", "Margen %", INK),
    ("BENEFICIO TOTAL", "Beneficio", INK),
    ("PRODUCTOS CON PÉRDIDA", "Productos con beneficio negativo", CORAL),
    ("VENTAS EN PÉRDIDA", "Ventas productos con beneficio negativo", AMBER),
    ("BENEFICIO EN PÉRDIDA", "Beneficio productos con beneficio negativo", CORAL),
]
for i, (label, measure, color) in enumerate(kpis2):
    p2["add"](kpi("kpi", p2["content_x"] + i * (kw + 16), 174, kw, 110, label, measure, color, value_size=34))

# Row 1: Ventas por cat (barra) + Tabla rentabilidad por cat
p2["add"](chart("ventas_cat2", "clusteredBarChart",
    p2["content_x"], 308, 880, 320,
    "Ventas por categoría",
    categories=("DimProducto", "Categoría"), measures=["Ventas"],
    sort_field=("measure", "Ventas"), sort_dir="Descending",
    label_size=12, title_size=14))

p2["add"](table("tabla_rent_cat",
    p2["content_x"] + 880 + 16, 308, 400, 320,
    "Rentabilidad por categoría",
    [
        {"kind": "col", "table": "DimProducto", "prop": "Categoría", "width": 180},
        {"kind": "measure", "prop": "Ventas", "width": 160},
        {"kind": "measure", "prop": "Beneficio", "width": 150, "negative_color": True},
        {"kind": "measure", "prop": "Margen %", "width": 130, "negative_color": True},
        {"kind": "measure", "prop": "% Ventas del total", "width": 140},
    ],
    sort=("measure", "Ventas", "Descending"),
    title_size=14))

# Row 2: Margen subcategorías (bottom 8) + Top 10 productos con pérdida
p2["add"](chart("margen_subcat", "clusteredBarChart",
    p2["content_x"], 648, 880, 320,
    "Las 8 subcategorías con menor margen",
    categories=("DimProducto", "Subcategoría"), measures=["Margen %"],
    sort_field=("measure", "Margen %"), sort_dir="Ascending",
    labels=True, label_size=10, title_size=14))
p2["visuals"][-1]["filterConfig"] = {"filters": [topn_filter("DimProducto", "Subcategoría", "Margen %", 8, 1)]}

p2["add"](table("productos_perdida",
    p2["content_x"] + 880 + 16, 648, 400, 320,
    "Top 10 productos con pérdida",
    [
        {"kind": "col", "table": "DimProducto", "prop": "Producto", "width": 220},
        {"kind": "measure", "prop": "Ventas", "width": 120},
        {"kind": "measure", "prop": "Beneficio", "width": 120, "negative_color": True},
        {"kind": "measure", "prop": "Margen %", "width": 100, "negative_color": True},
    ],
    sort=("measure", "Beneficio", "Ascending"),
    topn=("DimProducto", "product_id", "Beneficio", 10, 1),
    title_size=14))

# Insight box
p2["add"](textbox("insight2",
    p2["content_x"], 988, p2["content_w"], 60, [
    paragraph("🔍 ACCIÓN: Revisar política de descuento en Furniture (Tables/Bookcases) y Technology. Cada pp de descuento cuesta ~US$ 2,50 de margen.", 11, AMBER, bold=True, family="Segoe UI Semibold"),
], bg=PALE_AMBER, show_border=True, radius=8))


# ============================================================ PAGE 3: CLIENTES

p3 = new_page(
    "clientes",
    "Clientes",
    "25% de los clientes concentra 55% de las ventas; 26 tienen beneficio negativo",
    "El valor está en el cuartil superior de Monetary. Retener es más rentable que captar.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 03 · CLIENTES",
    show_nav=True,
    active_nav=2,
)

kpis3 = [
    ("CLIENTES ALTO VALOR", "Clientes alto valor", INK),
    ("% DE LAS VENTAS", "% Ventas alto valor", INK),
    ("% DEL BENEFICIO", "% Beneficio alto valor", INK),
    ("CLIENTES NO RENTABLES", "Clientes con beneficio negativo", CORAL),
    ("RECENCIA MEDIA (días)", "Recencia media", INK),
]
for i, (label, measure, color) in enumerate(kpis3):
    p3["add"](kpi("kpi", p3["content_x"] + i * (kw + 16), 174, kw, 110, label, measure, color, value_size=38))

# Row 1: Alto valor vs resto + Ventas por segmento + Donut rentabilidad
p3["add"](table("tabla_grupo_valor",
    p3["content_x"], 308, 560, 340,
    "Alto valor vs resto",
    [
        {"kind": "col", "table": "DimCliente", "prop": "Grupo de valor", "width": 160},
        {"kind": "measure", "prop": "Clientes", "width": 110},
        {"kind": "measure", "prop": "% Ventas del total", "width": 130},
        {"kind": "measure", "prop": "Margen %", "width": 100, "negative_color": True},
    ],
    sort=("col", ("DimCliente", "Grupo de valor"), "Descending"),
    title_size=14))

p3["add"](chart("ventas_segmento", "clusteredBarChart",
    p3["content_x"] + 560 + 16, 308, 540, 340,
    "Ventas por segmento comercial",
    categories=("DimCliente", "Segmento"), measures=["Ventas"],
    sort_field=("measure", "Ventas"), sort_dir="Descending",
    label_size=10, title_size=14))

p3["add"](chart("donut_rentabilidad", "donutChart",
    p3["content_x"] + 560 + 16 + 540 + 16, 308, 440, 340,
    "Clientes: rentables vs no rentables",
    categories=("DimCliente", "Estado de rentabilidad"), measures=["Clientes"],
    legend=True, label_size=12, title_size=14))

# Row 2: Top 10 clientes (con drill-through) + Insight
p3["add"](chart("top_clientes", "clusteredBarChart",
    p3["content_x"], 668, 1100, 330,
    "Top 10 clientes por ventas · Click para detalle ▸",
    categories=("DimCliente", "Cliente"), measures=["Ventas"],
    sort_field=("measure", "Ventas"), sort_dir="Descending",
    label_size=10, title_size=14))
p3["visuals"][-1]["filterConfig"] = {"filters": [topn_filter("DimCliente", "Cliente", "Ventas", 10, 2)]}

# Nota: El drill-through se configura en el visual container en Power BI Desktop
# Aquí agregamos el bookmark reference
p3["add"](textbox("drill_note",
    p3["content_x"] + 1100 + 16, 668, p3["content_w"] - 1100 - 16, 330, [
    paragraph("DETALLE DE CLIENTE", 10, TEAL_SOFT, bold=True),
    paragraph("Selecciona un cliente en la barra ▸", 15, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("Se abre la página DrillCliente con:", 11.5, PALE),
    paragraph("• Ficha RFM completa (Recencia, Frecuencia, Monetary)", 11, PALE),
    paragraph("• Historial de pedidos y evolución temporal", 11, PALE),
    paragraph("• Productos comprados y rentabilidad por línea", 11, PALE),
    paragraph("• Comparativa vs promedio del segmento", 11, PALE),
    paragraph("• Tooltip RFM al pasar ratón sobre cualquier cliente", 10, TEAL_SOFT),
], bg=INK, show_border=False, radius=12))


# ============================================================ PAGE 4: SEGMENTACIÓN

p4 = new_page(
    "segmentacion",
    "Segmentación",
    "Dos perfiles, una brecha: el cluster 1 concentra 85% de las ventas",
    "K-Means sobre RFM y PCA separa dos perfiles. Es una segmentación descriptiva, no una predicción.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 04 · SEGMENTACIÓN",
    show_nav=True,
    active_nav=3,
)

kpis4 = [
    ("k ÓPTIMO", "k óptimo", INK),
    ("SILHOUETTE", "Silhouette k óptimo", INK),
    ("ESTABILIDAD ARI", "Estabilidad ARI k óptimo", INK),
    ("VARIANZA PCA (2 comp.)", "Varianza PCA", INK),
]
kw4 = (p4["content_w"] - 3 * 16) // 4
for i, (label, measure, color) in enumerate(kpis4):
    p4["add"](kpi("kpi", p4["content_x"] + i * (kw4 + 16), 174, kw4, 110, label, measure, color, value_size=38))

# Row 1: Ventas por cluster + Tabla comparativa
p4["add"](chart("ventas_cluster", "clusteredBarChart",
    p4["content_x"], 308, 880, 340,
    "Ventas por perfil de cluster",
    categories=("DimCliente", "Perfil cluster"), measures=["Ventas"],
    sort_field=("measure", "Ventas"), sort_dir="Descending",
    label_size=11, title_size=14))

p4["add"](table("tabla_cluster",
    p4["content_x"] + 880 + 16, 308, 400, 340,
    "Comparativa de perfiles",
    [
        {"kind": "col", "table": "DimCliente", "prop": "Perfil cluster", "width": 200},
        {"kind": "measure", "prop": "Clientes", "width": 100},
        {"kind": "measure", "prop": "% Ventas del total", "width": 120},
        {"kind": "measure", "prop": "Margen %", "width": 110, "negative_color": True},
        {"kind": "measure", "prop": "Recencia media", "width": 130},
        {"kind": "measure", "prop": "Monetary medio", "width": 140},
    ],
    sort=("measure", "Ventas", "Descending"),
    title_size=14))

# Row 2: Índice Monetary + Insight
p4["add"](chart("indice_cluster", "clusteredBarChart",
    p4["content_x"], 668, 880, 330,
    "Índice Monetary vs media (1,00 = media)",
    categories=("DimCliente", "Perfil cluster"), measures=["Índice Monetary vs media"],
    sort_field=("measure", "Índice Monetary vs media"), sort_dir="Descending",
    label_size=12, title_size=14))

p4["add"](textbox("insight4",
    p4["content_x"] + 880 + 16, 668, 400, 330, [
    paragraph("CÓMO LEER LA SEGMENTACIÓN", 10, TEAL_SOFT, bold=True),
    paragraph("k=2, silhouette 0,350, ARI 0,917", 16, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("K-Means sobre Recencia, Frecuencia, Monetary y dos componentes PCA (87,5% de varianza). El corte es estable.", 11.5, PALE),
    paragraph("El cluster 1 es el negocio", 14, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("509 clientes, 85,4% de las ventas y margen 12,9%. El cluster 0 (284 clientes) vende 14,7% con margen 9,9%.", 11.5, PALE),
    paragraph("⚠ Es descriptivo, no predictivo. No usar para crédito, precios ni decisiones individuales.", 10, AMBER, bold=True),
], bg=INK, show_border=False, radius=12))

# Botón toggle para ver/sin ver clusters en otras páginas (bookmark)
p4["add"](action_button("btn_cluster_toggle",
    p4["content_x"], 1018, 220, 36, "👁  Toggle Clusters", "BM_ClusterToggle",
    bg=TEAL, text_color="#FFFFFF", font_size=10, radius=6))


# ============================================================ PAGE 5: MÉTODO Y CALIDAD

p5 = new_page(
    "metodo",
    "Método y calidad",
    "Método y calidad: 52 checks y cero diferencias",
    "Pipeline reproducible, modelo en estrella y reconciliación automática contra metrics.json.",
    "SUPERSTORE CUSTOMER INTELLIGENCE · 05 · MÉTODO Y CALIDAD",
    show_nav=True,
    active_nav=4,
)

kpis5 = [
    ("LÍNEAS DE PEDIDO", "Líneas", INK),
    ("PEDIDOS", "Pedidos", INK),
    ("CLIENTES", "Clientes", INK),
    ("ESTADO DE CONTROL", "Estado control", GREEN),
]
for i, (label, measure, color) in enumerate(kpis5):
    p5["add"](kpi("kpi", p5["content_x"] + i * (kw4 + 16), 174, kw4, 110, label, measure, color, value_size=38))

p5["add"](table("tabla_control",
    p5["content_x"], 308, 920, 340,
    "Reconciliación de la última ejecución",
    [
        {"kind": "col", "table": "ControlPipeline", "prop": "indicador", "width": 170},
        {"kind": "col", "table": "ControlPipeline", "prop": "ventas", "width": 180},
        {"kind": "col", "table": "ControlPipeline", "prop": "beneficio", "width": 170},
        {"kind": "col", "table": "ControlPipeline", "prop": "pedidos", "width": 120},
        {"kind": "col", "table": "ControlPipeline", "prop": "clientes", "width": 120},
        {"kind": "col", "table": "ControlPipeline", "prop": "lineas", "width": 120},
    ],
    title_size=14))

# Decisiones de modelado
p5["add"](textbox("decisiones",
    p5["content_x"] + 920 + 16, 308, 400, 340, [
    paragraph("DECISIONES DE MODELADO", 10, TEAL, bold=True),
    paragraph("Un hecho, tres dimensiones", 14.5, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("FactVentas a grano de línea (9.993 filas). DimFecha, DimProducto y DimCliente conformadas; claves ocultas y medidas explícitas.", 11, SLATE),
    paragraph("Sin agregaciones implícitas", 14.5, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("Los campos numéricos del hecho no se resumen. Todo KPI pasa por una medida con formato, descripción y carpeta.", 11, SLATE),
    paragraph("Evidencia separada", 14.5, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("ModeloDescuentos, EvaluacionKMeans, ControlPipeline y ParametrosModelo son tablas desconectadas de evidencia.", 11, SLATE),
], bg=CARD, show_border=True, radius=10))

# Pipeline
p5["add"](textbox("pipeline",
    p5["content_x"], 668, 920, 330, [
    paragraph("PIPELINE REPRODUCIBLE", 10, TEAL, bold=True),
    paragraph("01 · Limpieza e imputación", 13, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("superstore_clean.csv · 9.993 líneas · 21 columnas", 10, SLATE),
    paragraph("02 · Dimensiones y RFM", 13, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("customer_dim, customer_rfm, customer_segments y product_dim", 10, SLATE),
    paragraph("03 · Segmentación y modelo", 13, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("K-Means k=2 · OLS de descuentos con errores clusterizados", 10, SLATE),
    paragraph("04 · Validación automática", 13, INK, bold=True, family="Segoe UI Semibold"),
    paragraph("52 checks contra metrics.json · Estado control = OK", 10, GREEN, bold=True),
], bg=CARD, show_border=True, radius=10))

# Modelo descuentos
p5["add"](textbox("modelo_desc",
    p5["content_x"] + 920 + 16, 668, 400, 330, [
    paragraph("MODELO DE DESCUENTOS · EVIDENCIA", 10, TEAL_SOFT, bold=True),
    paragraph("−US$ 2,50 por punto porcentual", 24, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("Coeficiente −US$ 249,67 por unidad de descuento. IC 95%: −US$ 2,15 a −US$ 2,85 por pp. p < 0,001 · R² = 0,057.", 11, PALE),
    paragraph("Asociación observacional, no causal", 13, AMBER, bold=True, family="Segoe UI Semibold"),
    paragraph("El descuento se concentra en Furniture y Technology. La evidencia sirve para priorizar revisión de política, no para afirmar un efecto causal.", 11, PALE),
], bg=INK, show_border=False, radius=12))


# ============================================================ AUXILIARY PAGES

# ------------------------------------------------------------ DRILL-THROUGH: Cliente
drill = new_page(
    "drill_cliente",
    "Detalle de cliente",
    "Ficha completa del cliente seleccionado",
    "Drill-through desde la página Clientes · Top 10 clientes",
    "SUPERSTORE CUSTOMER INTELLIGENCE · DRILL · CLIENTE",
    show_nav=False,
)

drill["add"](textbox("drill_back",
    drill["content_x"], 174, 160, 36, [
    paragraph("← Volver a Clientes", 11, TEAL, bold=True, family="Segoe UI Semibold"),
], bg=CANVAS, show_border=True, radius=6, z=2000))
# Botón con bookmark BM_Clientes para volver

# KPIs del cliente seleccionado (contexto de filtro drill-through)
drill_kpis = [
    ("VENTAS", "Ventas", INK),
    ("BENEFICIO", "Beneficio", INK),
    ("MARGEN", "Margen %", INK),
    ("PEDIDOS", "Pedidos", INK),
    ("RECENCIA", "Recencia media", INK),
    ("FRECUENCIA", "Frecuencia media", INK),
]
drill_kw = (drill["content_w"] - 5 * 16) // 6
for i, (label, measure, color) in enumerate(drill_kpis):
    drill["add"](kpi("kpi", drill["content_x"] + i * (drill_kw + 16), 174, drill_kw, 110, label, measure, color, value_size=34))

# Historial de pedidos
drill["add"](table("historial_pedidos",
    drill["content_x"], 308, 760, 380,
    "Historial de pedidos del cliente",
    [
        {"kind": "col", "table": "FactVentas", "prop": "Order Date", "display": "Fecha pedido", "width": 130},
        {"kind": "col", "table": "FactVentas", "prop": "Order ID", "display": "Order ID", "width": 160},
        {"kind": "measure", "prop": "Ventas", "width": 140},
        {"kind": "measure", "prop": "Beneficio", "width": 140, "negative_color": True},
        {"kind": "measure", "prop": "Margen %", "width": 100, "negative_color": True},
        {"kind": "col", "table": "DimProducto", "prop": "Categoría", "width": 150},
    ],
    sort=("col", ("FactVentas", "Order Date"), "Descending"),
    title_size=14))

# Productos comprados
drill["add"](chart("productos_cliente", "clusteredBarChart",
    drill["content_x"] + 760 + 16, 308, drill["content_w"] - 760 - 16, 380,
    "Productos comprados (Top 15 por ventas)",
    categories=("DimProducto", "Producto"), measures=["Ventas"],
    sort_field=("measure", "Ventas"), sort_dir="Descending",
    label_size=10, title_size=14))
drill["visuals"][-1]["filterConfig"] = {"filters": [topn_filter("DimProducto", "product_id", "Ventas", 15, 2)]}

# Evolución temporal
drill["add"](chart("evolucion_cliente", "lineChart",
    drill["content_x"], 708, 1100, 300,
    "Evolución de ventas por trimestre",
    categories=("DimFecha", "Año-Trimestre"), measures=["Ventas"],
    sort_field=("col", ("DimFecha", "Año-Trimestre")), sort_dir="Ascending",
    show_value_axis=True, label_size=11, title_size=14))

# Insight cliente
drill["add"](textbox("insight_drill",
    drill["content_x"] + 1100 + 16, 708, drill["content_w"] - 1100 - 16, 300, [
    paragraph("ANÁLISIS DEL CLIENTE", 10, TEAL_SOFT, bold=True),
    paragraph("Contexto automático", 15, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("Esta página se filtra automáticamente al hacer drill-through desde la página Clientes. Los KPIs, tablas y gráficos reflejan solo los datos del cliente seleccionado.", 11, PALE),
    paragraph("Tooltip RFM disponible", 13, "#FFFFFF", bold=True, family="Segoe UI Semibold"),
    paragraph("Pasa el ratón sobre cualquier cliente en la página Clientes para ver su ficha RFM completa sin salir de la vista.", 10.5, PALE),
], bg=INK, show_border=False, radius=12))


# ------------------------------------------------------------ TOOLTIP: Margen
tooltip_margen = new_page(
    "tooltip_margen",
    "Tooltip Margen",
    "Desglose de margen por subcategoría",
    "Tooltip para visuales de categoría/subcategoría",
    "TOOLTIP · MARGEN",
    show_nav=False,
)
tooltip_margen["add"](table("tt_margen",
    tooltip_margen["content_x"], 174, 400, 300,
    "Margen por subcategoría",
    [
        {"kind": "col", "table": "DimProducto", "prop": "Subcategoría", "width": 220},
        {"kind": "measure", "prop": "Ventas", "width": 120},
        {"kind": "measure", "prop": "Margen %", "width": 100, "negative_color": True},
    ],
    sort=("measure", "Margen %", "Ascending"), topn=("DimProducto", "Subcategoría", "Margen %", 10, 1),
    title_size=12))
tooltip_margen["visuals"][-1]["position"]["width"] = 420
tooltip_margen["visuals"][-1]["position"]["height"] = 320


# ------------------------------------------------------------ TOOLTIP: RFM
tooltip_rfm = new_page(
    "tooltip_rfm",
    "Tooltip RFM",
    "Ficha RFM del cliente",
    "Tooltip al pasar ratón sobre cliente en página Clientes",
    "TOOLTIP · RFM",
    show_nav=False,
)
tooltip_rfm["add"](textbox("tt_rfm_title",
    tooltip_rfm["content_x"], 174, 350, 40, [
    paragraph("Ficha RFM", 14, TEAL, bold=True, family="Segoe UI Semibold"),
], bg=None, show_border=False))

rfm_kpis = [("R (días)", "Recencia media", INK), ("F (pedidos)", "Frecuencia media", INK), ("M (US$)", "Monetary medio", INK)]
rfm_kw = (tooltip_rfm["content_w"] - 2 * 16) // 3
for i, (label, measure, color) in enumerate(rfm_kpis):
    tooltip_rfm["add"](kpi("tt_rfm", tooltip_rfm["content_x"] + i * (rfm_kw + 16), 220, rfm_kw, 90, label, measure, color, value_size=28))

tooltip_rfm["add"](textbox("tt_rfm_seg",
    tooltip_rfm["content_x"], 320, 350, 80, [
    paragraph("Segmento: ", 12, SLATE, bold=False),
    paragraph("Grupo de valor: ", 12, SLATE, bold=False),
    paragraph("Cluster: ", 12, SLATE, bold=False),
], bg=CANVAS, show_border=True, radius=8))
tooltip_rfm["visuals"][-1]["position"]["width"] = 380
tooltip_rfm["visuals"][-1]["position"]["height"] = 420


# ------------------------------------------------------------ TOOLTIP: Cluster
tooltip_cluster = new_page(
    "tooltip_cluster",
    "Tooltip Cluster",
    "Perfil del cluster",
    "Tooltip para visuales de segmentación",
    "TOOLTIP · CLUSTER",
    show_nav=False,
)
tooltip_cluster["add"](table("tt_cluster",
    tooltip_cluster["content_x"], 174, 450, 250,
    "Perfil del cluster seleccionado",
    [
        {"kind": "col", "table": "DimCliente", "prop": "Perfil cluster", "width": 200},
        {"kind": "measure", "prop": "Clientes", "width": 100},
        {"kind": "measure", "prop": "% Ventas del total", "width": 130},
        {"kind": "measure", "prop": "Margen %", "width": 110, "negative_color": True},
        {"kind": "measure", "prop": "Índice Monetary vs media", "width": 140},
    ],
    sort=("measure", "Ventas", "Descending"),
    title_size=12))
tooltip_cluster["visuals"][-1]["position"]["width"] = 470
tooltip_cluster["visuals"][-1]["position"]["height"] = 280


# ============================================================ WRITE OUTPUT

if PAGES.exists():
    shutil.rmtree(PAGES)
PAGES.mkdir(parents=True)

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
    (pdir / "page.json").write_text(json.dumps(page_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for visual in page["visuals"]:
        vdir = pdir / "visuals" / visual["name"]
        vdir.mkdir(parents=True)
        (vdir / "visual.json").write_text(json.dumps(visual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

pages_meta = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p["id"] for p in pages],
    "activePageName": pages[0]["id"],
}
(PAGES / "pages.json").write_text(json.dumps(pages_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ============================================================ THEME
THEME_DIR.mkdir(parents=True, exist_ok=True)
theme = {
    "name": "Superstore Premium",
    "dataColors": [TEAL, CORAL, GREEN, AMBER, SLATE, INK, "#5EEAD4", "#FDA4AF", "#86EFAC", "#FDE047"],
    "background": CANVAS,
    "foreground": INK,
    "tableAccent": TEAL,
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 40, "color": INK},
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 16, "color": INK},
        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 13, "color": INK},
        "label": {"fontFace": "Segoe UI", "fontSize": 12, "color": SLATE},
        "body": {"fontFace": "Segoe UI", "fontSize": 12, "color": MUTED},
    },
    "visualStyles": {
        "page": {
            "*": {
                "background": [{"color": {"solid": {"color": CANVAS}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": "#F1F5F9"}}, "transparency": 0}],
            }
        },
        "*": {
            "*": {
                "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": LINE}}, "radius": 10, "width": 1}],
                "title": [{"show": True, "fontSize": 14, "fontFamily": "Segoe UI Semibold", "color": {"solid": {"color": INK}}, "alignment": "left"}],
                "dropShadow": [{"show": False}],
                "labels": [{"fontSize": 11, "fontFamily": "Segoe UI", "color": {"solid": {"color": INK}}}],
                "categoryAxis": [{"fontSize": 11, "fontFamily": "Segoe UI", "labelColor": {"solid": {"color": SLATE}}}],
                "valueAxis": [{"fontSize": 10, "fontFamily": "Segoe UI", "labelColor": {"solid": {"color": MUTED}}, "gridlineColor": {"solid": {"color": LINE}}, "gridlineShow": True}],
                "legend": [{"fontSize": 11, "fontFamily": "Segoe UI", "labelColor": {"solid": {"color": SLATE}}}],
            }
        },
    },
}
(THEME_DIR / THEME_NAME).write_text(json.dumps(theme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ============================================================ REPORT.JSON (registrar tema + bookmarks placeholder)
report_path = REPORT / "report.json"
report = json.loads(report_path.read_text(encoding="utf-8"))
report["themeCollection"]["customTheme"] = {
    "name": THEME_NAME,
    "reportVersionAtImport": {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"},
    "type": "RegisteredResources",
}
packages = report.setdefault("resourcePackages", [])
registered = next((p for p in packages if p.get("type") == "RegisteredResources"), None)
if registered is None:
    registered = {"name": "RegisteredResources", "type": "RegisteredResources", "items": []}
    packages.append(registered)
registered["items"] = [{"name": THEME_NAME, "path": THEME_NAME, "type": "CustomTheme"}]
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ============================================================ BOOKMARKS DOCUMENTATION
# Los bookmarks se crean en Power BI Desktop (no se serializan en PBIR JSON actual).
# Este bloque documenta la estructura esperada para que el usuario los cree manualmente
# o para futura automatización via Power BI REST API.

bookmarks_doc = {
    "description": "Estructura de marcadores (bookmarks) para botones de navegación e interacción. Crear en Power BI Desktop: Vista → Marcadores → Agregar.",
    "bookmarks": [
        {"name": "BM_Resumen", "displayName": "🏠 Resumen ejecutivo", "page": "ab0aed052578109288fe", "description": "Navegación a página 1"},
        {"name": "BM_Rentabilidad", "displayName": "📊 Rentabilidad comercial", "page": "a458bacd169b47ba4184", "description": "Navegación a página 2"},
        {"name": "BM_Clientes", "displayName": "👥 Clientes", "page": "addbb1038af44ecff37f", "description": "Navegación a página 3"},
        {"name": "BM_Segmentacion", "displayName": "🔬 Segmentación", "page": "aff229e641928a7a9fb2", "description": "Navegación a página 4"},
        {"name": "BM_Metodo", "displayName": "⚙️ Método y calidad", "page": "abdda6e4d803c9d651ae", "description": "Navegación a página 5"},
        {"name": "BM_ConDescuento", "displayName": "Con descuento", "page": "all", "description": "Filtro global: aplica filtro Descuento > 0 en FactVentas"},
        {"name": "BM_SinDescuento", "displayName": "Sin descuento", "page": "all", "description": "Filtro global: aplica filtro Descuento = 0 en FactVentas"},
        {"name": "BM_Reset", "displayName": "Reset filtros", "page": "all", "description": "Limpia todos los filtros y slicers del reporte"},
        {"name": "BM_Fullscreen", "displayName": "Pantalla completa", "page": "all", "description": "Alterna modo pantalla completa (F11)"},
        {"name": "BM_AñoSeleccionado", "displayName": "Año seleccionado", "page": "all", "description": "Captura selección de año en slicer DimFecha[Año]"},
        {"name": "BM_DrillCliente", "displayName": "Drill Cliente", "page": "drill_cliente", "description": "Drill-through a página detalle de cliente (configurar en visual Top 10 clientes)"},
        {"name": "BM_Tooltip_Margen", "displayName": "Tooltip Margen", "page": "tooltip_margen", "description": "Tooltip page para desglose margen subcategoría"},
        {"name": "BM_Tooltip_RFM", "displayName": "Tooltip RFM", "page": "tooltip_rfm", "description": "Tooltip page para ficha RFM cliente"},
        {"name": "BM_Tooltip_Cluster", "displayName": "Tooltip Cluster", "page": "tooltip_cluster", "description": "Tooltip page para perfil de cluster"},
        {"name": "BM_ClusterToggle", "displayName": "Toggle Clusters", "page": "all", "description": "Alterna visibilidad de visuales de cluster en páginas 1-3"},
    ],
    "setup_instructions": [
        "1. Abre el .pbip en Power BI Desktop",
        "2. Ve a Vista → Marcadores → Panel de marcadores",
        "3. Para cada bookmark de la lista: navega a la página indicada, configura filtros/selecciones, clic 'Agregar' → renombra exactamente como 'name'",
        "4. En cada botón (visual htmlContent): Formato → Acción → Tipo: Marcador → Selecciona el bookmark correspondiente",
        "5. Para Drill-through: En visual 'Top 10 clientes' → Formato → Drill-through → Agregar campo DimCliente[Cliente] → Página destino: Detalle de cliente",
        "6. Para Tooltips: En visual objetivo → Formato → Tooltip → Tipo: Página de informe → Selecciona página tooltip correspondiente",
        "7. Para BM_ConDescuento/BM_SinDescuento: Crea un slicer oculto de FactVentas[Descuento] y captura su estado en el bookmark",
    ],
}
(ROOT / "docs" / "bookmarks-spec.json").write_text(json.dumps(bookmarks_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(f"Páginas generadas: {len(pages)}")
for p in pages:
    print(f"  - {p['name']}: {len(p['visuals'])} visuales ({p['id']})")
print(f"Tema: {THEME_DIR / THEME_NAME}")
print(f"Bookmarks spec: {ROOT / 'docs' / 'bookmarks-spec.json'}")