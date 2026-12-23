"""Flask application factory and secure command-line administration."""

from __future__ import annotations

import secrets

import click
from flask import Flask, jsonify
from flask_login import LoginManager
from sqlalchemy import text

from config import Config
from database.db_connection import db, migrate
from database.models import AdminLog, User
from routes import register_routes
from services.model_registry import sync_active_model


login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        if not app.config.get("TESTING") and app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("mysql") and not app.debug:
            raise RuntimeError("Set FLASK_SECRET_KEY in the environment before using MySQL")
        app.config["SECRET_KEY"] = secrets.token_urlsafe(48)

    from flask_wtf.csrf import CSRFProtect

    csrf = CSRFProtect()
    if app.config.get("TESTING"):
        app.config["WTF_CSRF_ENABLED"] = False
    csrf.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    register_routes(app)

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; "
            "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    @app.get("/healthz")
    def health_check():
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok", database="connected")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username: str, email: str, password: str) -> None:
        """Create the first admin or promote one user without exposing a password."""
        if len(password) < 10:
            raise click.ClickException("Admin password must be at least 10 characters.")
        user = db.session.scalar(db.select(User).where(User.email == email.lower()))
        if user is None:
            user = User(username=username.strip(), email=email.lower().strip(), role="admin")
            user.set_password(password)
            db.session.add(user)
        else:
            user.role = "admin"
        db.session.flush()
        db.session.add(
            AdminLog(
                admin_id=user.id,
                action="admin_role_ready",
                details={"target_email": user.email},
            )
        )
        db.session.commit()
        click.echo(f"Admin role ready for {user.email}.")

    @app.cli.command("sync-model")
    def sync_model_command() -> None:
        """Register the current trained artifact in model_versions."""
        sync_active_model()
        click.echo("Active model metadata synchronized.")

    return app


if __name__ == "__main__":
    application = create_app()
    application.run()
