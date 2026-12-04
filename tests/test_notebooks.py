"""Pruebas de integridad de los notebooks de análisis."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = (
    "01_data_quality.ipynb",
    "02_exploratory_analysis.ipynb",
    "03_customer_analytics.ipynb",
    "04_customer_segmentation.ipynb",
)


def _read_notebook(name: str) -> dict:
    with (ROOT / "notebooks" / name).open(encoding="utf-8") as file:
        return json.load(file)


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook_code_is_valid_and_outputs_are_rendered(name: str) -> None:
    """Los notebooks se versionan con resultados visibles para poder revisarlos.

    Se valida que el código sea Python sintácticamente válido y que la estructura
    de outputs sea la esperada por Jupyter. No se exige que todas las celdas
    tengan salida, pero sí que el notebook conserve al menos una.
    """
    notebook = _read_notebook(name)
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]

    assert code_cells
    rendered_outputs = 0
    for cell in code_cells:
        source = "".join(cell["source"])
        ast.parse(source)
        assert isinstance(cell["outputs"], list)
        assert cell["execution_count"] is None or isinstance(cell["execution_count"], int)
        rendered_outputs += len(cell["outputs"])

    assert rendered_outputs > 0


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook_uses_the_superstore_package(name: str) -> None:
    notebook = _read_notebook(name)
    source = "\n".join(
        "".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code"
    )

    assert "superstore" in source
    assert "def construir_rfm" not in source
