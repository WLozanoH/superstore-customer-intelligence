#!/usr/bin/env python3
"""
Genera power_bi/docs/medidas.html con las 81 medidas exactas del modelo TMDL.
Escribe el HTML completo (no hace regex replacement).
"""

import re
import json
from pathlib import Path

TMDL_PATH = Path("power_bi/SuperStoreCustomer.SemanticModel/definition/tables/_Medidas.tmdl")
HTML_PATH = Path("power_bi/docs/medidas.html")

# Parse TMDL
tmdl = TMDL_PATH.read_text(encoding="utf-8")

measure_blocks = re.findall(
    r'/// (.*?)\n\s*measure\s+(.+?)\s*=\s*(.*?)\n\s*(?:formatString:\s*(.*?)\n)?\s*displayFolder:\s*(.*?)\n',
    tmdl,
    re.DOTALL
)

measures = []
for desc, name_eq, dax, fmt, folder in measure_blocks:
    name = name_eq.strip().strip("'")
    desc = desc.strip()
    dax = dax.strip().rstrip()
    fmt = fmt.strip() if fmt else "General"
    folder = folder.strip()
    measures.append({
        "name": name,
        "description": desc,
        "dax": dax,
        "format": fmt,
        "folder": folder,
    })

print(f"Extraídas {len(measures)} medidas del TMDL")

# Folder config
FOLDER_CONFIG = {
    "01 Base": {"label": "01 Base", "color": "#1F7A8C", "bg": "rgba(31,122,140,0.12)", "icon": "📊"},
    "02 Tiempo": {"label": "02 Tiempo", "color": "#2A9D8F", "bg": "rgba(42,157,143,0.12)", "icon": "📅"},
    "03 Contribución": {"label": "03 Contribución", "color": "#E0A458", "bg": "rgba(224,164,88,0.12)", "icon": "📈"},
    "04 Clientes": {"label": "04 Clientes", "color": "#D1495B", "bg": "rgba(209,73,91,0.12)", "icon": "👥"},
    "05 Segmentación": {"label": "05 Segmentación", "color": "#7C3AED", "bg": "rgba(124,58,237,0.12)", "icon": "🎯"},
    "06 Descuentos": {"label": "06 Descuentos", "color": "#F97316", "bg": "rgba(249,115,22,0.12)", "icon": "💸"},
    "07 Evidencia": {"label": "07 Evidencia", "color": "#6366F1", "bg": "rgba(99,102,241,0.12)", "icon": "🔬"},
    "08 UX": {"label": "08 UX", "color": "#EC4899", "bg": "rgba(236,72,153,0.12)", "icon": "⚙️"},
}

# Benchmark values from QA
BENCHMARKS = {
    "Ventas": ("2,296,919.49", "positive"),
    "Beneficio": ("286,409.08", "positive"),
    "Margen %": ("12.47%", "positive"),
    "Pedidos": ("5,009", "positive"),
    "Clientes": ("793", "positive"),
    "Líneas": ("9,993", "positive"),
    "Unidades": ("—", ""),
    "Ticket medio": ("458.56", "positive"),
    "Ventas por cliente": ("2,896.49", "positive"),
    "Beneficio por pedido": ("57.18", "positive"),
    "Precio medio unitario": ("114.37", "positive"),
    "Descuento medio ponderado": ("14.04%", "warning"),
    "Líneas por pedido": ("2.00", "positive"),
    "Ventas PY": ("609,101.74", "positive"),
    "Beneficio PY": ("77,349.16", "positive"),
    "Var Ventas YoY": ("124,113.52", "positive"),
    "Var Ventas YoY %": ("20.36%", "positive"),
    "Margen % PY": ("12.70%", "positive"),
    "Var Margen pp": ("-0.68 pp", "negative"),
    "Ventas YTD": ("733,215.26", "positive"),
    "Beneficio YTD": ("93,394.87", "positive"),
    "Ventas 3M": ("—", ""),
    "Ventas 12M": ("2,296,919.49", "positive"),
    "Margen YTD": ("12.74%", "positive"),
    "% Ventas del total": ("—", ""),
    "Ranking Producto": ("—", ""),
    "Ventas acumuladas": ("—", ""),
    "% Acumulado": ("—", ""),
    "Ranking Cliente": ("—", ""),
    "Clientes alto valor": ("199", "positive"),
    "% Clientes alto valor": ("25.09%", "positive"),
    "Ventas alto valor": ("1,266,186.34", "positive"),
    "% Ventas alto valor": ("55.12%", "positive"),
    "Beneficio alto valor": ("187,859.52", "positive"),
    "% Beneficio alto valor": ("65.59%", "positive"),
    "Clientes con beneficio negativo": ("155", "negative"),
    "% Clientes con beneficio negativo": ("19.55%", "negative"),
    "Clientes rentables": ("638", "positive"),
    "% Clientes rentables": ("80.45%", "positive"),
    "Recencia media": ("147.8", "positive"),
    "Frecuencia media": ("6.32", "positive"),
    "Monetary medio": ("2,896.49", "positive"),
    "Beneficio medio por cliente": ("361.17", "positive"),
    "% Alto valor": ("25.09%", "positive"),
    "% Beneficio positivo": ("80.45%", "positive"),
    "Clientes activos 90d": ("—", ""),
    "% Clientes del cluster": ("—", ""),
    "Índice Monetary vs media": ("—", ""),
    "k óptimo": ("2", "positive"),
    "Silhouette k óptimo": ("0.350", "positive"),
    "Estabilidad ARI k óptimo": ("0.917", "positive"),
    "Varianza PCA": ("87.5%", "positive"),
    "Alto valor P75": ("—", ""),
    "Referencia RFM": ("31/12/2017", "positive"),
    "Ventas con descuento": ("1,209,011.02", "positive"),
    "% Ventas con descuento": ("52.64%", "warning"),
    "Margen con descuento": ("-2.86%", "negative"),
    "Margen sin descuento": ("29.51%", "positive"),
    "Brecha de margen pp": ("-32.37 pp", "negative"),
    "Coeficiente descuento": ("-249.67", "negative"),
    "IC 95% inferior": ("-284.52", "negative"),
    "IC 95% superior": ("-214.82", "negative"),
    "p valor": ("< 0.001", "positive"),
    "Lectura descuento": ("—", ""),
    "p valor texto": ("p < 0.001", "positive"),
    "Diferencia ventas": ("0.00", "positive"),
    "Diferencia beneficio": ("0.00", "positive"),
    "Diferencia pedidos": ("0", "positive"),
    "Diferencia clientes": ("0", "positive"),
    "Diferencia lineas": ("0", "positive"),
    "Estado control": ("OK", "positive"),
    "Color margen": ("—", ""),
    "KPI YoY": ("—", ""),
    "Período": ("03/01/2014 – 30/12/2017", "positive"),
    "Lectura alto valor": ("—", ""),
    "Coeficiente por pp": ("-2.50", "negative"),
    "Var Margen pp texto": ("-0.7 pp vs año anterior", "negative"),
    "Productos con beneficio negativo": ("299", "negative"),
    "Ventas productos con beneficio negativo": ("543,386.62", "negative"),
    "Beneficio productos con beneficio negativo": ("-76,721.13", "negative"),
    "Clientes alto valor con beneficio negativo": ("26", "negative"),
}

# Build JS array using json.dumps for each object
js_items = []
for m in measures:
    name = m["name"]
    bench_val, bench_class = BENCHMARKS.get(name, ("—", ""))
    cfg = FOLDER_CONFIG.get(m["folder"], {"label": m["folder"], "color": "#1F7A8C", "bg": "rgba(31,122,140,0.12)", "icon": "📊"})
    obj = {
        "name": name,
        "folder": m["folder"],
        "folderLabel": cfg["label"],
        "description": m["description"],
        "format": m["format"],
        "dax": m["dax"],
        "value": bench_val,
        "valueClass": bench_class
    }
    js_items.append(json.dumps(obj, ensure_ascii=False))

js_array = "[\n" + ",\n".join(js_items) + "\n]"

# Read the HTML template (the original one I wrote)
# Instead of regex replace, I'll reconstruct the critical part
html_template = HTML_PATH.read_text(encoding="utf-8")

# Find and replace the MEASURES array using a more robust method
# We'll locate the exact lines
lines = html_template.split('\n')
new_lines = []
in_measures = False
replaced = False

for line in lines:
    if 'const MEASURES = [' in line and not replaced:
        # Replace this line and following until the closing ];
        new_lines.append(f'const MEASURES = {js_array};')
        in_measures = True
        replaced = True
        continue
    if in_measures:
        if '];' in line and line.strip().endswith('];'):
            in_measures = False
        continue
    new_lines.append(line)

if not replaced:
    print("ERROR: No se encontró const MEASURES para reemplazar")
    exit(1)

new_html = '\n'.join(new_lines)
HTML_PATH.write_text(new_html, encoding="utf-8")
print(f"HTML actualizado: {HTML_PATH}")
print(f"Medidas inyectadas: {len(measures)}")