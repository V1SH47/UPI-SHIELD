"""Registration and session authentication routes."""

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from database.db_connection import db
from database.models import AdminLog, User
from forms import LoginForm, RegistrationForm

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User(username=form.username.data.strip(), email=email, role="user")
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.email.errors.append("That username or email is already registered.")
        else:
            login_user(user)
            flash("Account created.", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.session.scalar(db.select(User).where(func.lower(User.email) == email))
        if user is None or not user.check_password(form.password.data):
            flash("Email or password is incorrect.", "error")
        else:
            login_user(user, remember=False, fresh=True)
            if user.is_admin:
                db.session.add(
                    AdminLog(admin_id=user.id, action="admin_login", details={"email": user.email})
                )
                db.session.commit()
            flash("Signed in successfully.", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("login.html", form=form)


@auth_bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
