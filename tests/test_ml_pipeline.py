"""Unit and artifact tests for shared PaySim preprocessing and inference."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from ml_model.predict import load_model, predict_transaction, validate_transaction
from ml_model.preprocessing import FEATURE_COLUMNS, make_preprocessor


ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "ml_model" / "models" / "upi_shield_fraud_model.joblib"
METADATA_PATH = ROOT / "ml_model" / "models" / "upi_shield_fraud_model_metadata.json"
LABELED_EXAMPLES = [
    {"step": 1, "type": "PAYMENT", "amount": 9839.64, "isFraud": 0},
    {"step": 1, "type": "TRANSFER", "amount": 181.0, "isFraud": 1},
]


def test_preprocessing_fits_all_documented_transaction_types() -> None:
    rows = pd.DataFrame(
        [
            {"step": i + 1, "type": kind, "amount": float(i * 10)}
            for i, kind in enumerate(["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"])
        ]
    )
    transformed = make_preprocessor().fit_transform(rows)
    assert transformed.shape == (5, 7)
    assert np.isfinite(transformed.toarray() if hasattr(transformed, "toarray") else transformed).all()


@pytest.mark.parametrize("kind", ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"])
def test_inference_type_matches_a_category_seen_by_the_model(artifact: tuple[object, dict], kind: str) -> None:
    model, metadata = artifact
    validate_transaction({"step": 400, "type": kind, "amount": 100.0})
    encoder = model.named_steps["preprocess"].named_transformers_["type"]
    assert kind in encoder.categories_[0]
    result = predict_transaction({"step": 400, "type": kind, "amount": 100.0}, model=model, metadata=metadata)
    assert result["status"] in {"Legitimate", "Suspicious"}


@pytest.fixture(scope="module")
def artifact() -> tuple[object, dict]:
    if not MODEL_PATH.is_file() or not METADATA_PATH.is_file():
        pytest.skip("Train the PaySim model before running artifact tests")
    return load_model()


@pytest.mark.parametrize("sample", LABELED_EXAMPLES)
def test_labeled_unseen_samples_return_valid_predictions(artifact: tuple[object, dict], sample: dict) -> None:
    model, metadata = artifact
    result = predict_transaction(
        {key: sample[key] for key in FEATURE_COLUMNS}, model=model, metadata=metadata
    )
    assert result["predicted_class"] in (0, 1)
    assert result["status"] in {"Legitimate", "Suspicious"}
    assert 0.0 <= result["fraud_score"] <= 1.0
    assert 0 <= result["risk_score"] <= 100
    assert result["risk_level"] in {"Low", "Medium", "High"}
    assert (result["risk_level"] == "High") == bool(result["predicted_class"])
    assert result["explanation"]
    assert all("contribution_log_odds" in factor for factor in result["explanation"])


def test_missing_and_unexpected_features_are_rejected() -> None:
    with pytest.raises(ValueError, match="Missing required features"):
        validate_transaction({"step": 10, "amount": 100.0})
    with pytest.raises(ValueError, match="Unexpected features"):
        validate_transaction({"step": 10, "type": "PAYMENT", "amount": 100.0, "otp": "never"})


@pytest.mark.parametrize(
    "transaction",
    [
        {"step": 0, "type": "PAYMENT", "amount": 1.0},
        {"step": 744, "type": "PAYMENT", "amount": 1.0},
        {"step": 744, "type": "PAYMENT", "amount": 1.0},
        {"step": 745, "type": "PAYMENT", "amount": 1.0},
        {"step": True, "type": "PAYMENT", "amount": 1.0},
        {"step": 1.5, "type": "PAYMENT", "amount": 1.0},
        {"step": 1, "type": "UNKNOWN", "amount": 1.0},
        {"step": 1, "type": "CASH-IN", "amount": 1.0},
        {"step": 1, "type": "CASH-OUT", "amount": 1.0},
        {"step": 1, "type": "CASH-IN", "amount": 1.0},
        {"step": 1, "type": "CASH-OUT", "amount": 1.0},
        {"step": 1, "type": "PAYMENT", "amount": -1.0},
        {"step": 1, "type": "PAYMENT", "amount": float("inf")},
        {"step": 1, "type": "PAYMENT", "amount": float("nan")},
        {"step": 1, "type": "PAYMENT", "amount": True},
    ],
)
def test_invalid_transaction_values_are_rejected(transaction: dict) -> None:
    with pytest.raises(ValueError):
        validate_transaction(transaction)


def test_extreme_finite_amount_is_supported(artifact: tuple[object, dict]) -> None:
    model, metadata = artifact
    result = predict_transaction(
        {"step": 743, "type": "TRANSFER", "amount": 92_445_516.64}, model=model, metadata=metadata
    )
    assert 0.0 <= result["fraud_score"] <= 1.0


def test_serialization_preserves_prediction(artifact: tuple[object, dict], tmp_path: Path) -> None:
    model, _ = artifact
    row = pd.DataFrame([{"step": 400, "type": "CASH_OUT", "amount": 250_000.0}], columns=FEATURE_COLUMNS)
    expected = model.predict_proba(row)
    path = tmp_path / "round_trip.joblib"
    joblib.dump(model, path)
    restored = joblib.load(path)
    np.testing.assert_allclose(restored.predict_proba(row), expected, rtol=0, atol=1e-12)


def test_model_metadata_has_feature_schema_and_holdout_evidence(artifact: tuple[object, dict]) -> None:
    _, metadata = artifact
    assert metadata["feature_columns"] == FEATURE_COLUMNS
    assert metadata["split"]["test_used_for_selection"] is False
    assert metadata["final_test_metrics"]["confusion_matrix_labels_0_1"]
