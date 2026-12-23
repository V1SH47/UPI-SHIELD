"""Feature contributions from the fitted XGBoost model in log-odds space."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from xgboost import DMatrix


def explain_row(pipeline: Any, row: pd.DataFrame, top_n: int = 5) -> list[dict[str, float | str]]:
    """Return actual TreeSHAP contributions; positive values raise fraud log-odds."""
    if not hasattr(pipeline, "named_steps") or "preprocess" not in pipeline.named_steps:
        raise TypeError("Expected the saved preprocessing/model pipeline")
    estimator = pipeline.named_steps["model"]
    if not hasattr(estimator, "get_booster"):
        raise TypeError("Actual contribution explanations are currently supported for XGBoost")

    transformer = pipeline.named_steps["preprocess"]
    transformed = transformer.transform(row)
    feature_names = transformer.get_feature_names_out().tolist()
    matrix = DMatrix(transformed, feature_names=feature_names)
    contributions = estimator.get_booster().predict(matrix, pred_contribs=True)[0]
    values = contributions[:-1]
    indices = np.argsort(np.abs(values))[::-1][:top_n]
    return [
        {
            "feature": feature_names[int(index)],
            "contribution_log_odds": float(values[index]),
            "direction": "increases" if values[index] > 0 else "decreases" if values[index] < 0 else "neutral",
        }
        for index in indices
    ]
