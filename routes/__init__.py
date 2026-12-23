"""Register application blueprints."""

from routes.admin import admin_bp
from routes.alerts import alerts_bp
from routes.analytics import analytics_bp
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.model_performance import model_bp
from routes.profile import profile_bp
from routes.safety import safety_bp
from routes.transactions import transactions_bp


def register_routes(app) -> None:
    for blueprint in (
        auth_bp,
        dashboard_bp,
        transactions_bp,
        analytics_bp,
        alerts_bp,
        admin_bp,
        model_bp,
        profile_bp,
        safety_bp,
    ):
        app.register_blueprint(blueprint)
