"""Transaction analytics backed by persisted predictions."""

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from services.analytics_service import dashboard_metrics, trend_data, type_distribution

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@analytics_bp.get("/")
@login_required
def index():
    scope = None if current_user.is_admin else current_user.id
    return render_template(
        "analytics.html",
        metrics=dashboard_metrics(scope),
        trend=trend_data(scope, days=30),
        distribution=type_distribution(scope),
    )
