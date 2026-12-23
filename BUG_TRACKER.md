# Bug and Blocker Tracker

| ID | Status | Description | Evidence / next step |
|---|---|---|---|
| ISSUE-001 | RESOLVED | LogisticRegression was passed unsupported `n_jobs` under scikit-learn 1.10. | Removed unsupported argument; training completed. |
| ISSUE-002 | RESOLVED | Logistic Regression with `saga` did not converge at the configured iteration limit. | Switched to `lbfgs`; candidate training completed. |
| ISSUE-003 | OPEN | High-sensitivity threshold has 6.6% test precision and 14,225 false alerts; F1 threshold has 19.4% recall. | Documented in model evaluation; do not claim production readiness. |
| ISSUE-004 | OPEN | No dedicated MySQL app user/database has been created or verified. | Create least-privilege account once local MySQL admin access is available. |
| ISSUE-005 | OPEN | Current scikit-learn emits a deprecation warning for LogisticRegression `C`. | Retained for the supported scikit-learn 1.5+ range; revisit when minimum version is raised. |
| ISSUE-006 | RESOLVED | Form used `CASH-IN`/`CASH-OUT`, but trained PaySim categories use underscores. | UI now posts dataset values, model rejects hyphen aliases, constraints/migration updated, and model plus route tests cover both types. |
| ISSUE-007 | BLOCKED | MySQL root password reset needs Administrator access unavailable to this agent process. | Service `MySQL80` is running, but root login returned error 1045. Added `scripts/reset_local_mysql_root.ps1`; PowerShell syntax parses, but UAC did not yield an elevated session. Run it in Administrator PowerShell. |
| ISSUE-008 | OPEN | MySQL connectivity and migrations have not been verified. | Repeat app migration, health, persistence, auth, and route checks against MySQL after credentials are ready. |
| ISSUE-009 | TESTED | Browser coverage was missing. | Playwright/Edge smoke check now passes at 1440 px and 390 px; keyboard/accessibility and other browser engines remain unchecked. |
| ISSUE-010 | RESOLVED | WTForms tuple choice input emitted deprecation warnings. | Switched to `SelectChoice` and required WTForms 3.3+; latest pytest run has zero warnings. |
| ISSUE-011 | RESOLVED | A result could show `Legitimate` and `High risk` because display bands used a different cutoff than the classifier. | High risk now follows the validation-selected decision threshold; inference tests require class/risk-band agreement. |
| ISSUE-012 | OPEN | Dependency audit flags Pillow 13.0.0 for GHSA-rr9w-vmjp-9cg9 (reported as CVE-2026-137940). | Pillow's advisory lists 13.1.0 as patched, but the configured package index offers only 13.0.0. Current app has no image uploads or ImageMath calls; recheck and upgrade before production. |
| ISSUE-013 | RESOLVED | Railway's generic `mysql://` service URL would select the absent default MySQLdb driver. | `config.normalize_database_url` now rewrites the scheme to `mysql+pymysql://`; unit tests cover it. A live Railway URL remains unverified. |

No other defects were observed in the latest 46-test SQLite run. The dependency advisory remains open; this statement does not cover MySQL or live deployment.
