"""Authentication, password hashing, and user isolation tests."""

from __future__ import annotations

import pytest

from config.helpers import AuthenticationError, ConflictError, ValidationError


def test_register_and_login_success(auth_service, db_manager, finance_service):
    user = auth_service.register_user("Ali Raza", "ali@example.com", "secret123")
    assert user.id > 0
    assert user.email == "ali@example.com"

    # Password must never be stored in plain text
    with db_manager.connection() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?;", (user.id,)).fetchone()
        assert row["password_hash"] != "secret123"
        assert row["password_hash"].startswith("$2")

    # Default categories and settings must be seeded
    cats = finance_service.list_categories(user.id)
    assert len(cats) == 14  # 5 income + 9 expense
    settings = auth_service.get_settings(user.id)
    assert settings.currency == "PKR"
    assert settings.theme == "dark"

    logged_in = auth_service.login_user("ALI@EXAMPLE.COM", "secret123")
    assert logged_in.id == user.id


def test_duplicate_email_rejected(auth_service):
    auth_service.register_user("User One", "dup@example.com", "pass123")
    with pytest.raises(ConflictError):
        auth_service.register_user("User Two", "DUP@example.com", "pass456")


def test_invalid_password_rejected(auth_service):
    auth_service.register_user("Sara Khan", "sara@example.com", "correct99")
    with pytest.raises(AuthenticationError):
        auth_service.login_user("sara@example.com", "wrongpass")


def test_change_password_and_settings(auth_service):
    user = auth_service.register_user("Zain", "zain@example.com", "oldpass1")
    with pytest.raises(AuthenticationError):
        auth_service.change_password(user.id, "wrong_old", "newpass2")

    auth_service.change_password(user.id, "oldpass1", "newpass2")
    assert auth_service.login_user("zain@example.com", "newpass2").id == user.id

    updated = auth_service.update_settings(user.id, currency="USD", theme="light", date_format="DD/MM/YYYY")
    assert updated.currency == "USD"
    assert updated.theme == "light"

    with pytest.raises(ValidationError):
        auth_service.update_settings(user.id, currency="XYZ", theme="light", date_format="YYYY-MM-DD")
