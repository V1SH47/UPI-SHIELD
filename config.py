"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


def normalize_database_url(url: str) -> str:
    """Select the installed PyMySQL driver for generic Railway/MySQL URLs."""
    if url.startswith("mysql://"):
        return "mysql+pymysql://" + url.removeprefix("mysql://")
    return url


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY")
    # SQLite keeps first-run local development self-contained. Set DATABASE_URL
    # to the MySQL URL from .env.example for the project's target database.
    SQLALCHEMY_DATABASE_URI = normalize_database_url(
        os.getenv("DATABASE_URL", "sqlite:///upi_shield.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024
