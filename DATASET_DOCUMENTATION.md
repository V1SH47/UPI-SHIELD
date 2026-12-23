# Dataset Documentation

## Source and license

The selected source is Edgar Lopez-Rojas's [PaySim dataset on Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1). The Kaggle page describes synthetic mobile-money transactions generated from aggregated private transaction logs. The original [PaySim EMSS 2016 paper](https://www.msc-les.org/proceedings/emss/2016/EMSS2016_249.pdf) describes the simulator and its research purpose. Kaggle lists the dataset as **CC BY-SA 4.0**; see the full [license terms](https://creativecommons.org/licenses/by-sa/4.0/).

PaySim is a **synthetic mobile-money proxy**. It is not UPI data and does not establish accuracy on UPI or Indian banking transactions. Dataset attribution and license notes are in `dataset/raw/README.md`.

## Downloaded file verification

- Kaggle dataset reference: `ealaxi/paysim1`
- Archive: `dataset/raw/paysim1.zip` (excluded from Git)
- Archive byte length: 186,385,561
- Archive SHA-256: `F7EEF9FFAD5CFA64A034143A5C9B30491D189420B273D5AD5723CA40B596613D`
- ZIP CRC check: passed
- CSV: `PS_20174392719_1491204439457_log.csv` (excluded from Git)
- CSV byte length: 493,534,783
- CSV SHA-256: `16910f90577b0d981bf8ff289714510bb89bc71bff7d3f220f024e287e4eea6b`

## Local validation results

The streaming inspection is reproducible with `.venv/Scripts/python.exe ml_model/eda.py`.

- Rows: 6,362,620; columns: 11.
- Observed step range: 1–743 (the dataset description discusses 744 simulated hourly steps).
- Column types: `step`, `isFraud`, and `isFlaggedFraud` inferred as integers; `amount` and balance fields as floating point; `type`, `nameOrig`, and `nameDest` as text.
- Missing values: 0 in all columns.
- Invalid labels: 0; invalid/negative amounts: 0; invalid steps outside 1–744: 0.
- Duplicate rows: 0 detected by pandas 64-bit row fingerprint (negligible but non-zero collision possibility).
- Fraud labels: 8,213 / 6,362,620 (0.129082%); legitimate: 6,354,407.
- Existing `isFlaggedFraud` labels: 16 positives.
- Fraud labels occur on `CASH_OUT` (4,116) and `TRANSFER` (4,097); other types have none in this file.
- Amount range: 0 to 92,445,516.64 in unspecified local currency; mean 179,861.9035 and standard deviation 603,858.1840.
- Sample-based Tukey upper outlier bound: 501,604.1025; about 5.3275% of a deterministic 160,000-row amount sample is above this bound. Outliers are retained; the long-tailed distribution is documented.

See `reports/paysim_eda_report.md`, `reports/paysim_eda_summary.json`, and the generated figures for distributions, type-level fraud rates, time drift, and numeric correlations.

## Modeling decisions

- Candidate predictors: `step`, `type`, and `amount` only.
- `isFraud` is the target and never an input.
- `isFlaggedFraud` is an existing rule indicator and is excluded to avoid target leakage.
- Kaggle explicitly warns not to use `oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, or `newbalanceDest` because simulator fraud transactions are cancelled; these are excluded.
- `nameOrig` and `nameDest` are high-cardinality identifiers and are excluded.
- No device, location, UPI, or customer-behavior features are fabricated.
- `amount` is log-transformed and standardized; `step` is standardized; `type` is one-hot encoded inside a shared saved preprocessing/model pipeline.
- Split by time step: train 1–520, validation 521–632, test 633–743. The training period has 6,082,007 rows; validation 191,155; test 89,458.
- Fraud prevalence rises from 0.095051% in train to 0.621485% in validation and 1.390597% in test. This distribution shift is a major limitation and is retained in the evaluation rather than hidden by random splitting.
- Candidate tuning uses a deterministic, stratified 20% sample of training-period rows; selected configuration is refit on the complete training period.

No model metrics should be generalized beyond this synthetic dataset and split.
