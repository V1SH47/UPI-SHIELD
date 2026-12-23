"""Shared PaySim preprocessing for training and inference."""

from __future__ import annotations

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler


FEATURE_COLUMNS = ["step", "type", "amount"]
TARGET_COLUMN = "isFraud"


def make_preprocessor() -> ColumnTransformer:
    """Encode type and scale time/amount using training-fitted transforms."""
    amount_pipeline = Pipeline(
        [
            ("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
            ("scale", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("step", StandardScaler(), ["step"]),
            ("amount", amount_pipeline, ["amount"]),
            ("type", OneHotEncoder(handle_unknown="ignore"), ["type"]),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
