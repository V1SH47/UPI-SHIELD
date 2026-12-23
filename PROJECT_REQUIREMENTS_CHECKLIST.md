# Project Requirements Checklist

Statuses: NOT STARTED, IN PROGRESS, IMPLEMENTED, TESTED, VERIFIED, BLOCKED. `VERIFIED` requires evidence from an executed check. MySQL, visual browser review, publication, and deployment are not inferred from code being present.

| ID | Requirement | Status | Related files | Evidence / pending issue |
|---|---|---|---|---|
| ENV-01 | Python 3.11/3.12, launcher, pip, and development dependencies | VERIFIED | `requirements.txt`, `.venv/` | Python 3.12.10; `pip check` and imports pass. Python 3.11 not tested. |
| ENV-02 | MySQL available and credentials configured privately | BLOCKED | `.env.example`, `config.py`, `scripts/reset_local_mysql_root.ps1` | MySQL 8.0.44 is running; root login attempt returned error 1045. Reset helper requires Administrator PowerShell. No app database/user or MySQL migration test. |
| ENV-03 | VS Code and Git development tools | VERIFIED | `.git/` | VS Code and Git detected; Git CLI works by full path. GitHub auth not available. |
| ENV-04 | Modular application and project tracking | VERIFIED | `app.py`, `routes/`, `services/`, this checklist | Scaffold, app factory, and tracking files exist. |
| DATA-01 | Use PaySim only as a synthetic mobile-money proxy | VERIFIED | `dataset/raw/README.md`, `README.md` | Dataset and app clearly describe PaySim as synthetic and not UPI. |
| DATA-02 | Verify source, license, attribution, and limitations | VERIFIED | `DATASET_DOCUMENTATION.md`, `dataset/raw/README.md` | Source/license/limitations documented; full publication license review still required. |
| DATA-03 | Validate schema, labels, missingness, duplicates, imbalance | VERIFIED | `ml_model/eda.py`, `reports/paysim_eda_summary.json` | 6,362,620 rows inspected; zero missing/invalid values; duplicate check uses documented 64-bit fingerprint. |
| DATA-04 | Generate EDA distributions, correlations, outliers, and figures | VERIFIED | `reports/paysim_eda_report.md`, `reports/paysim_*.png` | Outputs generated from actual dataset; amount summary is sampled and noted. |
| DATA-05 | Document preprocessing and prevent leakage | VERIFIED | `ml_model/preprocessing.py`, `ml_model/train_model.py` | Shared fitted pipeline; IDs, label, simulator flag, and cancellation-related balances excluded. |
| ML-01 | Compare four required model families | VERIFIED | `ml_model/train_model.py`, `reports/model_evaluation_report.md` | Logistic Regression, Decision Tree, Random Forest, and XGBoost candidates compared on one chronological split. |
| ML-02 | Tune on validation and reserve test data | VERIFIED | `ml_model/train_model.py`, model metadata | Candidate and threshold selection use validation; metadata records test was not used for selection. |
| ML-03 | Record required classification metrics and confusion matrix | VERIFIED | `reports/model_evaluation_report.md`, metadata | Accuracy, precision, recall, F1, PR-AUC, ROC-AUC, and confusion matrix recorded. |
| ML-04 | Record parameters, training/prediction time, and errors | VERIFIED | `reports/model_evaluation_report.md`, metadata | Candidate timing, final metrics, false positives, and false negatives recorded. |
| ML-05 | Save model, preprocessing, schema, and metadata with Joblib | VERIFIED | `ml_model/models/` | Model loads and serialization round trip passes tests. |
| ML-06 | Derive risk score from model output and disclose estimate | TESTED | `ml_model/predict.py`, result templates | Risk score derives from model output and disclaimer is shown. It is not calibrated to UPI. |
| ML-07 | Show explanations from model behavior | TESTED | `ml_model/explain.py`, `templates/transaction_result.html` | TreeSHAP log-odds contributions are generated and inference output is tested. |
| AUTH-01 | Registration, login/logout, hashing, and session handling | TESTED | `routes/auth.py`, `database/models.py` | Integration tests cover hashing, duplicate registration, login, logout, and protected route redirect. |
| AUTH-02 | Role-based admin access | TESTED | `routes/admin.py`, tests | User denied admin access; admin route rendering tested. |
| WEB-01 | Flask backend, input validation, CSRF, and error handling | TESTED | `app.py`, `forms.py`, `routes/` | 50-test suite covers invalid inputs, missing CSRF, health check, and security headers. |
| WEB-02 | Transaction form exposes only supported model inputs | TESTED | `forms.py`, `templates/transaction.html` | Step, PaySim type, and amount only; all five categories match fitted encoder. |
| WEB-03 | Persist and display prediction, score, and real explanation | TESTED | `routes/transactions.py`, result template | Integration test persists transaction, prediction, and alert; model tests verify explanations. |
| WEB-04 | Fintech UI and required pages | TESTED | `templates/`, `static/`, `reports/screenshots/` | Edge smoke run loaded pages, Chart.js, desktop UI, and 390 px mobile navigation; wider browser/accessibility review remains. |
| WEB-05 | Consumer safety guidance without payment credentials | VERIFIED | `routes/safety.py`, `services/safety_advisor.py`, `templates/safety_check.html` | Public route and warning flow tested; answers are not saved to the app database. Browser check passed at 390 px. |
| INTEGRATION-01 | Live bank/UPI screening connection | BLOCKED | `docs/REAL_WORLD_PRODUCT_PLAN.md` | No sponsor/PSP/acquirer partner or approved sandbox/API credentials are available. No live endpoint is implemented. |
| DB-01 | SQLAlchemy schema, keys, relationships, constraints, indexes, MySQL | IN PROGRESS | `database/models.py`, `migrations/` | SQLite migration and persistence pass. MySQL connection/migration remains blocked and untested. |
| DB-02 | Store users, transactions, predictions, alerts, logs, model versions | TESTED | `database/models.py`, `services/model_registry.py` | Schema and transaction/prediction/alert persistence tested on SQLite. |
| DASH-01 | Database-backed dashboard statistics and recent records | TESTED | `services/analytics_service.py`, dashboard route | Integration test checks persisted record changes dashboard. |
| DASH-02 | Analytics charts and model metrics | TESTED | `routes/analytics.py`, `templates/analytics.html`, Chart.js | Data routes render with DB-backed aggregates. Chart drawing not visually verified. |
| TX-01 | Search/filter transaction history | TESTED | `routes/transactions.py`, `templates/history.html`, tests | Automated tests verify type and transaction ID filters work independently when other filters are omitted. |
| ALERT-01 | Persist and display suspicious/high-risk alerts | TESTED | `services/alert_service.py`, alert route | Alert creation, listing route, and read-state persistence covered. |
| ADMIN-01 | Admin views for users, activity, transactions, analytics, and model | IN PROGRESS | `routes/admin.py`, admin templates | Admin dashboard/users/logs and role check tested. Some requested admin analytics/model visibility lives on separate protected pages; full admin workflow review remains. |
| REPORT-01 | CSV export enforces ownership | TESTED | `routes/transactions.py`, tests | Export tested for owner-scoped records; cross-user record excluded. |
| SEC-01 | Never request real UPI PINs, OTPs, or financial credentials | VERIFIED | `README.md`, transaction forms | No such fields exist; disclaimers explain prototype scope. |
| SEC-02 | CSRF, injection-safe DB access, validation, and secret handling | TESTED | `app.py`, `forms.py`, `routes/`, `.gitignore` | Missing CSRF rejected, ORM/query scoping used, validation tested, and `.env` ignored. A common-token pattern scan found only docs placeholders and test fixtures; full pre-publish review remains. |
| SEC-03 | Session security, admin authorization, and user boundaries | TESTED | `app.py`, `routes/`, tests | Security headers, admin role, cross-user transaction/history/export boundaries tested. |
| TEST-01 | ML unit, edge-case, inference, and serialization tests | VERIFIED | `tests/test_ml_pipeline.py` | Automated tests pass for inference, schema, extremes, PaySim categories, and serialization. |
| TEST-02 | Route/database/auth/integration tests | VERIFIED | `tests/test_web_application.py` | Latest full suite: 50 passed, 0 failed. Uses temporary SQLite. |
| TEST-03 | Browser workflows and responsive behavior | TESTED | `qa/browser_smoke.py`, `reports/screenshots/` | Edge smoke workflow passed at 1440 px and 390 px, including charts and mobile navigation; other engines/viewports not checked. |
| TEST-04 | Honest security/regression records | VERIFIED | `TEST_REPORT.md`, `BUG_TRACKER.md` | Current evidence and unresolved items documented. |
| DOC-01 | Setup, architecture, data, model, testing, and deployment documentation | VERIFIED | `README.md`, `DATASET_DOCUMENTATION.md`, `docs/REAL_WORLD_PRODUCT_PLAN.md`, reports, `DEPLOYMENT.md` | Local setup, consumer checker, partner requirements, and limitations documented. |
| DOC-02 | Maintain status, requirements, test, bug, model, and change records | VERIFIED | Project tracking Markdown files | Tracking files updated with evidence and blockers. |
| GIT-01 | Exclude secrets, venv, caches, and private/raw dataset | IN PROGRESS | `.gitignore`, dataset documentation | `.env`, venv, caches, and raw data are ignored. A common-token scan found only placeholders/test fixtures; complete secret and model/data license review is required before push. |
| GIT-02 | Prepare/publish GitHub repository without overwriting history | VERIFIED | `.git/`, `README.md`, `DEPLOYMENT.md` | Verified no same-named repository existed, created a private repository, and pushed the source to `main`. Public release remains pending the model/data license review. |
| DEPLOY-01 | Production WSGI/config, logs, health check, and migrations | IN PROGRESS | `app.py`, `config.py`, `DEPLOYMENT.md` | Health and migrations exist; production configuration/WSGI workflow documented, not deployed. |
| DEPLOY-02 | Deploy and test live app without unapproved paid service | BLOCKED | `DEPLOYMENT.md` | Railway Free is recommended for a demo; user account and production DB setup are still needed. No paid service used. |
| FINAL-01 | Acceptance audit covers all project requirements | IN PROGRESS | This checklist, test report | Local SQLite path is tested. MySQL, browser, GitHub, and deployment remain open. |
