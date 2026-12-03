"""Segmentación de clientes con K-Means, PCA y evaluación de estabilidad."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

DEFAULT_FEATURES = ("recency", "frequency", "monetary")


def prepare_features(
    rfm: pd.DataFrame,
    variables: tuple[str, ...] = DEFAULT_FEATURES,
) -> tuple[np.ndarray, StandardScaler, pd.DataFrame]:
    """Aplica ``log1p`` y estandariza las variables RFM."""
    missing = [column for column in variables if column not in rfm.columns]
    if missing:
        raise ValueError(f"Faltan variables para segmentar: {missing}")
    if rfm[list(variables)].isna().any().any():
        raise ValueError("Las variables RFM contienen valores faltantes.")
    if len(rfm) < 3:
        raise ValueError("Se necesitan al menos tres clientes para segmentar.")

    logged = np.log1p(rfm[list(variables)].clip(lower=0))
    scaler = StandardScaler()
    scaled = scaler.fit_transform(logged)
    return scaled, scaler, logged


def evaluate_k(
    features: np.ndarray,
    *,
    k_min: int = 2,
    k_max: int = 8,
    random_state: int = 42,
    n_init: int = 20,
    stability_iterations: int = 10,
) -> pd.DataFrame:
    """Compara k con inertia, silhouette y estabilidad por bootstrap."""
    n_samples = features.shape[0]
    effective_max = min(k_max, n_samples - 1)
    if effective_max < k_min:
        raise ValueError(f"No hay suficientes clientes para evaluar k={k_min}: n={n_samples}.")

    rng = np.random.default_rng(random_state)
    rows: list[dict[str, Any]] = []

    for k in range(k_min, effective_max + 1):
        model = KMeans(n_clusters=k, random_state=random_state, n_init=n_init)
        labels = model.fit_predict(features)
        score = float(silhouette_score(features, labels))

        stability_scores: list[float] = []
        for _ in range(stability_iterations):
            indices = rng.integers(0, n_samples, size=n_samples)
            if len(np.unique(indices)) < k:
                continue
            bootstrap = KMeans(
                n_clusters=k,
                random_state=random_state,
                n_init=n_init,
            )
            bootstrap.fit(features[indices])
            boot_labels = bootstrap.predict(features)
            stability_scores.append(float(adjusted_rand_score(labels, boot_labels)))

        rows.append(
            {
                "k": k,
                "inertia": float(model.inertia_),
                "silhouette": score,
                "stability_ari": (
                    float(np.mean(stability_scores)) if stability_scores else float("nan")
                ),
            }
        )

    return pd.DataFrame(rows)


def select_best_k(evaluation: pd.DataFrame) -> int:
    """Selecciona k por silhouette, desempatando por estabilidad y simplicidad."""
    if evaluation.empty:
        raise ValueError("La evaluación de k está vacía.")
    ordered = evaluation.sort_values(
        ["silhouette", "stability_ari", "k"],
        ascending=[False, False, True],
        na_position="last",
    )
    return int(ordered.iloc[0]["k"])


def fit_segmentation(
    rfm: pd.DataFrame,
    features: np.ndarray,
    *,
    k: int,
    random_state: int = 42,
    n_init: int = 20,
    variables: tuple[str, ...] = DEFAULT_FEATURES,
) -> tuple[pd.DataFrame, dict[str, Any], float]:
    """Ajusta K-Means y PCA, y devuelve asignaciones y artefactos."""
    if k < 2:
        raise ValueError("k debe ser al menos 2.")
    if len(rfm) <= k:
        raise ValueError("Se necesitan más clientes que clusters.")

    kmeans = KMeans(n_clusters=k, random_state=random_state, n_init=n_init)
    labels = kmeans.fit_predict(features)
    pca = PCA(n_components=2, random_state=random_state)
    coordinates = pca.fit_transform(features)

    result = rfm.copy()
    result["cluster"] = labels
    result["pca_1"] = coordinates[:, 0]
    result["pca_2"] = coordinates[:, 1]

    artifacts: dict[str, Any] = {
        "kmeans": kmeans,
        "pca": pca,
        "features": list(variables),
    }
    variance = float(pca.explained_variance_ratio_.sum())
    return result, artifacts, variance


def profile_clusters(segments: pd.DataFrame) -> pd.DataFrame:
    """Perfila cada cluster con RFM, ventas, beneficio y márgenes."""
    required = {
        "cluster",
        "customer_id",
        "recency",
        "frequency",
        "monetary",
        "profit",
        "high_monetary",
        "positive_profit",
    }
    missing = required.difference(segments.columns)
    if missing:
        raise ValueError(f"Faltan columnas para perfilar clusters: {sorted(missing)}")

    profiles = (
        segments.groupby("cluster", as_index=False, observed=True)
        .agg(
            customer_count=("customer_id", "nunique"),
            recency_mean=("recency", "mean"),
            recency_median=("recency", "median"),
            frequency_mean=("frequency", "mean"),
            monetary_mean=("monetary", "mean"),
            monetary_median=("monetary", "median"),
            monetary_total=("monetary", "sum"),
            profit_mean=("profit", "mean"),
            profit_total=("profit", "sum"),
            high_monetary_share=("high_monetary", "mean"),
            positive_profit_share=("positive_profit", "mean"),
        )
        .sort_values("cluster")
        .reset_index(drop=True)
    )
    profiles["aggregate_margin"] = profiles["profit_total"] / profiles["monetary_total"]
    return profiles


def save_segmentation_artifacts(artifacts: dict[str, Any], path: Path | str) -> Path:
    """Persiste scaler, K-Means y PCA para scoring futuro."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifacts, destination)
    return destination


def load_segmentation_artifacts(path: Path | str) -> dict[str, Any]:
    """Carga artefactos de segmentación persistidos."""
    return joblib.load(Path(path))


def predict_clusters(
    rfm: pd.DataFrame,
    artifacts: dict[str, Any],
) -> pd.DataFrame:
    """Asigna cluster y coordenadas PCA a clientes nuevos."""
    features = artifacts.get("features", list(DEFAULT_FEATURES))
    scaler = artifacts.get("scaler")
    kmeans = artifacts.get("kmeans")
    pca = artifacts.get("pca")
    if scaler is None or kmeans is None or pca is None:
        raise ValueError("Los artefactos deben incluir scaler, kmeans y pca.")

    missing = [column for column in features if column not in rfm.columns]
    if missing:
        raise ValueError(f"Faltan variables para predecir: {missing}")

    logged = np.log1p(rfm[features].clip(lower=0))
    scaled = scaler.transform(logged)
    coordinates = pca.transform(scaled)

    result = rfm.copy()
    result["cluster"] = kmeans.predict(scaled)
    result["pca_1"] = coordinates[:, 0]
    result["pca_2"] = coordinates[:, 1]
    return result
