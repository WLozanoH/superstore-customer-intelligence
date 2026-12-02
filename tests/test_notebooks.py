"""Pruebas de integridad para los notebooks de análisis."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ("01_data_quality.ipynb", "02_exploratory_analysis.ipynb")


def _read_notebook(name: str) -> dict:
    with (ROOT / "notebooks" / name).open(encoding="utf-8") as file:
        return json.load(file)


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook_code_is_valid_and_outputs_are_clean(name: str) -> None:
    notebook = _read_notebook(name)
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]

    assert code_cells
    for cell in code_cells:
        source = "".join(cell["source"])
        ast.parse(source)
        assert cell["outputs"] == []
        assert cell["execution_count"] is None
