"""User-scoped alerts and POST-only read acknowledgements."""

from flask import Blueprint, abort, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from database.db_connection import db
from database.models import Alert

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts_bp.get("/")
@login_required
def index():
    query = select(Alert)
    if not current_user.is_admin:
        query = query.where(Alert.user_id == current_user.id)
    alerts = db.session.scalars(query.order_by(Alert.created_at.desc()).limit(500)).all()
    unread_count = sum(not alert.is_read for alert in alerts)
    return render_template("alerts.html", alerts=alerts, unread_count=unread_count)


@alerts_bp.post("/<int:alert_id>/read")
@login_required
def mark_read(alert_id: int):
    alert = db.session.get(Alert, alert_id)
    if alert is None:
        abort(404)
    if not current_user.is_admin and alert.user_id != current_user.id:
        abort(403)
    alert.is_read = True
    db.session.commit()
    return redirect(url_for("alerts.index"))
