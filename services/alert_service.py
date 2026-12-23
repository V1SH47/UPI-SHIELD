"""Database-backed alert creation and read status."""

from database.db_connection import db
from database.models import Alert, Transaction


def create_prediction_alert(transaction: Transaction, status: str, risk_score: int) -> Alert:
    alert_type = "high_risk" if risk_score >= 71 else "suspicious"
    alert = Alert(
        user_id=transaction.user_id,
        transaction_id=transaction.id,
        alert_type=alert_type,
        message=f"Model flagged transaction #{transaction.id}: {status.lower()} assessment, risk score {risk_score}/100.",
    )
    db.session.add(alert)
    return alert
