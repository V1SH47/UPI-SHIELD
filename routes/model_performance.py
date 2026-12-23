"""Read-only view of measured model metadata and limitations."""

import json

from flask import Blueprint, current_app, render_template
from flask_login import login_required

from ml_model.predict import METADATA_PATH

model_bp = Blueprint("model", __name__, url_prefix="/model")


@model_bp.get("/performance")
@login_required
def performance():
    try:
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        current_app.logger.exception("Model metadata is unavailable")
        metadata = None
    return render_template("model_performance.html", metadata=metadata)
