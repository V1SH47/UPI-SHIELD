"""Configuration behavior tests."""

from config import normalize_database_url


def test_generic_mysql_url_uses_pymysql_driver() -> None:
    assert normalize_database_url("mysql://user:pass@db.example:3306/app") == (
        "mysql+pymysql://user:pass@db.example:3306/app"
    )


def test_other_database_urls_are_preserved() -> None:
    sqlite = "sqlite:///upi_shield.db"
    explicit_mysql = "mysql+pymysql://user:pass@localhost:3306/app"
    assert normalize_database_url(sqlite) == sqlite
    assert normalize_database_url(explicit_mysql) == explicit_mysql
