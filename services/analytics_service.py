"""Database aggregate queries used by dashboard and analytics pages."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func

from database.db_connection import db
from database.models import Prediction, Transaction


def transaction_scope(user_id: int | None):
    query = db.select(Transaction)
    if user_id is not None:
        query = query.where(Transaction.user_id == user_id)
    return query


def dashboard_metrics(user_id: int | None = None) -> dict[str, int]:
    query = db.select(
        func.count(Transaction.id),
        func.coalesce(func.sum(case((Prediction.predicted_class.is_(False), 1), else_=0)), 0),
        func.coalesce(func.sum(case((Prediction.predicted_class.is_(True), 1), else_=0)), 0),
        func.coalesce(func.sum(case((Prediction.risk_level == "High", 1), else_=0)), 0),
    ).join(Prediction, Prediction.transaction_id == Transaction.id)
    if user_id is not None:
        query = query.where(Transaction.user_id == user_id)
    total, legitimate, suspicious, high_risk = db.session.execute(query).one()
    return {
        "total_transactions": int(total or 0),
        "legitimate_transactions": int(legitimate or 0),
        "suspicious_transactions": int(suspicious or 0),
        "high_risk_transactions": int(high_risk or 0),
    }


def trend_data(user_id: int | None = None, days: int = 14) -> list[dict]:
    start = datetime.now(timezone.utc) - timedelta(days=days - 1)
    dialect = db.engine.dialect.name
    date_column = (
        func.date(Transaction.created_at)
        if dialect in {"mysql", "mariadb"}
        else func.strftime("%Y-%m-%d", Transaction.created_at)
    )
    query = db.select(
        date_column.label("day"),
        func.count(Transaction.id).label("total"),
        func.coalesce(func.sum(case((Prediction.predicted_class.is_(True), 1), else_=0)), 0).label("suspicious"),
    ).join(Prediction, Prediction.transaction_id == Transaction.id).where(Transaction.created_at >= start)
    if user_id is not None:
        query = query.where(Transaction.user_id == user_id)
    rows = db.session.execute(query.group_by(date_column).order_by(date_column)).all()
    return [{"day": str(day), "total": int(total), "suspicious": int(suspicious)} for day, total, suspicious in rows]


def type_distribution(user_id: int | None = None) -> list[dict]:
    query = db.select(Transaction.transaction_type, func.count(Transaction.id)).group_by(Transaction.transaction_type)
    if user_id is not None:
        query = query.where(Transaction.user_id == user_id)
    return [{"type": kind, "count": int(count)} for kind, count in db.session.execute(query.order_by(Transaction.transaction_type))]
