"""Authentication, user profile, and user settings service."""

from __future__ import annotations

import sqlite3

import bcrypt

from config.helpers import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
    validate_email,
    validate_password,
)
from config.settings import (
    CURRENCIES,
    DATE_FORMATS,
    DEFAULT_EXPENSE_CATEGORIES,
    DEFAULT_INCOME_CATEGORIES,
)
from database.connection import DatabaseManager
from models.user import User, UserSettings


class AuthService:
    """Handles registration, login, password management, and per-user settings."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    @staticmethod
    def _hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:
            return False

    def register_user(self, full_name: str, email: str, password: str) -> User:
        """Create a new user, seed default categories, and initialize user settings."""
        clean_name = (full_name or "").strip()
        if len(clean_name) < 2:
            raise ValidationError("Full name must be at least 2 characters.")
        clean_email = validate_email(email)
        validate_password(password)
        pw_hash = self._hash_password(password)

        with self.db.connection() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash)
                    VALUES (?, ?, ?);
                    """,
                    (clean_name, clean_email, pw_hash),
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError("An account with this email already exists.") from exc

            user_id = int(cur.lastrowid)

            conn.execute(
                """
                INSERT INTO app_settings (user_id, currency, theme, date_format)
                VALUES (?, 'PKR', 'dark', 'YYYY-MM-DD');
                """,
                (user_id,),
            )

            for cat in DEFAULT_INCOME_CATEGORIES:
                conn.execute(
                    """
                    INSERT INTO categories (user_id, name, type, color, icon, is_default)
                    VALUES (?, ?, 'income', ?, ?, 1);
                    """,
                    (user_id, cat["name"], cat["color"], cat["icon"]),
                )

            for cat in DEFAULT_EXPENSE_CATEGORIES:
                conn.execute(
                    """
                    INSERT INTO categories (user_id, name, type, color, icon, is_default)
                    VALUES (?, ?, 'expense', ?, ?, 1);
                    """,
                    (user_id, cat["name"], cat["color"], cat["icon"]),
                )

            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE id = ?;",
                (user_id,),
            ).fetchone()

        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            created_at=row["created_at"],
        )

    def login_user(self, email: str, password: str) -> User:
        """Authenticate a user by email and password."""
        clean_email = validate_email(email)
        if not password:
            raise AuthenticationError("Password is required.")

        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, password_hash, created_at FROM users WHERE email = ?;",
                (clean_email,),
            ).fetchone()

        if row is None or not self._verify_password(password, row["password_hash"]):
            raise AuthenticationError("Invalid email or password.")

        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            created_at=row["created_at"],
        )

    def get_user(self, user_id: int) -> User:
        """Fetch a user profile by ID."""
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE id = ?;",
                (user_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("User not found.")
        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            created_at=row["created_at"],
        )

    def update_profile(self, user_id: int, full_name: str, email: str) -> User:
        """Update user's full name and email."""
        clean_name = (full_name or "").strip()
        if len(clean_name) < 2:
            raise ValidationError("Full name must be at least 2 characters.")
        clean_email = validate_email(email)

        with self.db.connection() as conn:
            try:
                cur = conn.execute(
                    """
                    UPDATE users
                    SET full_name = ?, email = ?, updated_at = datetime('now')
                    WHERE id = ?;
                    """,
                    (clean_name, clean_email, user_id),
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError("Another account already uses this email.") from exc
            if cur.rowcount == 0:
                raise NotFoundError("User not found.")

        return self.get_user(user_id)

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        """Verify current password and update to a new hashed password."""
        if not current_password:
            raise ValidationError("Current password is required.")
        validate_password(new_password)

        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?;",
                (user_id,),
            ).fetchone()
            if row is None:
                raise NotFoundError("User not found.")
            if not self._verify_password(current_password, row["password_hash"]):
                raise AuthenticationError("Current password is incorrect.")

            new_hash = self._hash_password(new_password)
            conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = datetime('now') WHERE id = ?;",
                (new_hash, user_id),
            )

    def get_settings(self, user_id: int) -> UserSettings:
        """Return per-user settings, creating defaults if missing."""
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT user_id, currency, theme, date_format FROM app_settings WHERE user_id = ?;",
                (user_id,),
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO app_settings (user_id, currency, theme, date_format) VALUES (?, 'PKR', 'dark', 'YYYY-MM-DD');",
                    (user_id,),
                )
                return UserSettings(user_id=user_id)
        return UserSettings(
            user_id=row["user_id"],
            currency=row["currency"],
            theme=row["theme"],
            date_format=row["date_format"],
        )

    def update_settings(
        self,
        user_id: int,
        *,
        currency: str,
        theme: str,
        date_format: str,
    ) -> UserSettings:
        """Validate and persist per-user application settings."""
        if currency not in CURRENCIES:
            raise ValidationError(f"Unsupported currency: {currency}")
        if theme not in {"dark", "light"}:
            raise ValidationError("Theme must be 'dark' or 'light'.")
        if date_format not in DATE_FORMATS:
            raise ValidationError(f"Unsupported date format: {date_format}")

        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (user_id, currency, theme, date_format, updated_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                ON CONFLICT(user_id) DO UPDATE SET
                    currency = excluded.currency,
                    theme = excluded.theme,
                    date_format = excluded.date_format,
                    updated_at = datetime('now');
                """,
                (user_id, currency, theme, date_format),
            )
        return UserSettings(user_id=user_id, currency=currency, theme=theme, date_format=date_format)
