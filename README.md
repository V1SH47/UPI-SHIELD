# UPI Shield

UPI Shield now has a public consumer safety checker for common UPI scam warning signs. It gives guidance from the answers selected by the visitor; it cannot verify a person, QR code, payment request, or transaction. The separate merchant-style transaction scoring area is still an academic prototype trained on synthetic PaySim mobile-money data. The app is not connected to UPI, NPCI, a bank, or a payment account and cannot block payments. Never enter a real UPI PIN, OTP, banking password, account number, or other financial credential.

PaySim is a research proxy, not UPI data. Its labels, synthetic behavior, time period, and feature set do not establish real-world UPI fraud performance.

## Features

- Account registration, login, logout, password hashing, CSRF protection, and role-based admin pages.
- Public `/safety/check` guidance that works without an account and does not save answers to the app database.
- Transaction analysis using a saved XGBoost model and the same fitted preprocessing pipeline used during training.
- Model-generated risk score, risk category, and per-feature TreeSHAP contributions.
- Per-user transaction history, type/status filters, CSV export, and access checks.
- Database-backed dashboard, analytics, alerts, model metrics, and admin views.
- Flask-Migrate schema revisions and a `/healthz` database check.
- SQLite for self-contained local development; MySQL is supported through `DATABASE_URL` but was not verified in this environment.

## Architecture

```mermaid
flowchart LR
    Browser[Browser: Flask templates, CSS, Chart.js] --> Routes[Flask routes and forms]
    Routes --> Auth[Flask-Login, CSRF, role checks]
    Routes --> ML[Saved preprocessing and XGBoost model]
    ML --> SHAP[TreeSHAP contributions]
    Routes --> DB[(SQLAlchemy database)]
    DB --> Analytics[Dashboard, history, alerts, admin]
```

## Machine learning

The training script compared Logistic Regression, Decision Tree, Random Forest, and XGBoost variants. Data was split chronologically by PaySim `step`: train 1–520, validation 521–632, and test 633–743. Candidate selection and threshold selection used validation data; the final test period was kept out of selection. PaySim balance fields, account IDs, and `isFlaggedFraud` were excluded to reduce leakage and avoid relying on simulator cancellation behavior. Inference accepts only the three model features: `step`, `type`, and `amount`.

XGBoost with maximum depth 5 was selected by validation PR-AUC (0.254542). At the validation-selected high-sensitivity threshold (0.88176554), held-out test results were:

| Metric | Test result |
|---|---:|
| Accuracy | 0.838237 |
| Precision | 0.065559 |
| Recall | 0.802251 |
| F1 | 0.121212 |
| PR-AUC | 0.334494 |
| ROC-AUC | 0.915060 |
| Confusion matrix (TN, FP, FN, TP) | 73,989; 14,225; 246; 998 |

The high-recall operating point creates many false alerts and is not suitable for production use. A separate F1-maximizing validation threshold had 91.29% test precision and 19.37% test recall. Scores are model outputs, not calibrated probabilities of real UPI fraud. See [the full evaluation report](reports/model_evaluation_report.md).

## Dataset and license

The source is the [PaySim dataset on Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1). The downloaded dataset reports the CC BY-SA 4.0 license. The raw 493 MB CSV is not committed; acquisition, attribution, feature definitions, data checks, and limitations are in [dataset/raw/README.md](dataset/raw/README.md) and [DATASET_DOCUMENTATION.md](DATASET_DOCUMENTATION.md). EDA outputs are in `reports/`.

## Database design

The schema contains `users`, `transactions`, `predictions`, `alerts`, `admin_logs`, and `model_versions`, with foreign keys, uniqueness and range checks, and query indexes. Transaction records are scoped to the signed-in user unless the account has the admin role. Migrations are in `migrations/`.

## Screenshots

The local Edge browser smoke run produced these screenshots:

![UPI Shield desktop dashboard](reports/screenshots/dashboard-desktop.png)

![UPI Shield mobile dashboard](reports/screenshots/dashboard-mobile.png)

## Requirements

- Python 3.12 (3.11 is expected to work with the declared dependency ranges but was not tested here).
- MySQL 8 if using the optional MySQL configuration. SQLite is the local default.
- Git is optional for running the app.

## Install and run locally

From the project directory in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a private `.env` file. For local SQLite, use:

```dotenv
FLASK_SECRET_KEY=replace-with-a-private-random-secret
DATABASE_URL=sqlite:///upi_shield.db
FLASK_DEBUG=1
```

Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and paste it into the private `.env` file. `.env` is ignored by Git. The app's default is also SQLite if `DATABASE_URL` is omitted.

Initialize or upgrade the schema and start the development server:

```powershell
flask --app app:create_app db upgrade
flask --app app:create_app sync-model
flask --app app:create_app run --debug
```

Open `http://127.0.0.1:5000/safety/check` to use the consumer checker without an account. Open `http://127.0.0.1:5000` to sign in or create an account for the separate PaySim research demo. To create an admin from a private terminal, run `flask --app app:create_app create-admin`; the command prompts for credentials and does not put the password in shell history. Do not expose the Flask development server to the public internet.

### Optional local MySQL

If local root access is unavailable, open PowerShell **as Administrator** in the project folder and run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\reset_local_mysql_root.ps1`. It asks for a new password twice without echoing it, applies the reset, removes the temporary SQL file, and restarts `MySQL80`. This helper targets the installed MySQL 8.0 paths documented for this machine.

Create a dedicated database and least-privilege application account in MySQL. Do not configure the app to connect as `root`. Put a SQLAlchemy URL in `.env`, for example:

```dotenv
DATABASE_URL=mysql+pymysql://upi_shield_app:URL_ENCODED_PASSWORD@127.0.0.1:3306/upi_shield
```

Percent-encode reserved characters in the URL password. Then run the same migration and model-sync commands above. The migrations were generated for MySQL and applied successfully to SQLite, but MySQL login and migration execution remain unverified because local root access is unavailable.

## Tests and project records

Run the automated suite with:

```powershell
python -m pytest -q
```

Latest result: **50 passed, 0 failed, 0 warnings**. Tests use temporary SQLite databases and cover model inference, PaySim type encoding, persistence, auth and password updates, history type/ID filters, validation, alert creation, user boundaries, admin access, CSRF, security headers, health checks, MySQL URL normalization, and public consumer safety guidance. An Edge check also passed the safety form at a 390 px mobile viewport. MySQL integration and other browser engines are not verified. See [TEST_REPORT.md](TEST_REPORT.md), [PROJECT_REQUIREMENTS_CHECKLIST.md](PROJECT_REQUIREMENTS_CHECKLIST.md), and [BUG_TRACKER.md](BUG_TRACKER.md).

To run the optional Edge smoke check, install development tools with `python -m pip install -r requirements-dev.txt`, start the app with an isolated SQLite database, then run `python qa/browser_smoke.py`. Set `UPI_SHIELD_BASE_URL` and `UPI_SHIELD_BROWSER_PATH` if the local address or Edge path differs.

## Production status

GitHub repository: [V1SH47/UPI-SHIELD](https://github.com/V1SH47/UPI-SHIELD) (private while the public-release license review is completed). The app has not been deployed; there is no public application URL or production database. Railway Free is the current recommended academic-demo candidate because it has MySQL and a usage cap; its sleep/availability limits are documented in [DEPLOYMENT.md](DEPLOYMENT.md). Live deployment needs Railway authorization and production database configuration.

The consumer guidance page can run locally today. It is not a bank-connected fraud prevention service. See [the real-world product plan](docs/REAL_WORLD_PRODUCT_PLAN.md) for the consumer, merchant, and provider integration paths and their current limits.

## Limitations and future work

- PaySim is synthetic, not UPI data; the class rate changes sharply across the chronological split.
- Only three PaySim features are collected. No genuine device, location, account history, or UPI-specific signal is available.
- The high-sensitivity threshold yields 6.6% test precision. Lowering false alerts reduces recall substantially.
- The risk score is not calibrated for real transactions and does not trigger a payment block.
- MySQL operation, browser engines other than Edge, and public deployment remain unverified.
- `pip-audit` found one low Pillow advisory; the vulnerable image-processing path is not used by the app, and the patched Pillow release was not available from the configured package index at review time. See [TEST_REPORT.md](TEST_REPORT.md).
- Future work needs representative, legally shareable data; independently validated features; calibration; monitoring; and security review before any real-world use.

## Academic and safety disclaimer

This project demonstrates software and machine learning workflows for an academic project. It must not be used to make payment, account, or financial decisions. Do not enter real financial information.
