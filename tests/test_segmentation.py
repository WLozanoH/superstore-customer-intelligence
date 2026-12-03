"""Pruebas de segmentación y persistencia del modelo."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from superstore.segmentation import (
    evaluate_k,
    fit_segmentation,
    load_segmentation_artifacts,
    predict_clusters,
    prepare_features,
    profile_clusters,
    save_segmentation_artifacts,
    select_best_k,
)


def test_prepare_features_returns_scaled_matrix(rfm_sample: pd.DataFrame) -> None:
    features, scaler, logged = prepare_features(rfm_sample)

    assert features.shape == (8, 3)
    assert logged.shape == (8, 3)
    assert np.isfinite(features).all()
    assert scaler.mean_.shape == (3,)


def test_prepare_features_rejects_missing_variable(rfm_sample: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Faltan variables"):
        prepare_features(rfm_sample, variables=("recency", "frequency", "missing"))


def test_evaluate_k_and_select_best(rfm_sample: pd.DataFrame) -> None:
    features, _, _ = prepare_features(rfm_sample)
    evaluation = evaluate_k(
        features,
        k_min=2,
        k_max=4,
        stability_iterations=2,
    )

    assert evaluation["k"].tolist() == [2, 3, 4]
    assert evaluation["inertia"].is_monotonic_decreasing
    assert evaluation["silhouette"].notna().all()
    assert select_best_k(evaluation) in {2, 3, 4}


def test_evaluate_k_rejects_insufficient_samples(rfm_sample: pd.DataFrame) -> None:
    features, _, _ = prepare_features(rfm_sample)

    with pytest.raises(ValueError, match="No hay suficientes"):
        evaluate_k(features[:2], k_min=2, k_max=4)


def test_select_best_k_rejects_empty() -> None:
    with pytest.raises(ValueError, match="vacía"):
        select_best_k(pd.DataFrame({"k": [], "silhouette": [], "stability_ari": []}))


def test_fit_segmentation_and_profiles(rfm_sample: pd.DataFrame) -> None:
    features, scaler, _ = prepare_features(rfm_sample)
    segments, artifacts, variance = fit_segmentation(rfm_sample, features, k=3)
    artifacts["scaler"] = scaler
    profiles = profile_clusters(segments)

    assert {"cluster", "pca_1", "pca_2"}.issubset(segments.columns)
    assert segments["cluster"].nunique() <= 3
    assert 0 <= variance <= 1
    assert artifacts["features"] == ["recency", "frequency", "monetary"]
    assert profiles["customer_count"].sum() == 8
    assert profiles["aggregate_margin"].notna().all()


def test_fit_segmentation_rejects_k_greater_than_customers(
    rfm_sample: pd.DataFrame,
) -> None:
    features, _, _ = prepare_features(rfm_sample)

    with pytest.raises(ValueError, match="más clientes"):
        fit_segmentation(rfm_sample, features, k=8)


def test_profile_clusters_rejects_missing_columns(rfm_sample: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Faltan columnas"):
        profile_clusters(rfm_sample.drop(columns=["high_monetary"]))


def test_save_load_and_predict(
    rfm_sample: pd.DataFrame,
    tmp_path,
) -> None:
    features, scaler, _ = prepare_features(rfm_sample)
    segments, artifacts, _ = fit_segmentation(rfm_sample, features, k=2)
    artifacts["scaler"] = scaler
    path = save_segmentation_artifacts(artifacts, tmp_path / "model.joblib")
    loaded = load_segmentation_artifacts(path)
    predictions = predict_clusters(rfm_sample, loaded)

    assert path.exists()
    assert predictions["cluster"].tolist() == segments["cluster"].tolist()
    assert {"pca_1", "pca_2"}.issubset(predictions.columns)
