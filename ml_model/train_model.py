"""Compare fraud models on chronological PaySim splits and save a final model."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from ml_model.preprocessing import FEATURE_COLUMNS, TARGET_COLUMN, make_preprocessor


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "dataset" / "raw" / "PS_20174392719_1491204439457_log.csv"
MODEL_DIR = ROOT / "ml_model" / "models"
REPORT_DIR = ROOT / "reports"
RANDOM_STATE = 42
TRAIN_END_STEP = 520
VALIDATION_END_STEP = 632
TRAIN_SAMPLE_FRACTION = 0.20
TARGET_VALIDATION_RECALL = 0.80


def choose_f1_threshold(y_true: np.ndarray, probabilities: np.ndarray) -> float:
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    if thresholds.size == 0:
        return 0.5
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    best = np.flatnonzero(f1 == f1.max())
    # When F1 ties, choose the threshold with better recall.
    index = int(best[np.argmax(recall[best])])
    return float(thresholds[index])


def choose_recall_threshold(
    y_true: np.ndarray, probabilities: np.ndarray, target_recall: float
) -> float:
    """Choose the highest-precision validation threshold reaching target recall."""
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    eligible = np.flatnonzero(recall[:-1] >= target_recall)
    if not eligible.size:
        raise ValueError(f"Validation data cannot reach recall {target_recall:.3f}")
    return float(thresholds[eligible[np.argmax(precision[eligible])]])


def measure(y_true: np.ndarray, probabilities: np.ndarray, threshold: float) -> dict[str, Any]:
    predictions = (probabilities >= threshold).astype(np.int8)
    matrix = confusion_matrix(y_true, predictions, labels=[0, 1])
    return {
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "threshold": float(threshold),
        "confusion_matrix_labels_0_1": matrix.tolist(),
        "classification_report": classification_report(
            y_true, predictions, labels=[0, 1], target_names=["legitimate", "fraud"],
            output_dict=True, zero_division=0,
        ),
    }


def candidate_models(scale_pos_weight: float) -> dict[str, list[tuple[str, Any]]]:
    return {
        "Logistic Regression": [
            ("C=0.1", LogisticRegression(C=0.1, class_weight="balanced", solver="lbfgs", max_iter=200, random_state=RANDOM_STATE)),
            ("C=1.0", LogisticRegression(C=1.0, class_weight="balanced", solver="lbfgs", max_iter=200, random_state=RANDOM_STATE)),
        ],
        "Decision Tree": [
            ("max_depth=8", DecisionTreeClassifier(max_depth=8, min_samples_leaf=100, class_weight="balanced", random_state=RANDOM_STATE)),
            ("max_depth=14", DecisionTreeClassifier(max_depth=14, min_samples_leaf=100, class_weight="balanced", random_state=RANDOM_STATE)),
        ],
        "Random Forest": [
            ("max_depth=12", RandomForestClassifier(n_estimators=80, max_depth=12, min_samples_leaf=50, max_features="sqrt", class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE)),
            ("max_depth=18", RandomForestClassifier(n_estimators=80, max_depth=18, min_samples_leaf=50, max_features="sqrt", class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE)),
        ],
        "XGBoost": [
            ("max_depth=5", XGBClassifier(n_estimators=100, max_depth=5, learning_rate=0.08, min_child_weight=5, subsample=0.85, colsample_bytree=0.85, reg_lambda=2.0, scale_pos_weight=scale_pos_weight, tree_method="hist", eval_metric="aucpr", n_jobs=4, random_state=RANDOM_STATE, verbosity=0)),
            ("max_depth=8", XGBClassifier(n_estimators=100, max_depth=8, learning_rate=0.08, min_child_weight=5, subsample=0.85, colsample_bytree=0.85, reg_lambda=2.0, scale_pos_weight=scale_pos_weight, tree_method="hist", eval_metric="aucpr", n_jobs=4, random_state=RANDOM_STATE, verbosity=0)),
        ],
    }


def make_pipeline(estimator: Any) -> Pipeline:
    return Pipeline([("preprocess", make_preprocessor()), ("model", estimator)])


def json_safe(value: Any) -> Any:
    """Convert NumPy scalars and non-finite values to strict JSON types."""
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.generic):
        return json_safe(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def main() -> None:
    if not DATA_FILE.is_file():
        raise FileNotFoundError(f"PaySim data not found: {DATA_FILE}")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(
        DATA_FILE,
        usecols=[*FEATURE_COLUMNS, TARGET_COLUMN],
        dtype={"step": "int16", "type": "category", "isFraud": "int8"},
    )
    train_pool = frame.loc[frame["step"] <= TRAIN_END_STEP].copy()
    validation = frame.loc[
        (frame["step"] > TRAIN_END_STEP) & (frame["step"] <= VALIDATION_END_STEP)
    ].copy()
    test = frame.loc[frame["step"] > VALIDATION_END_STEP].copy()
    del frame

    # Keep training compute manageable while retaining the chronological train
    # period and its observed class ratio. The validation and test sets remain full.
    train_sample, _ = train_test_split(
        train_pool,
        train_size=TRAIN_SAMPLE_FRACTION,
        stratify=train_pool[TARGET_COLUMN],
        random_state=RANDOM_STATE,
    )
    y_train = train_sample[TARGET_COLUMN].to_numpy(dtype=np.int8)
    x_train = train_sample[FEATURE_COLUMNS]
    x_validation = validation[FEATURE_COLUMNS]
    y_validation = validation[TARGET_COLUMN].to_numpy(dtype=np.int8)
    x_test = test[FEATURE_COLUMNS]
    y_test = test[TARGET_COLUMN].to_numpy(dtype=np.int8)
    scale_pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    split_summary = {
        "method": "chronological by PaySim step; training subset sampled stratified within the training period",
        "train_step_range": [int(train_sample["step"].min()), TRAIN_END_STEP],
        "train_period_rows": int(len(train_pool)),
        "train_fit_sample_rows": int(len(train_sample)),
        "train_fit_fraud": int((y_train == 1).sum()),
        "validation_step_range": [TRAIN_END_STEP + 1, VALIDATION_END_STEP],
        "validation_rows": int(len(validation)),
        "validation_fraud": int((y_validation == 1).sum()),
        "test_step_range": [VALIDATION_END_STEP + 1, int(test["step"].max())],
        "test_rows": int(len(test)),
        "test_fraud": int((y_test == 1).sum()),
        "test_used_for_selection": False,
        "random_state": RANDOM_STATE,
    }

    candidates = candidate_models(scale_pos_weight)
    all_validation_results: list[dict[str, Any]] = []
    best_by_family: dict[str, tuple[float, str, Any]] = {}

    for family, variants in candidates.items():
        best_by_family[family] = (-1.0, "", None)
        for variant, estimator in variants:
            pipeline = make_pipeline(estimator)
            start = time.perf_counter()
            pipeline.fit(x_train, y_train)
            fit_seconds = time.perf_counter() - start
            start = time.perf_counter()
            validation_probabilities = pipeline.predict_proba(x_validation)[:, 1]
            predict_seconds = time.perf_counter() - start
            threshold = choose_f1_threshold(y_validation, validation_probabilities)
            metrics = measure(y_validation, validation_probabilities, threshold)
            result = {
                "model_family": family,
                "variant": variant,
                "training_rows": int(len(train_sample)),
                "training_seconds": fit_seconds,
                "validation_prediction_seconds": predict_seconds,
                "validation_prediction_ms_per_row": predict_seconds * 1000 / len(validation),
                "validation": metrics,
            }
            all_validation_results.append(result)
            print(
                f"{family} ({variant}): validation PR-AUC={metrics['pr_auc']:.6f}, "
                f"recall={metrics['recall']:.4f}, precision={metrics['precision']:.4f}, "
                f"fit={fit_seconds:.1f}s",
                flush=True,
            )
            if metrics["pr_auc"] > best_by_family[family][0]:
                best_by_family[family] = (metrics["pr_auc"], variant, estimator)

    # Selection is based only on validation PR-AUC. Test data has not been used.
    selected_family = max(best_by_family, key=lambda family: best_by_family[family][0])
    selected_variant = best_by_family[selected_family][1]
    selected_estimator = best_by_family[selected_family][2]

    # Refit the selected configuration on the complete chronological training
    # period, then derive its operating threshold from validation only.
    final_pipeline = make_pipeline(selected_estimator)
    y_full_train = train_pool[TARGET_COLUMN].to_numpy(dtype=np.int8)
    start = time.perf_counter()
    final_pipeline.fit(train_pool[FEATURE_COLUMNS], y_full_train)
    final_training_seconds = time.perf_counter() - start
    start = time.perf_counter()
    train_probabilities = final_pipeline.predict_proba(train_pool[FEATURE_COLUMNS])[:, 1]
    train_predict_seconds = time.perf_counter() - start
    start = time.perf_counter()
    final_validation_probabilities = final_pipeline.predict_proba(x_validation)[:, 1]
    validation_predict_seconds = time.perf_counter() - start
    f1_threshold = choose_f1_threshold(y_validation, final_validation_probabilities)
    final_threshold = choose_recall_threshold(
        y_validation, final_validation_probabilities, TARGET_VALIDATION_RECALL
    )
    final_validation_metrics = measure(y_validation, final_validation_probabilities, final_threshold)
    validation_f1_metrics = measure(y_validation, final_validation_probabilities, f1_threshold)
    final_train_metrics = measure(y_full_train, train_probabilities, final_threshold)

    # First and only use of the final test split.
    start = time.perf_counter()
    test_probabilities = final_pipeline.predict_proba(x_test)[:, 1]
    test_predict_seconds = time.perf_counter() - start
    final_test_metrics = measure(y_test, test_probabilities, final_threshold)
    test_f1_metrics = measure(y_test, test_probabilities, f1_threshold)
    final_test_metrics["prediction_seconds"] = test_predict_seconds
    final_test_metrics["prediction_ms_per_row"] = test_predict_seconds * 1000 / len(test)

    model_path = MODEL_DIR / "upi_shield_fraud_model.joblib"
    joblib.dump(final_pipeline, model_path, compress=3)
    metadata = {
        "model_name": selected_family,
        "variant": selected_variant,
        "version": "1.0.0",
        "dataset": DATA_FILE.name,
        "dataset_sha256": json.loads((REPORT_DIR / "paysim_eda_summary.json").read_text(encoding="utf-8"))["sha256"],
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "excluded_columns": ["nameOrig", "nameDest", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest", "isFraud", "isFlaggedFraud"],
        "risk_score_definition": "100 times the model's fraud score; not a guaranteed real-world fraud probability",
        "validation_threshold": final_threshold,
        "threshold_strategy": "highest precision validation threshold with recall at least 0.80",
        "target_validation_recall": TARGET_VALIDATION_RECALL,
        "validation_f1_threshold": f1_threshold,
        "validation_f1_metrics": validation_f1_metrics,
        "test_f1_threshold_metrics": test_f1_metrics,
        "split": split_summary,
        "candidate_validation_results": all_validation_results,
        "final_training_seconds": final_training_seconds,
        "final_train_metrics": final_train_metrics,
        "final_train_prediction_seconds": train_predict_seconds,
        "final_validation_prediction_seconds": validation_predict_seconds,
        "final_validation_metrics": final_validation_metrics,
        "final_test_metrics": final_test_metrics,
        "training_parameters": final_pipeline.named_steps["model"].get_params(),
    }
    metadata_path = MODEL_DIR / "upi_shield_fraud_model_metadata.json"
    metadata_path.write_text(
        json.dumps(json_safe(metadata), indent=2, allow_nan=False, default=str) + "\n",
        encoding="utf-8",
    )
    (MODEL_DIR / "feature_names.json").write_text(
        json.dumps(final_pipeline.named_steps["preprocess"].get_feature_names_out().tolist(), indent=2) + "\n",
        encoding="utf-8",
    )

    matrix = np.asarray(final_test_metrics["confusion_matrix_labels_0_1"])
    fig, ax = plt.subplots(figsize=(6, 5))
    image = ax.imshow(matrix, cmap="Blues")
    ax.set(xticks=[0, 1], yticks=[0, 1], xlabel="Predicted", ylabel="Actual", title="Final model confusion matrix (held-out test)")
    ax.set_xticklabels(["Legitimate", "Fraud"])
    ax.set_yticklabels(["Legitimate", "Fraud"])
    for row in range(2):
        for column in range(2):
            ax.text(column, row, f"{matrix[row, column]:,}", ha="center", va="center")
    fig.colorbar(image, ax=ax)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "model_confusion_matrix.png", dpi=160)
    plt.close(fig)

    report = [
        "# Model Evaluation Report",
        "",
        "All values below are measured from this project run. The held-out test set was not used for model selection or threshold tuning.",
        "",
        "## Data and split",
        "",
        f"- Split: {split_summary['method']}.",
        f"- Train-period records: {len(train_pool):,}; sampled fit records for candidate tuning: {len(train_sample):,}.",
        f"- Validation: {len(validation):,} records, {split_summary['validation_fraud']:,} fraud labels.",
        f"- Held-out test: {len(test):,} records, {split_summary['test_fraud']:,} fraud labels.",
        "- No random k-fold cross-validation was used because chronological splits better expose future-period drift and reduce temporal leakage risk.",
        "- Important distribution shift: chronological fraud rate rises across the periods; see the dataset report. Results should be read as a future-period stress test on one synthetic month.",
        "",
        "## Candidate validation results",
        "",
        "| Model | Variant | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | Threshold | Fit seconds | Prediction ms/row |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in all_validation_results:
        metrics = result["validation"]
        report.append(
            f"| {result['model_family']} | {result['variant']} | {metrics['accuracy']:.6f} | "
            f"{metrics['precision']:.6f} | {metrics['recall']:.6f} | {metrics['f1']:.6f} | "
            f"{metrics['pr_auc']:.6f} | {metrics['roc_auc']:.6f} | {metrics['threshold']:.6g} | "
            f"{result['training_seconds']:.2f} | {result['validation_prediction_ms_per_row']:.6f} |"
        )
    report += [
        "",
        f"Selected from validation by PR-AUC: **{selected_family} ({selected_variant})**.",
        "",
        "## Final refit and held-out test",
        "",
        f"- Final model training seconds (full train period): {final_training_seconds:.2f}",
        f"- High-sensitivity threshold selected on validation for recall >= {TARGET_VALIDATION_RECALL:.0%}: {final_threshold:.8g}",
        f"- Training-period PR-AUC/recall at this threshold: {final_train_metrics['pr_auc']:.6f} / {final_train_metrics['recall']:.6f}",
        f"- Validation PR-AUC/recall at this threshold: {final_validation_metrics['pr_auc']:.6f} / {final_validation_metrics['recall']:.6f}",
        f"- Accuracy: {final_test_metrics['accuracy']:.6f}",
        f"- Precision: {final_test_metrics['precision']:.6f}",
        f"- Recall: {final_test_metrics['recall']:.6f}",
        f"- F1: {final_test_metrics['f1']:.6f}",
        f"- PR-AUC: {final_test_metrics['pr_auc']:.6f}",
        f"- ROC-AUC: {final_test_metrics['roc_auc']:.6f}",
        f"- Test prediction latency: {final_test_metrics['prediction_ms_per_row']:.6f} ms/row for one batch of {len(test):,} rows",
        f"- Confusion matrix (actual rows [legitimate, fraud], predicted columns [legitimate, fraud]): `{final_test_metrics['confusion_matrix_labels_0_1']}`",
        "- Confusion matrix figure: `model_confusion_matrix.png`.",
        "",
        "## Threshold trade-off",
        "",
        f"- F1-maximizing threshold {f1_threshold:.8g}: validation precision {validation_f1_metrics['precision']:.4f}, recall {validation_f1_metrics['recall']:.4f}; test precision {test_f1_metrics['precision']:.4f}, recall {test_f1_metrics['recall']:.4f}.",
        f"- High-sensitivity threshold {final_threshold:.8g}: validation precision {final_validation_metrics['precision']:.4f}, recall {final_validation_metrics['recall']:.4f}; test precision {final_test_metrics['precision']:.4f}, recall {final_test_metrics['recall']:.4f}.",
        f"- At the high-sensitivity operating point, the test confusion matrix is `{final_test_metrics['confusion_matrix_labels_0_1']}`. It catches more fraud labels but generates many false alerts and is not production-ready.",
        "",
        "## Limitations",
        "",
        "PaySim is synthetic mobile-money data, not UPI data. The chronological split has a strong class-rate shift, so one synthetic month cannot establish real-world deployment performance. The amount quantiles and outlier summaries are sample-based. The candidate tuning sample is a stratified 20% subset of the training period; the selected model is refit on the full training period. The risk score is model output and is not a guaranteed real-world fraud probability.",
        "",
        f"Model artifact: `ml_model/models/{model_path.name}`.",
        f"Metadata and full classification reports: `ml_model/models/{metadata_path.name}`.",
    ]
    (REPORT_DIR / "model_evaluation_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Selected {selected_family} ({selected_variant}); test PR-AUC={final_test_metrics['pr_auc']:.6f}")


if __name__ == "__main__":
    main()
