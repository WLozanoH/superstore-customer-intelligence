"""Pruebas de integridad para los notebooks de análisis."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pandas as pd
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
def test_notebook_code_is_valid_and_outputs_are_clean(name: str) -> None:
    notebook = _read_notebook(name)
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]

    assert code_cells
    for cell in code_cells:
        source = "".join(cell["source"])
        ast.parse(source)
        assert cell["outputs"] == []
        assert cell["execution_count"] is None


def test_rfm_counts_distinct_orders_and_keeps_profit_separate() -> None:
    notebook = _read_notebook("03_customer_analytics.ipynb")
    function_node = None

    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        module = ast.parse("".join(cell["source"]))
        function_node = next(
            (
                node
                for node in module.body
                if isinstance(node, ast.FunctionDef)
                and node.name == "construir_rfm"
            ),
            function_node,
        )

    assert function_node is not None, "El notebook debe definir construir_rfm()."
    module = ast.Module(body=[function_node], type_ignores=[])
    namespace = {"pd": pd}
    exec(compile(ast.fix_missing_locations(module), "03_customer_analytics.ipynb", "exec"), namespace)

    transacciones = pd.DataFrame(
        {
            "customer_id": ["C1", "C1", "C1", "C2"],
            "order_id": ["O1", "O1", "O2", "O3"],
            "order_date": pd.to_datetime(
                ["2020-01-05", "2020-01-05", "2020-02-01", "2020-01-01"]
            ),
            "sales": [10.0, 5.0, 30.0, 100.0],
            "profit": [2.0, 1.0, -4.0, 10.0],
        }
    )

    rfm = namespace["construir_rfm"](
        transacciones, fecha_referencia="2020-02-02"
    ).set_index("customer_id")

    assert rfm.loc["C1", "recency"] == 1
    assert rfm.loc["C1", "frequency"] == 2
    assert rfm.loc["C1", "monetary"] == pytest.approx(45.0)
    assert rfm.loc["C1", "profit"] == pytest.approx(-1.0)
    assert rfm.loc["C2", "recency"] == 32
    assert rfm.loc["C2", "frequency"] == 1
