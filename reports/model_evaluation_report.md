# Model Evaluation Report

All values below are measured from this project run. The held-out test set was not used for model selection or threshold tuning.

## Data and split

- Split: chronological by PaySim step; training subset sampled stratified within the training period.
- Train-period records: 6,082,007; sampled fit records for candidate tuning: 1,216,401.
- Validation: 191,155 records, 1,188 fraud labels.
- Held-out test: 89,458 records, 1,244 fraud labels.
- No random k-fold cross-validation was used because chronological splits better expose future-period drift and reduce temporal leakage risk.
- Important distribution shift: chronological fraud rate rises across the periods; see the dataset report. Results should be read as a future-period stress test on one synthetic month.

## Candidate validation results

| Model | Variant | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | Threshold | Fit seconds | Prediction ms/row |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | C=0.1 | 0.990406 | 0.121780 | 0.087542 | 0.101861 | 0.053820 | 0.895005 | 0.947001 | 2.43 | 0.000302 |
| Logistic Regression | C=1.0 | 0.990390 | 0.121354 | 0.087542 | 0.101711 | 0.053805 | 0.895005 | 0.946971 | 1.98 | 0.000297 |
| Decision Tree | max_depth=8 | 0.994648 | 1.000000 | 0.138889 | 0.243902 | 0.190316 | 0.829898 | 0.999409 | 3.60 | 0.000269 |
| Decision Tree | max_depth=14 | 0.994648 | 1.000000 | 0.138889 | 0.243902 | 0.190316 | 0.829898 | 0.999409 | 4.62 | 0.000302 |
| Random Forest | max_depth=12 | 0.994617 | 0.757282 | 0.196970 | 0.312625 | 0.246329 | 0.913185 | 0.856725 | 29.83 | 0.001195 |
| Random Forest | max_depth=18 | 0.980257 | 0.111712 | 0.313131 | 0.164675 | 0.076247 | 0.907450 | 0.826538 | 32.37 | 0.001172 |
| XGBoost | max_depth=5 | 0.994826 | 0.938326 | 0.179293 | 0.301060 | 0.254542 | 0.912129 | 0.990314 | 6.89 | 0.000839 |
| XGBoost | max_depth=8 | 0.994706 | 0.803448 | 0.196128 | 0.315291 | 0.252993 | 0.895181 | 0.991952 | 7.95 | 0.001015 |

Selected from validation by PR-AUC: **XGBoost (max_depth=5)**.

## Final refit and held-out test

- Final model training seconds (full train period): 30.73
- High-sensitivity threshold selected on validation for recall >= 80%: 0.88176554
- Training-period PR-AUC/recall at this threshold: 0.235347 / 0.557170
- Validation PR-AUC/recall at this threshold: 0.264249 / 0.812290
- Accuracy: 0.838237
- Precision: 0.065559
- Recall: 0.802251
- F1: 0.121212
- PR-AUC: 0.334494
- ROC-AUC: 0.915060
- Test prediction latency: 0.000710 ms/row for one batch of 89,458 rows
- Confusion matrix (actual rows [legitimate, fraud], predicted columns [legitimate, fraud]): `[[73989, 14225], [246, 998]]`
- Confusion matrix figure: `model_confusion_matrix.png`.

## Threshold trade-off

- F1-maximizing threshold 0.98737758: validation precision 0.8493, recall 0.1944; test precision 0.9129, recall 0.1937.
- High-sensitivity threshold 0.88176554: validation precision 0.0324, recall 0.8123; test precision 0.0656, recall 0.8023.
- At the high-sensitivity operating point, the test confusion matrix is `[[73989, 14225], [246, 998]]`. It catches more fraud labels but generates many false alerts and is not production-ready.

## Limitations

PaySim is synthetic mobile-money data, not UPI data. The chronological split has a strong class-rate shift, so one synthetic month cannot establish real-world deployment performance. The amount quantiles and outlier summaries are sample-based. The candidate tuning sample is a stratified 20% subset of the training period; the selected model is refit on the full training period. The risk score is model output and is not a guaranteed real-world fraud probability.

Model artifact: `ml_model/models/upi_shield_fraud_model.joblib`.
Metadata and full classification reports: `ml_model/models/upi_shield_fraud_model_metadata.json`.
