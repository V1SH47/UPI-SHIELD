"""Authentication, database, privacy, and route integration tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from app import create_app
from database.db_connection import db
from database.models import Alert, Prediction, Transaction, User


@pytest.fixture
def app(tmp_path: Path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only-secret-key",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'web-test.db'}",
        }
    )
    with application.app_context():
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, username: str, email: str):
    return client.post(
        "/auth/register",
        data={
            "username": username,
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
        },
        follow_redirects=True,
    )


def analyze_sample(client):
    return client.post(
        "/transactions/new",
        data={"step": "743", "transaction_type": "TRANSFER", "amount": "181.00"},
        follow_redirects=True,
    )


def test_registration_hashes_password_and_login_logout(client, app) -> None:
    response = register(client, "student", "student@example.com")
    assert response.status_code == 200
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.email == "student@example.com"))
        assert user is not None
        assert user.password_hash != "SecurePass123"
        assert user.check_password("SecurePass123")

    client.post("/auth/logout", follow_redirects=True)
    failed = client.post("/auth/login", data={"email": "student@example.com", "password": "incorrect"})
    assert failed.status_code == 200
    success = client.post("/auth/login", data={"email": "student@example.com", "password": "SecurePass123"})
    assert success.status_code == 302
    assert client.post("/auth/logout").status_code == 302
    assert client.get("/").status_code == 302


def test_duplicate_registration_is_rejected(client, app) -> None:
    assert register(client, "student", "student@example.com").status_code == 200
    client.post("/auth/logout")
    duplicate = client.post(
        "/auth/register",
        data={"username": "student", "email": "student@example.com", "password": "SecurePass123", "confirm_password": "SecurePass123"},
    )
    assert duplicate.status_code == 200
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(User.id))) == 1


def test_analysis_persists_transaction_prediction_and_alert(client, app) -> None:
    register(client, "student", "student@example.com")
    response = analyze_sample(client)
    assert response.status_code == 200
    assert b"Analysis result" in response.data
    with app.app_context():
        transaction = db.session.scalar(db.select(Transaction))
        assert transaction is not None
        assert transaction.transaction_features == {"step": 743, "type": "TRANSFER", "amount": 181.0}
        assert transaction.prediction is not None
        assert isinstance(transaction.prediction.predicted_class, bool)
        assert db.session.scalar(db.select(db.func.count(Prediction.id))) == 1
        assert db.session.scalar(db.select(db.func.count(Alert.id))) == 1


def test_history_filters_by_type_and_transaction_id(client, app) -> None:
    register(client, "student", "student@example.com")
    for kind in ("CASH_IN", "CASH_OUT"):
        response = client.post(
            "/transactions/new",
            data={"step": "743", "transaction_type": kind, "amount": "10.00"},
            follow_redirects=True,
        )
        assert response.status_code == 200
    with app.app_context():
        first_id = db.session.scalar(db.select(Transaction.id).where(Transaction.transaction_type == "CASH_IN"))
        second_id = db.session.scalar(db.select(Transaction.id).where(Transaction.transaction_type == "CASH_OUT"))

    by_type = client.get("/transactions/history?transaction_type=CASH_IN")
    assert by_type.status_code == 200
    first_row = f'href="/transactions/{first_id}">#{first_id}</a>'.encode()
    second_row = f'href="/transactions/{second_id}">#{second_id}</a>'.encode()
    assert first_row in by_type.data
    assert second_row not in by_type.data

    by_id = client.get(f"/transactions/history?query={first_id}")
    assert by_id.status_code == 200
    assert first_row in by_id.data
    assert second_row not in by_id.data


@pytest.mark.parametrize("kind", ["CASH_IN", "CASH_OUT"])
def test_dataset_cash_type_values_reach_model_and_database(client, app, kind: str) -> None:
    register(client, "student", "student@example.com")
    response = client.post(
        "/transactions/new",
        data={"step": "743", "transaction_type": kind, "amount": "181.00"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        transaction = db.session.scalar(db.select(Transaction))
        assert transaction is not None
        assert transaction.transaction_type == kind
        assert transaction.prediction is not None


@pytest.mark.parametrize(
    "values",
    [
        {"step": "0", "transaction_type": "PAYMENT", "amount": "10"},
        {"step": "20", "transaction_type": "PAYMENT", "amount": "-1"},
        {"step": "745", "transaction_type": "PAYMENT", "amount": "10"},
        {"step": "744", "transaction_type": "PAYMENT", "amount": "10"},
        {"step": "20", "transaction_type": "UNKNOWN", "amount": "10"},
    ],
)
def test_invalid_form_does_not_persist(client, app, values: dict) -> None:
    register(client, "student", "student@example.com")
    response = client.post("/transactions/new", data=values)
    assert response.status_code == 200
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Transaction.id))) == 0


def test_user_cannot_read_another_users_transaction(client, app) -> None:
    register(client, "first", "first@example.com")
    analyze_sample(client)
    with app.app_context():
        transaction_id = db.session.scalar(db.select(Transaction.id))
    client.post("/auth/logout")
    register(client, "second", "second@example.com")
    assert client.get(f"/transactions/{transaction_id}").status_code == 403
    history = client.get("/transactions/history")
    assert history.status_code == 200
    assert f"#{transaction_id}".encode() not in history.data
    export = client.get("/transactions/export.csv")
    assert export.status_code == 200
    assert f"{transaction_id},".encode() not in export.data


def test_admin_access_is_role_protected_and_user_routes_render(client, app) -> None:
    register(client, "student", "student@example.com")
    assert client.get("/admin/").status_code == 403
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.email == "student@example.com"))
        user.role = "admin"
        db.session.commit()
    for path in ("/admin/", "/admin/users", "/admin/logs"):
        assert client.get(path).status_code == 200
    for path in ("/analytics/", "/model/performance", "/profile/", "/alerts/"):
        assert client.get(path).status_code == 200


def test_alert_read_and_dashboard_analytics_use_database(client, app) -> None:
    register(client, "student", "student@example.com")
    analyze_sample(client)
    with app.app_context():
        alert = db.session.scalar(db.select(Alert))
        alert_id = alert.id
    response = client.post(f"/alerts/{alert_id}/read", follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(Alert, alert_id).is_read is True
    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert b"TOTAL TRANSACTIONS" in dashboard.data
    assert b"1" in dashboard.data
    assert client.get("/analytics/").status_code == 200


def test_health_check_uses_database_connection(app) -> None:
    response = app.test_client().get("/healthz")
    assert response.status_code == 200
    assert response.json == {"database": "connected", "status": "ok"}


def test_public_safety_check_is_available_without_an_account(client) -> None:
    response = client.get("/safety/check")
    assert response.status_code == 200
    assert b"Pause before you pay." in response.data
    assert b"Read NPCI fraud awareness" in response.data
    assert b"UPI ID, phone number, QR image" in response.data


def test_homepage_opens_the_public_safety_check_without_an_account(client) -> None:
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/safety/check")


def test_safety_check_warns_about_pin_and_does_not_store_answers(client, app) -> None:
    response = client.post(
        "/safety/check",
        data={"scenario": "receive", "pin_to_receive": "y", "qr_to_receive": "y"},
    )
    assert response.status_code == 200
    assert b"Pause. Do not approve this request." in response.data
    assert b"A UPI PIN should not be needed" in response.data
    assert b"Scanning a QR code and entering a UPI PIN is for making a payment" in response.data
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Transaction.id))) == 0


def test_safety_check_does_not_claim_that_unflagged_request_is_safe(client) -> None:
    response = client.post("/safety/check", data={"scenario": "receive"})
    assert response.status_code == 200
    assert b"No listed warning sign was selected." in response.data
    assert b"does not establish that the person, request, or payment is safe" in response.data


def test_profile_password_update_requires_current_password(client, app) -> None:
    register(client, "student", "student@example.com")
    values = {
        "current_password": "not-the-current-password",
        "new_password": "NewSecurePass456",
        "confirm_password": "NewSecurePass456",
    }
    rejected = client.post("/profile/", data=values)
    assert rejected.status_code == 200
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.email == "student@example.com"))
        assert user.check_password("SecurePass123")
        assert not user.check_password("NewSecurePass456")

    values["current_password"] = "SecurePass123"
    updated = client.post("/profile/", data=values, follow_redirects=True)
    assert updated.status_code == 200
    assert b"Password updated." in updated.data
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.email == "student@example.com"))
        assert user.check_password("NewSecurePass456")


def test_csrf_rejects_missing_token_and_security_headers_are_set(tmp_path: Path) -> None:
    application = create_app(
        {
            "SECRET_KEY": "test-csrf-secret",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'csrf-test.db'}",
        }
    )
    client = application.test_client()
    page = client.get("/auth/login")
    assert page.status_code == 200
    assert b'name="csrf_token"' in page.data
    assert page.headers["X-Content-Type-Options"] == "nosniff"
    assert page.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in page.headers["Content-Security-Policy"]
    rejected = client.post("/auth/login", data={"email": "student@example.com", "password": "wrong"})
    assert rejected.status_code == 400
