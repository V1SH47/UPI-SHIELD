# Project Status

## Current phase

Phase 8 — integrated local app, regression/security checks, private GitHub publication, and delivery preparation. No public release or live deployment has happened.

## Completed

- Installed Python 3.12, Git, project dependencies, and pytest.
- Downloaded and verified PaySim, recorded hashes, inspected all 6,362,620 rows, and generated documented EDA reports and figures. Raw data remains excluded from Git.
- Compared Logistic Regression, Decision Tree, Random Forest, and XGBoost variants on chronological periods, selected XGBoost by validation PR-AUC, held out the test period, and saved model, preprocessing, metadata, metrics, and actual TreeSHAP contributions.
- Implemented Flask app factory, authentication, password hashing, CSRF, SQLAlchemy models, migrations, role-protected admin pages, analytics, alerts, history, CSV export, model monitoring, and responsive templates/styles.
- Corrected transaction type values so `CASH_IN` and `CASH_OUT` match the fitted PaySim categories. The UI keeps readable labels and stores dataset values.
- Added generic Railway/MySQL URL normalization so a `mysql://` service URL uses the installed PyMySQL driver.
- Added a migration to convert older transaction type constraints. SQLite migration upgrade completed successfully.
- Latest automated suite: **46 passed, 0 failed, 0 warnings**. `pip check` and `compileall` pass.
- Added direct tests for transaction history type/ID filters and password updates. Fixed optional history select defaults so filtering works when other filter fields are omitted.
- Playwright/Edge smoke workflow passed registration, analysis, core routes, Chart.js, and mobile navigation. Desktop, mobile, and result screenshots are saved in `reports/screenshots/` and were visually reviewed.
- `pip-audit` found one low Pillow advisory; the current app does not use the affected image path. See `BUG_TRACKER.md` and `TEST_REPORT.md`.
- GitHub CLI authentication succeeded for the project owner. The account had no existing `UPI-SHIELD` repository, so a new private repository was created while public license review remains open.
- Updated README, deployment instructions, requirements checklist, and project tracking files to reflect current evidence.

## Model limitation

At the validation-selected high-sensitivity threshold, held-out test recall is 80.2% and precision is 6.6%, with 14,225 false alerts. At the F1-maximizing threshold, test precision is 91.3% and recall is 19.4%. PaySim is synthetic and the chronological split shows major class-rate drift. This is not production-ready fraud detection.

## Remaining blockers and unverified work

- MySQL password reset was not performed by this session. Service `MySQL80` is running, but root login returned error 1045. A secure reset helper was added at `scripts/reset_local_mysql_root.ps1` and passed a PowerShell syntax parse; the UAC launch did not yield an elevated session. Run it from Administrator PowerShell, then create a separate app account. The app has only been migrated/tested on SQLite.
- No MySQL app user/database has been configured or tested.
- The browser workflow was tested at 1440 px desktop and 390 px mobile using Edge; keyboard/accessibility checks and other browser engines remain open.
- The private GitHub remote is being prepared for the verified source. Public release remains gated on a complete license review of the model and dataset-derived artifacts.
- Railway Free is the recommended academic-demo candidate after a current plan review, but no hosting account, production database, or public URL is configured; the app is not deployed.
- A common credential-token scan found only documentation placeholders and test fixtures. Complete secret and dataset/model license reviews are still required before publishing.

## Run locally

See [README.md](README.md). The default development database is SQLite. Apply migrations with `flask --app app:create_app db upgrade`, then run `flask --app app:create_app run --debug`.
