"""Pruebas de lectura/escritura y metadatos."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from superstore.io import (
    build_manifest,
    jsonable,
    read_raw,
    sha256_file,
    write_csv,
    write_json,
)


def test_read_raw_preserves_identifiers_as_text(tmp_path) -> None:
    path = tmp_path / "raw.csv"
    path.write_text(
        "Row ID,Postal Code,Customer ID\n1,06824,C1\n",
        encoding="utf-8",
    )

    data = read_raw(path, encoding="utf-8")

    assert data.loc[0, "Postal Code"] == "06824"
    assert data.loc[0, "Customer ID"] == "C1"


def test_write_csv_is_atomic_and_writes_dates(tmp_path) -> None:
    path = tmp_path / "nested" / "data.csv"
    data = pd.DataFrame({"fecha": [pd.Timestamp("2024-01-05")], "valor": [1.5]})

    result = write_csv(data, path)
    loaded = pd.read_csv(result)

    assert result == path
    assert loaded.loc[0, "fecha"] == "2024-01-05"
    assert not list(path.parent.glob("*.tmp"))


def test_write_json_and_sha256(tmp_path) -> None:
    path = write_json({"b": 2, "a": 1}, tmp_path / "payload.json")

    assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1, "b": 2}
    assert sha256_file(path) == sha256_file(path)


def test_jsonable_converts_numpy_and_missing_values() -> None:
    payload = jsonable(
        {
            "entero": np.int64(3),
            "flotante": np.float64(1.5),
            "nan": float("nan"),
            "fecha": pd.Timestamp("2024-01-05"),
            "none": None,
        }
    )

    assert payload["entero"] == 3
    assert payload["flotante"] == 1.5
    assert payload["nan"] is None
    assert payload["fecha"] == "2024-01-05T00:00:00"
    assert payload["none"] is None


def test_build_manifest_hashes_source_and_outputs(tmp_path) -> None:
    source = tmp_path / "source.csv"
    source.write_text("a,b\n1,2\n", encoding="utf-8")
    output = write_csv(pd.DataFrame({"a": [1]}), tmp_path / "output.csv")

    manifest = build_manifest(
        project_root=tmp_path,
        run_id="run-1",
        source_path=source,
        outputs=[output],
        metadata={"rows": 1},
    )

    assert manifest["run_id"] == "run-1"
    assert manifest["source"]["path"] == "source.csv"
    assert manifest["source"]["sha256"] == sha256_file(source)
    assert "output.csv" in manifest["outputs"]
    assert manifest["metadata"]["rows"] == 1
