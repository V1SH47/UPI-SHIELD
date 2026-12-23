"""Role-protected administrative pages and audit logging."""

from functools import wraps

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from database.db_connection import db
from database.models import Prediction, Transaction, User

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@admin_bp.get("/")
@admin_required
def index():
    totals = {
        "users": db.session.scalar(select(func.count(User.id))) or 0,
        "transactions": db.session.scalar(select(func.count(Transaction.id))) or 0,
        "suspicious": db.session.scalar(select(func.count(Prediction.id)).where(Prediction.predicted_class.is_(True))) or 0,
        "high_risk": db.session.scalar(select(func.count(Prediction.id)).where(Prediction.risk_level == "High")) or 0,
    }
    recent = db.session.scalars(
        select(Transaction).options(joinedload(Transaction.prediction), joinedload(Transaction.user))
        .order_by(Transaction.created_at.desc()).limit(15)
    ).unique().all()
    return render_template("admin.html", totals=totals, recent=recent)


@admin_bp.get("/users")
@admin_required
def users():
    records = db.session.scalars(select(User).order_by(User.created_at.desc()).limit(500)).all()
    return render_template("admin_users.html", users=records)


@admin_bp.get("/logs")
@admin_required
def logs():
    from database.models import AdminLog
    records = db.session.scalars(
        select(AdminLog).options(joinedload(AdminLog.admin)).order_by(AdminLog.created_at.desc()).limit(500)
    ).all()
    return render_template("admin_logs.html", logs=records)
