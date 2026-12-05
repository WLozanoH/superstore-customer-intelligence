"""Genera power_bi/docs/dax-library.md desde el TMDL de _Medidas.

Uso:
    python power_bi/scripts/export_dax_docs.py
"""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMDL = ROOT / "power_bi" / "SuperStoreCustomer.SemanticModel" / "definition" / "tables" / "_Medidas.tmdl"
OUT = ROOT / "power_bi" / "docs" / "dax-library.md"

MEASURE_RE = re.compile(r"^\tmeasure (.+?)(?: = ?(.*))?$")
PROP_RE = re.compile(r"^\t\t([A-Za-z]+): ?(.*)$")


@dataclass
class Measure:
    name: str
    expression: str = ""
    description: list[str] = field(default_factory=list)
    folder: str = "(sin carpeta)"
    format_string: str = ""


def unquote(name: str) -> str:
    if len(name) >= 2 and name[0] == name[-1] == "'":
        return name[1:-1].replace("''", "'")
    return name


def parse() -> list[Measure]:
    lines = TMDL.read_text(encoding="utf-8").splitlines()
    measures: list[Measure] = []
    pending_description: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("///"):
            pending_description.append(stripped[3:].strip())
            i += 1
            continue
        match = MEASURE_RE.match(line)
        if not match:
            if line.strip():
                pending_description = []
            i += 1
            continue

        name = unquote(match.group(1).strip())
        expression_lines: list[str] = []
        inline = match.group(2)
        if inline:
            expression_lines.append(inline)
        i += 1
        while i < len(lines):
            current = lines[i]
            if current.startswith("\t\t") and not current.startswith("\t\t\t"):
                break
            if current.startswith("\tmeasure "):
                break
            if current.strip():
                expression_lines.append(current)
            i += 1

        measure = Measure(name=name, description=pending_description[:])
        pending_description = []
        while i < len(lines):
            current = lines[i]
            prop = PROP_RE.match(current)
            if prop:
                key, value = prop.group(1), prop.group(2)
                if key == "displayFolder":
                    measure.folder = value.strip() or "(sin carpeta)"
                elif key == "formatString":
                    measure.format_string = value.strip()
                i += 1
                continue
            if current.startswith("\tmeasure ") or current.startswith("/// "):
                break
            if current.strip():
                break
            i += 1

        if expression_lines:
            measure.expression = textwrap.dedent("\n".join(expression_lines)).strip()
        measures.append(measure)

    return measures


def main() -> None:
    measures = parse()
    folders: dict[str, list[Measure]] = {}
    for measure in measures:
        folders.setdefault(measure.folder, []).append(measure)

    lines = [
        "# Librería DAX",
        "",
        "Medidas del modelo `_Medidas`, agrupadas por carpeta de visualización.",
        "",
        f"- **Total:** {len(measures)} medidas",
        f"- **Carpetas:** {len(folders)}",
        "- **Fuente:** `power_bi/SuperStoreCustomer.SemanticModel/definition/tables/_Medidas.tmdl`",
        "",
        "## Índice",
        "",
    ]
    for folder in sorted(folders):
        lines.append(f"- [{folder}](#{folder.lower().replace(' ', '-').replace('ó', 'o').replace('í', 'i').replace('é', 'e').replace('á', 'a')}) — {len(folders[folder])} medidas")

    for folder in sorted(folders):
        lines += ["", f"## {folder}", ""]
        for measure in folders[folder]:
            lines.append(f"### {measure.name}")
            lines.append("")
            if measure.description:
                lines.append(" ".join(measure.description))
                lines.append("")
            meta = []
            if measure.format_string:
                meta.append(f"Formato: `{measure.format_string}`")
            if meta:
                lines.append(" · ".join(meta))
                lines.append("")
            lines.append("```dax")
            lines.append(measure.expression or "-- Sin expresión")
            lines.append("```")
            lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generado {OUT} con {len(measures)} medidas en {len(folders)} carpetas")


if __name__ == "__main__":
    main()
