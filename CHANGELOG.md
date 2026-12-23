# Changelog

## Unreleased

- Added a complete Flask prototype with authentication, transaction analysis, database-backed dashboards, alerts, admin views, model metrics, and CSV export.
- Added SQLAlchemy models, initial schema, and a follow-up PaySim type constraint migration.
- Integrated the trained XGBoost/TreeSHAP pipeline with form and database values matching PaySim's `CASH_IN` and `CASH_OUT` categories.
- Added CSRF/security header coverage, MySQL URL normalization, model/web integration tests, and history filter/password update regression coverage; latest suite has 46 passing tests.
- Fixed optional history filter defaults so transaction type and ID filters work independently.
- Published the verified source to the new private GitHub repository on `main`; kept it private pending the model/data public-license review.
- Added local install, production configuration, limitations, and delivery status documentation.
- Added Waitress as a WSGI option. GitHub publication and live deployment remain pending external account/database setup.
