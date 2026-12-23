"""Validated inference helpers for the saved PaySim fraud model."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from ml_model.explain import explain_row
from ml_model.preprocessing import FEATURE_COLUMNS


ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "ml_model" / "models"
MODEL_PATH = MODEL_DIR / "upi_shield_fraud_model.joblib"
METADATA_PATH = MODEL_DIR / "upi_shield_fraud_model_metadata.json"
ALLOWED_TYPES = {"CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"}


def load_model(model_path: Path = MODEL_PATH, metadata_path: Path = METADATA_PATH) -> tuple[Any, dict]:
    """Load the trusted local artifact and its metadata."""
    if not model_path.is_file() or not metadata_path.is_file():
        raise FileNotFoundError("Trained model files are missing; run the documented training command first")
    model = joblib.load(model_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("feature_columns") != FEATURE_COLUMNS:
        raise ValueError("Saved model feature schema does not match the application")
    return model, metadata


def validate_transaction(transaction: dict[str, Any]) -> pd.DataFrame:
    if not isinstance(transaction, dict):
        raise ValueError("Transaction must be an object")
    missing = set(FEATURE_COLUMNS) - set(transaction)
    unexpected = set(transaction) - set(FEATURE_COLUMNS)
    if missing:
        raise ValueError(f"Missing required features: {', '.join(sorted(missing))}")
    if unexpected:
        raise ValueError(f"Unexpected features: {', '.join(sorted(unexpected))}")

    step = transaction["step"]
    if isinstance(step, bool) or not isinstance(step, int) or not 1 <= step <= 743:
        raise ValueError("step must be an integer from 1 through 743 (observed PaySim simulation hours)")
    transaction_type = transaction["type"]
    if not isinstance(transaction_type, str) or transaction_type not in ALLOWED_TYPES:
        raise ValueError(f"type must be one of: {', '.join(sorted(ALLOWED_TYPES))}")
    amount = transaction["amount"]
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise ValueError("amount must be a number")
    if not math.isfinite(float(amount)) or amount < 0:
        raise ValueError("amount must be finite and non-negative")

    return pd.DataFrame([{"step": step, "type": transaction_type, "amount": float(amount)}], columns=FEATURE_COLUMNS)


def predict_transaction(transaction: dict[str, Any], model: Any | None = None, metadata: dict | None = None) -> dict:
    row = validate_transaction(transaction)
    if model is None or metadata is None:
        model, metadata = load_model()
    score = float(model.predict_proba(row)[0, 1])
    threshold = float(metadata["validation_threshold"])
    risk_score = max(0, min(100, round(score * 100)))
    predicted_class = int(score >= threshold)
    risk_level = "High" if predicted_class else "Low" if risk_score <= 30 else "Medium"
    explanation = explain_row(model, row)
    return {
        "predicted_class": predicted_class,
        "status": "Suspicious" if predicted_class else "Legitimate",
        "fraud_score": score,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "decision_threshold": threshold,
        "threshold_strategy": metadata.get("threshold_strategy", "validation-selected"),
        "explanation": explanation,
        "disclaimer": "Academic PaySim proxy score only; not calibrated to real UPI fraud and does not block payments.",
    }
