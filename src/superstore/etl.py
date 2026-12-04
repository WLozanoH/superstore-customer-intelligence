"""ETL, validaciones y dimensiones del dataset Superstore.

Flujo: normalizar nombres -> convertir tipos -> validar reglas de negocio ->
deduplicar por clave de negocio -> construir dimensiones.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

# Columnas mínimas que deben existir para que el ETL pueda operar.
REQUIRED_COLUMNS = {
    "row_id",
    "order_id",
    "order_date",
    "ship_date",
    "ship_mode",
    "customer_id",
    "customer_name",
    "segment",
    "country",
    "city",
    "state",
    "postal_code",
    "region",
    "product_id",
    "category",
    "sub_category",
    "product_name",
    "sales",
    "quantity",
    "discount",
    "profit",
}

# Un nulo aquí rompe métricas, claves o validaciones; se comprueba antes de seguir.
CRITICAL_COLUMNS = (
    "row_id",
    "order_id",
    "order_date",
    "ship_date",
    "customer_id",
    "product_id",
    "sales",
    "quantity",
    "discount",
    "profit",
)

# Atributos descriptivos que tampoco se imputan: se exige que vengan completos.
DIMENSION_COLUMNS = (
    "ship_mode",
    "customer_name",
    "segment",
    "country",
    "city",
    "state",
    "region",
    "product_name",
    "category",
    "sub_category",
)

DATE_COLUMNS = ("order_date", "ship_date")
NUMERIC_COLUMNS = ("row_id", "sales", "quantity", "discount", "profit")


def normalize_columns(data: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una copia con nombres de columna en ``snake_case``."""
    normalized = data.copy()
    # Se reemplaza cualquier secuencia no alfanumérica por ``_`` para unificar
    # nombres como "Sub-Category" y "Sub Category".
    normalized.columns = (
        normalized.columns.str.strip()
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )

    # Dos columnas distintas podrían colapsar al mismo nombre; es preferible
    # fallar aquí antes de que pandas sobrescriba datos en silencio.
    duplicated = normalized.columns[normalized.columns.duplicated()].tolist()
    if duplicated:
        raise ValueError(
            f"La normalización de columnas produjo nombres duplicados: {sorted(set(duplicated))}"
        )
    return normalized


def _strip_text(data: pd.DataFrame) -> pd.DataFrame:
    result = data.copy()
    # Solo se recortan columnas de texto; fechas y números se convierten aparte.
    text_columns = result.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        result[column] = result[column].astype("string").str.strip()
    return result


def normalize_postal_code(series: pd.Series) -> pd.Series:
    """Normaliza códigos postales de EE. UU. a texto de 5 dígitos.

    El código postal es un identificador, no una medida. Leerlo como número
    elimina ceros a la izquierda y rompe análisis geográficos.
    """
    values = series.astype("string").str.strip()
    # Se conservan como máximo cinco dígitos y se rellena con ceros a la izquierda.
    digits = values.str.extract(r"(\d{1,5})", expand=False)
    normalized = digits.str.zfill(5)

    # Un valor distinto de cinco dígitos indica un problema de origen; no se
    # corrige a ciegas porque podría alterar la geografía del cliente.
    present = normalized.dropna()
    invalid = present.loc[~present.str.fullmatch(r"\d{5}")]
    if not invalid.empty:
        raise ValueError(
            f"Hay códigos postales con formato inválido: {sorted(invalid.unique())[:10]}"
        )
    return normalized.astype("string")


def _validate_no_nulls(data: pd.DataFrame, columns: Iterable[str]) -> None:
    nulls = data[list(columns)].isna().sum()
    if nulls.gt(0).any():
        # Se muestra el conteo por columna para facilitar el diagnóstico.
        raise ValueError(
            "Hay nulos o conversiones inválidas en campos obligatorios:\n"
            f"{nulls[nulls.gt(0)].to_string()}"
        )


def _validate_consistency(data: pd.DataFrame, key: str, attributes: Iterable[str]) -> None:
    for attribute in attributes:
        conflicts = data.groupby(key, observed=True)[attribute].nunique(dropna=False)
        if conflicts.gt(1).any():
            # Si una clave tiene más de un valor para el mismo atributo, la relación
            # 1:1 se rompe y las dimensiones dejarían de ser deterministas.
            examples = conflicts[conflicts.gt(1)].index[:5].tolist()
            raise ValueError(f"{key} no es consistente con {attribute}. Ejemplos: {examples}")


def clean_superstore(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Limpia, valida y deduplica el dataset fuente.

    La deduplicación usa una clave de negocio: todas las columnas originales
    excepto ``row_id``. Como ``row_id`` es un sustituto único, incluirlo haría
    que ``drop_duplicates`` nunca eliminara duplicados reales.
    """
    # Se guarda el tamaño original antes de filtrar para el reporte de calidad.
    source_rows = len(raw)
    data = normalize_columns(raw)
    data = _strip_text(data)

    missing = REQUIRED_COLUMNS.difference(data.columns)
    if missing:
        raise ValueError(f"Faltan columnas obligatorias: {sorted(missing)}")

    for column in DATE_COLUMNS:
        # ``errors="coerce"`` convierte formatos inválidos en NaT; la validación
        # posterior los detecta como nulos.
        data[column] = pd.to_datetime(data[column], format="%m/%d/%Y", errors="coerce")

    for column in NUMERIC_COLUMNS:
        # Igual que las fechas: lo no numérico se vuelve NaN y se valida después.
        data[column] = pd.to_numeric(data[column], errors="coerce")

    # El código postal se trata como identificador, no como medida numérica.
    data["postal_code"] = normalize_postal_code(data["postal_code"])

    _validate_no_nulls(data, CRITICAL_COLUMNS)
    _validate_no_nulls(data, (*DIMENSION_COLUMNS, "postal_code"))

    if data.empty:
        raise ValueError("El dataset fuente no contiene filas.")

    if not (data["quantity"] % 1 == 0).all():
        raise ValueError("La cantidad contiene valores no enteros.")
    if not (data["row_id"] % 1 == 0).all():
        raise ValueError("row_id contiene valores no enteros.")

    data["quantity"] = data["quantity"].astype("int64")
    data["row_id"] = data["row_id"].astype("int64")

    if (data["sales"] < 0).any():
        raise ValueError("Se encontraron ventas negativas; revisar antes de continuar.")
    if (data["quantity"] <= 0).any():
        raise ValueError("Se encontraron cantidades no positivas.")
    if (~data["discount"].between(0, 1)).any():
        raise ValueError("Hay descuentos fuera del intervalo [0, 1].")
    if (data["ship_date"] < data["order_date"]).any():
        raise ValueError("Hay envíos anteriores a la fecha del pedido.")

    # Reglas de negocio: un pedido pertenece a un cliente/fecha y un producto a
    # una categoría/subcategoría. Si no se cumple, las dimensiones serían ambiguas.
    _validate_consistency(data, "order_id", ("customer_id", "order_date"))
    _validate_consistency(data, "product_id", ("category", "sub_category"))
    _validate_consistency(data, "customer_id", ("customer_name", "segment"))

    # ``row_id`` es un sustituto único; si entra en la clave, nunca habría duplicados.
    business_key = [column for column in data.columns if column != "row_id"]
    duplicated_rows = int(data.duplicated(subset=business_key, keep="first").sum())
    data = data.drop_duplicates(subset=business_key, keep="first").copy()

    if data["row_id"].duplicated().any():
        raise ValueError("row_id no es único después de eliminar duplicados de negocio.")

    # Orden estable para que los CSV y las métricas sean reproducibles.
    data = data.sort_values(["order_date", "order_id", "row_id"]).reset_index(drop=True)

    # Este reporte alimenta ``resumen_calidad.csv`` y la narrativa del notebook 01.
    report: dict[str, object] = {
        "filas_fuente": source_rows,
        "filas_limpias": len(data),
        "duplicados_eliminados": duplicated_rows,
        "clientes_unicos": int(data["customer_id"].nunique()),
        "pedidos_unicos": int(data["order_id"].nunique()),
        "productos_unicos": int(data["product_id"].nunique()),
        "fecha_minima_pedido": data["order_date"].min().date().isoformat(),
        "fecha_maxima_pedido": data["order_date"].max().date().isoformat(),
        "codigos_postales_nulos": int(data["postal_code"].isna().sum()),
        "regiones_unicas": int(data["region"].nunique()),
    }
    return data, report


def build_quality_summary(report: dict[str, object]) -> pd.DataFrame:
    """Convierte el reporte del ETL en una tabla exportable."""
    # Se renombra solo lo necesario para que el CSV final sea legible.
    labels = {
        "filas_fuente": "filas_fuente",
        "filas_limpias": "filas_limpias",
        "duplicados_eliminados": "duplicados_negocio_eliminados",
        "clientes_unicos": "clientes_unicos",
        "pedidos_unicos": "pedidos_unicos",
        "productos_unicos": "productos_unicos",
        "fecha_minima_pedido": "fecha_minima_pedido",
        "fecha_maxima_pedido": "fecha_maxima_pedido",
        "codigos_postales_nulos": "codigos_postales_nulos",
        "regiones_unicas": "regiones_unicas",
    }
    return pd.DataFrame(
        {
            "indicador": [labels[key] for key in labels],
            "valor": [report[key] for key in labels],
        }
    )


def _mode(values: pd.Series) -> object:
    """Moda determinista con desempate alfabético."""
    clean = values.dropna()
    if clean.empty:
        return pd.NA
    counts = clean.value_counts()
    top = counts[counts == counts.max()].index.tolist()
    # El desempate alfabético evita que el resultado dependa del orden de las filas.
    return sorted(str(value) for value in top)[0]


def _canonical_name(values: pd.Series) -> object:
    # Se elige el nombre más frecuente para que la dimensión sea estable.
    return _mode(values)


def build_product_dimension(data: pd.DataFrame) -> pd.DataFrame:
    """Crea una dimensión de producto con un nombre canónico por ``product_id``.

    El dataset contiene ``product_id`` con más de un ``product_name``. Se usa el
    nombre más frecuente y se conserva ``name_variants`` para auditar la fuente.
    """
    dimension = (
        data.groupby("product_id", as_index=False, observed=True)
        .agg(
            product_name=("product_name", _canonical_name),
            category=("category", "first"),
            sub_category=("sub_category", "first"),
            # ``nunique`` documenta cuántas variantes de nombre traía la fuente.
            name_variants=("product_name", "nunique"),
        )
        .sort_values("product_id")
        .reset_index(drop=True)
    )
    assert_unique_key(dimension, "product_id", "product_dim")
    return dimension


def build_customer_dimension(data: pd.DataFrame) -> pd.DataFrame:
    """Crea una dimensión de cliente con una regla explícita para la región.

    ``region`` es un atributo de pedido y no es estable por cliente. Se expone
    ``primary_region`` (moda), ``last_region`` (último pedido) y
    ``region_count`` para que el consumidor elija la regla adecuada.
    """
    # El orden por fecha permite que ``last_region`` sea realmente la última compra.
    ordered = data.sort_values(["order_date", "row_id"])
    dimension = (
        ordered.groupby("customer_id", as_index=False, observed=True)
        .agg(
            customer_name=("customer_name", "first"),
            segment=("segment", "first"),
            # La moda representa la región más habitual del cliente.
            primary_region=("region", _mode),
            last_region=("region", lambda values: values.iloc[-1]),
            # ``region_count`` > 1 indica que el cliente compró en varias regiones.
            region_count=("region", "nunique"),
            primary_city=("city", _mode),
            primary_state=("state", _mode),
            primary_postal_code=("postal_code", _mode),
            orders=("order_id", "nunique"),
            first_order_date=("order_date", "min"),
            last_order_date=("order_date", "max"),
        )
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    assert_unique_key(dimension, "customer_id", "customer_dim")
    return dimension


def assert_unique_key(data: pd.DataFrame, key: str, name: str) -> None:
    """Falla si una clave no es única."""
    # Una dimensión con claves duplicadas rompería los ``merge`` posteriores.
    if data[key].duplicated().any():
        raise ValueError(f"La clave {key} no es única en {name}.")
