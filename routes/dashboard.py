"""Database-backed dashboard."""

from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from database.db_connection import db
from database.models import Transaction
from services.analytics_service import dashboard_metrics, trend_data, type_distribution

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("safety.check"))
    metrics = dashboard_metrics(current_user.id)
    recent = db.session.scalars(
        select(Transaction).options(joinedload(Transaction.prediction))
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc()).limit(8)
    ).all()
    return render_template(
        "dashboard.html", metrics=metrics, recent=recent,
        trend=trend_data(current_user.id), distribution=type_distribution(current_user.id),
    )
