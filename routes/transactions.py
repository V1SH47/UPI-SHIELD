"""Transaction analysis, user-scoped history, and CSV export."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

from flask import Blueprint, Response, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from database.db_connection import db
from database.models import Prediction, Transaction
from forms import HistoryFilterForm, TransactionForm
from ml_model.predict import load_model, predict_transaction
from services.alert_service import create_prediction_alert
from services.model_registry import sync_active_model

transactions_bp = Blueprint("transactions", __name__, url_prefix="/transactions")


def scoped_transaction(transaction_id: int) -> Transaction:
    transaction = db.session.scalar(
        select(Transaction).options(joinedload(Transaction.prediction)).where(Transaction.id == transaction_id)
    )
    if transaction is None:
        abort(404)
    if not current_user.is_admin and transaction.user_id != current_user.id:
        abort(403)
    return transaction


@transactions_bp.route("/new", methods=["GET", "POST"])
@login_required
def analyze():
    form = TransactionForm()
    if form.validate_on_submit():
        features = {"step": form.step.data, "type": form.transaction_type.data, "amount": float(form.amount.data)}
        try:
            model, metadata = load_model()
            result = predict_transaction(features, model=model, metadata=metadata)
            sync_active_model()
        except Exception:
            current_app.logger.exception("Transaction prediction failed")
            flash("The model could not analyze this input. Check application setup and try again.", "error")
            return render_template("transaction.html", form=form), 503

        transaction = Transaction(
            user_id=current_user.id,
            transaction_type=features["type"],
            transaction_amount=Decimal(str(form.amount.data)).quantize(Decimal("0.01")),
            transaction_features=features,
        )
        db.session.add(transaction)
        db.session.flush()
        db.session.add(
            Prediction(
                transaction_id=transaction.id,
                predicted_class=bool(result["predicted_class"]),
                fraud_probability=result["fraud_score"],
                risk_score=result["risk_score"],
                risk_level=result["risk_level"],
                model_version=metadata["version"],
                decision_threshold=result["decision_threshold"],
                explanation=result["explanation"],
            )
        )
        if result["predicted_class"] or result["risk_level"] == "High":
            create_prediction_alert(transaction, result["status"], result["risk_score"])
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Failed to store transaction prediction")
            flash("The result could not be saved. Please try again.", "error")
            return render_template("transaction.html", form=form), 503
        return redirect(url_for("transactions.result", transaction_id=transaction.id))
    return render_template("transaction.html", form=form)


@transactions_bp.get("/<int:transaction_id>")
@login_required
def result(transaction_id: int):
    return render_template("transaction_result.html", transaction=scoped_transaction(transaction_id))


@transactions_bp.get("/history")
@login_required
def history():
    form = HistoryFilterForm(request.args, meta={"csrf": False})
    query = select(Transaction).options(joinedload(Transaction.prediction))
    if not current_user.is_admin:
        query = query.where(Transaction.user_id == current_user.id)
    if form.validate():
        if form.query.data and form.query.data.strip().isdigit():
            query = query.where(Transaction.id == int(form.query.data.strip()))
        if form.transaction_type.data:
            query = query.where(Transaction.transaction_type == form.transaction_type.data)
        if form.status.data in {"0", "1"}:
            query = query.join(Prediction).where(Prediction.predicted_class.is_(form.status.data == "1"))
    transactions = db.session.scalars(query.order_by(Transaction.created_at.desc()).limit(500)).unique().all()
    return render_template("history.html", form=form, transactions=transactions)


@transactions_bp.get("/export.csv")
@login_required
def export_csv():
    query = select(Transaction).options(joinedload(Transaction.prediction))
    if not current_user.is_admin:
        query = query.where(Transaction.user_id == current_user.id)
    transactions = db.session.scalars(query.order_by(Transaction.created_at.desc())).unique().all()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["transaction_id", "transaction_type", "amount", "prediction", "model_score", "risk_score", "risk_level", "created_at"])
    for transaction in transactions:
        prediction = transaction.prediction
        writer.writerow([
            transaction.id, transaction.transaction_type, str(transaction.transaction_amount),
            "Suspicious" if prediction and prediction.predicted_class else "Legitimate",
            prediction.fraud_probability if prediction else "", prediction.risk_score if prediction else "",
            prediction.risk_level if prediction else "", transaction.created_at.isoformat(),
        ])
    return Response(output.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=upi-shield-transactions.csv", "Cache-Control": "no-store",
    })
