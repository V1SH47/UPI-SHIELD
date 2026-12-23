"""Stream through PaySim and write data-quality summaries and EDA figures."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "dataset" / "raw" / "PS_20174392719_1491204439457_log.csv"
REPORT_DIR = ROOT / "reports"
CHUNK_SIZE = 200_000
EXPECTED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]


def inspect_dataset() -> tuple[dict, Counter, Counter, Counter, Counter, np.ndarray]:
    if not DATA_FILE.is_file():
        raise FileNotFoundError(f"PaySim CSV not found: {DATA_FILE}")

    header = list(pd.read_csv(DATA_FILE, nrows=0).columns)
    if header != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected PaySim schema. Found: {header!r}")

    file_hash = hashlib.sha256()
    with DATA_FILE.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            file_hash.update(block)

    row_count = 0
    missing = Counter()
    unique_row_hashes: set[int] = set()
    duplicate_rows = 0
    fraud_counts = Counter()
    flagged_counts = Counter()
    type_counts = Counter()
    type_fraud_counts = Counter()
    step_counts = Counter()
    step_fraud_counts = Counter()
    amount_count = 0
    amount_sum = 0.0
    amount_sum_sq = 0.0
    amount_min = float("inf")
    amount_max = float("-inf")
    amount_sample: list[np.ndarray] = []
    invalid_amount_rows = 0
    invalid_label_rows = 0
    invalid_step_rows = 0
    data_types: dict[str, str] = {}
    correlation_columns = ["step", "amount", "isFraud", "isFlaggedFraud"]
    correlation_sum = np.zeros(len(correlation_columns), dtype=np.float64)
    correlation_cross = np.zeros((len(correlation_columns), len(correlation_columns)), dtype=np.float64)
    correlation_count = 0

    for frame in pd.read_csv(DATA_FILE, chunksize=CHUNK_SIZE, low_memory=False):
        row_count += len(frame)
        if not data_types:
            data_types = {column: str(dtype) for column, dtype in frame.dtypes.items()}
        missing.update(frame.isna().sum().to_dict())

        row_hashes = pd.util.hash_pandas_object(frame, index=False).to_numpy()
        for row_hash in row_hashes:
            key = int(row_hash)
            if key in unique_row_hashes:
                duplicate_rows += 1
            else:
                unique_row_hashes.add(key)

        fraud = pd.to_numeric(frame["isFraud"], errors="coerce")
        flagged = pd.to_numeric(frame["isFlaggedFraud"], errors="coerce")
        invalid_label_rows += int((~fraud.isin([0, 1]) | ~flagged.isin([0, 1])).sum())
        fraud_counts.update(fraud.value_counts(dropna=False).to_dict())
        flagged_counts.update(flagged.value_counts(dropna=False).to_dict())

        types = frame["type"].fillna("<MISSING>").astype(str)
        type_counts.update(types.value_counts().to_dict())
        type_fraud_counts.update(
            frame.loc[fraud.eq(1), "type"].fillna("<MISSING>").value_counts().to_dict()
        )

        steps = pd.to_numeric(frame["step"], errors="coerce")
        invalid_step_rows += int((steps.isna() | (steps < 1) | (steps > 744)).sum())
        step_counts.update(steps.dropna().astype(int).value_counts().to_dict())
        step_fraud_counts.update(
            steps.loc[fraud.eq(1)].dropna().astype(int).value_counts().to_dict()
        )

        amounts = pd.to_numeric(frame["amount"], errors="coerce")
        invalid_amount_rows += int((amounts.isna() | (amounts < 0)).sum())
        valid_amounts = amounts.dropna().to_numpy(dtype=np.float64)
        if valid_amounts.size:
            amount_count += int(valid_amounts.size)
            amount_sum += float(valid_amounts.sum(dtype=np.float64))
            amount_sum_sq += float(np.square(valid_amounts).sum(dtype=np.float64))
            amount_min = min(amount_min, float(valid_amounts.min()))
            amount_max = max(amount_max, float(valid_amounts.max()))
            sample_size = min(5_000, len(valid_amounts))
            amount_sample.append(
                pd.Series(valid_amounts).sample(n=sample_size, random_state=42).to_numpy()
            )

        correlation_frame = frame[correlation_columns].apply(pd.to_numeric, errors="coerce")
        correlation_values = correlation_frame.dropna().to_numpy(dtype=np.float64)
        if correlation_values.size:
            correlation_sum += correlation_values.sum(axis=0)
            correlation_cross += correlation_values.T @ correlation_values
            correlation_count += len(correlation_values)
        if row_count % 1_000_000 < CHUNK_SIZE:
            print(f"Inspected {row_count:,} rows", flush=True)

    class_total = sum(int(count) for count in fraud_counts.values())
    fraud_total = int(fraud_counts.get(1, 0))
    amount_mean = amount_sum / amount_count if amount_count else float("nan")
    amount_variance = max(0.0, amount_sum_sq / amount_count - amount_mean**2) if amount_count else float("nan")
    amount_std = float(np.sqrt(amount_variance)) if amount_count else float("nan")
    sampled_amounts = np.concatenate(amount_sample) if amount_sample else np.array([])
    sample_q1, sample_q3 = (
        np.quantile(sampled_amounts, [0.25, 0.75]) if sampled_amounts.size else (float("nan"), float("nan"))
    )
    sample_iqr = float(sample_q3 - sample_q1) if sampled_amounts.size else float("nan")
    sample_outlier_upper = float(sample_q3 + 1.5 * sample_iqr) if sampled_amounts.size else float("nan")
    sample_outlier_rate = (
        float(np.mean(sampled_amounts > sample_outlier_upper)) if sampled_amounts.size else None
    )
    covariance = correlation_cross - np.outer(correlation_sum, correlation_sum) / correlation_count
    variance = np.diag(covariance)
    denominator = np.sqrt(np.outer(variance, variance))
    correlation = np.divide(covariance, denominator, out=np.zeros_like(covariance), where=denominator != 0)

    summary = {
        "source_file": DATA_FILE.name,
        "file_bytes": DATA_FILE.stat().st_size,
        "sha256": file_hash.hexdigest(),
        "columns": header,
        "data_types": data_types,
        "rows": row_count,
        "missing_values": {column: int(missing.get(column, 0)) for column in header},
        "duplicate_rows_by_64_bit_pandas_fingerprint": duplicate_rows,
        "fraud_label_counts": {str(key): int(value) for key, value in fraud_counts.items()},
        "fraud_rate": fraud_total / class_total if class_total else None,
        "flagged_label_counts": {str(key): int(value) for key, value in flagged_counts.items()},
        "invalid_label_rows": invalid_label_rows,
        "invalid_amount_rows": invalid_amount_rows,
        "invalid_step_rows": invalid_step_rows,
        "transaction_type_counts": {key: int(value) for key, value in type_counts.items()},
        "fraud_counts_by_type": {key: int(value) for key, value in type_fraud_counts.items()},
        "step_min": min(step_counts) if step_counts else None,
        "step_max": max(step_counts) if step_counts else None,
        "amount": {
            "count": amount_count,
            "minimum": amount_min if amount_count else None,
            "maximum": amount_max if amount_count else None,
            "mean": amount_mean if amount_count else None,
            "standard_deviation": amount_std if amount_count else None,
            "sample_size_for_quantiles_and_plot": int(sampled_amounts.size),
            "sample_quantiles": {
                str(q): float(np.quantile(sampled_amounts, q))
                for q in (0.5, 0.9, 0.99, 0.999)
            }
            if sampled_amounts.size
            else {},
            "sample_iqr": sample_iqr if sampled_amounts.size else None,
            "sample_tukey_outlier_upper_bound": sample_outlier_upper if sampled_amounts.size else None,
            "sample_tukey_outlier_rate": sample_outlier_rate,
        },
        "numeric_correlation_columns": correlation_columns,
        "numeric_correlation_matrix": correlation.tolist(),
    }
    return summary, type_counts, type_fraud_counts, step_counts, step_fraud_counts, sampled_amounts, correlation


def write_outputs(result: tuple) -> None:
    summary, type_counts, type_fraud_counts, step_counts, step_fraud_counts, sampled_amounts, correlation = result
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "paysim_eda_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    types = list(type_counts)
    rates = [type_fraud_counts.get(kind, 0) / type_counts[kind] for kind in types]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(types, rates, color="#6d5dfc")
    ax.set(title="PaySim fraud label rate by transaction type", ylabel="Fraud label rate", xlabel="Transaction type")
    ax.ticklabel_format(axis="y", style="plain")
    for bar, rate in zip(bars, rates):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{rate:.3%}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "paysim_fraud_by_type.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(np.log10(sampled_amounts + 1), bins=60, color="#28a9ff", edgecolor="white")
    ax.set(title="PaySim transaction amount sample (log10(amount + 1))", xlabel="log10(amount + 1)", ylabel="Sampled transaction count")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "paysim_amount_distribution.png", dpi=160)
    plt.close(fig)

    steps = sorted(step_counts)
    fraud_rates = [step_fraud_counts.get(step, 0) / step_counts[step] for step in steps]
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(steps, fraud_rates, color="#ff6b88", linewidth=1)
    ax.set(title="PaySim fraud label rate by simulation step", xlabel="Simulation step (one hour)", ylabel="Fraud label rate")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "paysim_fraud_by_step.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 6))
    image = ax.imshow(correlation, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(summary["numeric_correlation_columns"])), summary["numeric_correlation_columns"], rotation=30, ha="right")
    ax.set_yticks(range(len(summary["numeric_correlation_columns"])), summary["numeric_correlation_columns"])
    for row in range(correlation.shape[0]):
        for column in range(correlation.shape[1]):
            ax.text(column, row, f"{correlation[row, column]:.2f}", ha="center", va="center", fontsize=8)
    ax.set_title("Pearson correlation of selected numeric fields")
    fig.colorbar(image, ax=ax, label="Pearson correlation")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "paysim_numeric_correlation.png", dpi=160)
    plt.close(fig)

    report_lines = [
        "# PaySim Dataset Inspection and EDA",
        "",
        f"Source file: `{summary['source_file']}`",
        f"SHA-256: `{summary['sha256']}`",
        f"Rows: {summary['rows']:,}",
        f"Columns: {len(summary['columns'])}",
        f"Fraud label rate: {summary['fraud_rate']:.6%}",
        f"Duplicate rows by 64-bit pandas row fingerprint: {summary['duplicate_rows_by_64_bit_pandas_fingerprint']:,}",
        f"Invalid label rows: {summary['invalid_label_rows']:,}",
        f"Invalid amount rows: {summary['invalid_amount_rows']:,}",
        f"Invalid step rows: {summary['invalid_step_rows']:,}",
        "",
        "## Columns",
        "",
        "`" + "`, `".join(summary["columns"]) + "`",
        "",
        "## Missing values",
        "",
        "| Column | Missing |",
        "|---|---:|",
    ]
    report_lines.extend(f"| `{column}` | {count:,} |" for column, count in summary["missing_values"].items())
    report_lines += ["", "## Fraud labels by transaction type", "", "| Type | Transactions | Fraud labels | Fraud label rate |", "|---|---:|---:|---:|"]
    report_lines.extend(
        f"| {kind} | {count:,} | {type_fraud_counts.get(kind, 0):,} | {type_fraud_counts.get(kind, 0) / count:.6%} |"
        for kind, count in type_counts.items()
    )
    report_lines += [
        "",
        "## Numeric summary",
        "",
        f"- Step range: {summary['step_min']} to {summary['step_max']}",
        f"- Amount min/max/mean/std: {summary['amount']['minimum']}, {summary['amount']['maximum']}, {summary['amount']['mean']:.4f}, {summary['amount']['standard_deviation']:.4f}",
        f"- Amount sample quantiles: `{json.dumps(summary['amount']['sample_quantiles'])}`",
        f"- Amount sample IQR: {summary['amount']['sample_iqr']:.4f}",
        f"- Sample Tukey upper outlier bound: {summary['amount']['sample_tukey_outlier_upper_bound']:.4f}",
        f"- Amount sample above that bound: {summary['amount']['sample_tukey_outlier_rate']:.4%}",
        "",
        "## Numeric correlations",
        "",
        "Pearson correlation is descriptive only. It does not establish causal effects or model quality.",
        "",
        "| Feature | " + " | ".join(summary["numeric_correlation_columns"]) + " |",
        "|---|" + "---:|" * len(summary["numeric_correlation_columns"]),
    ]
    report_lines.extend(
        "| " + feature + " | " + " | ".join(f"{value:.6f}" for value in row) + " |"
        for feature, row in zip(summary["numeric_correlation_columns"], correlation)
    )
    report_lines += [
        "",
        "## Figures",
        "",
        "- `paysim_fraud_by_type.png`",
        "- `paysim_amount_distribution.png` (deterministic sample, log scale)",
        "- `paysim_fraud_by_step.png`",
        "- `paysim_numeric_correlation.png`",
        "",
        "## Modeling cautions",
        "",
        "The Kaggle dataset page says simulated fraudulent transactions are cancelled and warns against using `oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, and `newbalanceDest` for fraud detection. These fields are excluded from candidate predictors. `isFraud` is the label and `isFlaggedFraud` is an existing rule indicator, so neither is a predictor. `nameOrig` and `nameDest` are high-cardinality identifiers and are excluded from the initial predictor set. PaySim remains a synthetic mobile-money proxy, not UPI data.",
        "",
        "The duplicate check uses pandas 64-bit row fingerprints, so the reported result is a hash-based duplicate estimate with negligible but non-zero collision risk.",
        "",
        "No model was trained by this inspection script.",
    ]
    (REPORT_DIR / "paysim_eda_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_outputs(inspect_dataset())
