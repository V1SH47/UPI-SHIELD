# Model Evaluation Report

Measured results and model comparison are in [`reports/model_evaluation_report.md`](reports/model_evaluation_report.md). The selected XGBoost model artifact and complete metadata are in `ml_model/models/`.

Selection used validation PR-AUC only; the held-out temporal test period was not used for model selection or threshold tuning. The chosen high-sensitivity threshold targets at least 80% validation recall, producing 80.2% test recall and 6.6% precision with 14,225 false positives. The model has a poor false-alert trade-off and is not suitable for real-world use. This result is for a synthetic mobile-money dataset, not UPI.
