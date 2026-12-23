# Release Notes

## UPI Shield 0.1.0 — development preview

This is a development preview. A private GitHub repository was created; the project has not been released publicly or deployed online.

### Included

- Trained PaySim XGBoost model, preprocessing pipeline, validation-selected threshold, metadata, metrics, and TreeSHAP explanations.
- Flask authentication, transaction analysis, database persistence, user-scoped history and CSV exports, alerts, analytics, model information, and admin routes.
- SQLite local development support and SQLAlchemy migrations; MySQL configuration is present but has not been connected or tested.
- 46 automated tests passed on 2026-12-23.

### Known limitations

- PaySim is a synthetic mobile-money proxy, not UPI data.
- The high-recall test operating point had 6.6% precision and produced 14,225 false alerts.
- MySQL, accessibility review, non-Edge browsers, public GitHub release, and public deployment remain unverified. Edge desktop/mobile smoke checks passed.
- The score must not be used for real payment decisions and does not block transactions.
