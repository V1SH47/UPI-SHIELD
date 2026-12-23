"""Public consumer scam-safety guidance; no payment details are persisted."""

from __future__ import annotations

from flask import Blueprint, render_template

from forms import SafetyCheckForm
from services.safety_advisor import assess_payment_safety

safety_bp = Blueprint("safety", __name__, url_prefix="/safety")


@safety_bp.route("/check", methods=["GET", "POST"])
def check():
    form = SafetyCheckForm()
    assessment = None
    if form.validate_on_submit():
        assessment = assess_payment_safety(form.data)
    return render_template("safety_check.html", form=form, assessment=assessment)
