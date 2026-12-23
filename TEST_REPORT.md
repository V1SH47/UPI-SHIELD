# Test Report

## Latest automated run

- Date: 2026-12-23
- Command: `.venv\Scripts\python.exe -m pytest -q`
- Result: **50 passed, 0 failed, 0 skipped, 0 warnings**
- Duration: 21.23 seconds

## Coverage

- Shared preprocessing, all five PaySim transaction types, feature schema, serialization, and actual labeled legitimate/fraud examples.
- Invalid/missing/unexpected inputs, negative/non-finite amounts, extreme finite amounts, and steps outside the observed 1–743 range.
- Registration, password hashing and password updates, duplicate registration, login/logout, transaction prediction/storage, alert creation/reading, type and ID history filters, CSV ownership, admin authorization, analytics, and health check.
- Public consumer safety checker renders without an account, warns on UPI PIN/QR red flags, does not persist answers, and avoids claiming that unflagged requests are safe.
- Anonymous visitors opening `/` are redirected to the public safety check; signed-in users retain the transaction research dashboard.
- Correct `CASH_IN`/`CASH_OUT` model encoding and database persistence.
- Generic Railway `mysql://` URL normalization to the installed PyMySQL driver.
- CSRF rejection when a token is missing, plus key security response headers.
- A regression test exposed and fixed invalid defaults for omitted optional history filters; type and transaction ID filters now work independently.

## Other completed checks

- `flask --app app:create_app db upgrade`: passed on the local SQLite development database, including the PaySim type-constraint migration.
- `python -m pip check`: passed with no broken requirements.
- `python -m compileall -q app.py config.py forms.py database ml_model routes services tests`: passed.
- Full PaySim row inspection and ZIP CRC validation: passed; see `DATASET_DOCUMENTATION.md`.
- Manual test-client smoke checks for user routes, profile, alerts, analytics, model performance, CSV export, and admin routes returned expected responses.
- Playwright + installed Microsoft Edge smoke check: passed registration, transaction analysis and persistence, history, analytics, Chart.js rendering, alerts, model performance, profile, and mobile menu. No browser JavaScript errors or horizontal overflow at the tested 390 px viewport.
- Playwright + installed Microsoft Edge check for `/safety/check`: passed page load, warning flow, and 390 px responsive layout with no horizontal overflow.
- Visually reviewed generated desktop dashboard, mobile dashboard, and transaction result screenshots in `reports/screenshots/`.
- `pip-audit` found one low Pillow advisory (`GHSA-rr9w-vmjp-9cg9` / CVE-2026-137940) in Pillow 13.0.0. The advisory lists 13.1.0 as patched, but the configured package index currently offers only 13.0.0. The app has no image upload or `ImageMath` use, so the vulnerable path is not used. Recheck for a patched package before production.

## Not verified

- MySQL app connectivity, database/account creation, or migration against MySQL. MySQL service `MySQL80` is running, but root login returned error 1045 for the supplied password. This session lacks Windows Administrator access to reset the account.
- The local MySQL reset helper was syntax-parsed but not executed; its UAC launch did not provide an elevated session.
- Keyboard/accessibility audit, browser engines other than Edge, and responsive sizes beyond the tested 390 px mobile and 1440 px desktop viewports.
- Public GitHub release, production hosting, or live deployment. The source was pushed to the private GitHub repository on `main`.

## Model findings

XGBoost (max depth 5) was selected on validation PR-AUC. On the held-out chronological test period, the high-sensitivity operating point achieved 80.2% recall and 6.6% precision, with 14,225 false positives and 246 false negatives. A separate F1-maximizing threshold achieved 91.3% precision and 19.4% recall. Neither result supports production use. See `reports/model_evaluation_report.md`.
