# PaySim Dataset Inspection and EDA

Source file: `PS_20174392719_1491204439457_log.csv`
SHA-256: `16910f90577b0d981bf8ff289714510bb89bc71bff7d3f220f024e287e4eea6b`
Rows: 6,362,620
Columns: 11
Fraud label rate: 0.129082%
Duplicate rows by 64-bit pandas row fingerprint: 0
Invalid label rows: 0
Invalid amount rows: 0
Invalid step rows: 0

## Columns

`step`, `type`, `amount`, `nameOrig`, `oldbalanceOrg`, `newbalanceOrig`, `nameDest`, `oldbalanceDest`, `newbalanceDest`, `isFraud`, `isFlaggedFraud`

## Missing values

| Column | Missing |
|---|---:|
| `step` | 0 |
| `type` | 0 |
| `amount` | 0 |
| `nameOrig` | 0 |
| `oldbalanceOrg` | 0 |
| `newbalanceOrig` | 0 |
| `nameDest` | 0 |
| `oldbalanceDest` | 0 |
| `newbalanceDest` | 0 |
| `isFraud` | 0 |
| `isFlaggedFraud` | 0 |

## Fraud labels by transaction type

| Type | Transactions | Fraud labels | Fraud label rate |
|---|---:|---:|---:|
| PAYMENT | 2,151,495 | 0 | 0.000000% |
| CASH_OUT | 2,237,500 | 4,116 | 0.183955% |
| CASH_IN | 1,399,284 | 0 | 0.000000% |
| TRANSFER | 532,909 | 4,097 | 0.768799% |
| DEBIT | 41,432 | 0 | 0.000000% |

## Numeric summary

- Step range: 1 to 743
- Amount min/max/mean/std: 0.0, 92445516.64, 179861.9035, 603858.1840
- Amount sample quantiles: `{"0.5": 74456.48, "0.9": 364981.06600000017, "0.99": 1623118.6671000016, "0.999": 9241227.814259894}`
- Amount sample IQR: 195268.4300
- Sample Tukey upper outlier bound: 501604.1025
- Amount sample above that bound: 5.3275%

## Numeric correlations

Pearson correlation is descriptive only. It does not establish causal effects or model quality.

| Feature | step | amount | isFraud | isFlaggedFraud |
|---|---:|---:|---:|---:|
| step | 1.000000 | 0.022373 | 0.031578 | 0.003277 |
| amount | 0.022373 | 1.000000 | 0.076688 | 0.012295 |
| isFraud | 0.031578 | 0.076688 | 1.000000 | 0.044109 |
| isFlaggedFraud | 0.003277 | 0.012295 | 0.044109 | 1.000000 |

## Figures

- `paysim_fraud_by_type.png`
- `paysim_amount_distribution.png` (deterministic sample, log scale)
- `paysim_fraud_by_step.png`
- `paysim_numeric_correlation.png`

## Modeling cautions

The Kaggle dataset page says simulated fraudulent transactions are cancelled and warns against using `oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, and `newbalanceDest` for fraud detection. These fields are excluded from candidate predictors. `isFraud` is the label and `isFlaggedFraud` is an existing rule indicator, so neither is a predictor. `nameOrig` and `nameDest` are high-cardinality identifiers and are excluded from the initial predictor set. PaySim remains a synthetic mobile-money proxy, not UPI data.

The duplicate check uses pandas 64-bit row fingerprints, so the reported result is a hash-based duplicate estimate with negligible but non-zero collision risk.

No model was trained by this inspection script.
