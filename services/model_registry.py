"""Sync the trained model's metadata into the relational model registry."""

from __future__ import annotations

from ml_model.predict import load_model
from database.db_connection import db
from database.models import ModelVersion


def sync_active_model() -> ModelVersion:
    _, metadata = load_model()
    db.session.query(ModelVersion).update({ModelVersion.is_active: False})
    model = db.session.scalar(
        db.select(ModelVersion).where(
            ModelVersion.model_name == metadata["model_name"],
            ModelVersion.version == metadata["version"],
        )
    )
    if model is None:
        model = ModelVersion(
            model_name=metadata["model_name"],
            version=metadata["version"],
            model_path="ml_model/models/upi_shield_fraud_model.joblib",
            evaluation_metrics=metadata["final_test_metrics"],
            is_active=True,
        )
        db.session.add(model)
    else:
        model.evaluation_metrics = metadata["final_test_metrics"]
        model.is_active = True
    db.session.commit()
    return model
