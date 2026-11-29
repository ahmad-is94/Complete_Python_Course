"""User and UserSettings domain models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    """Authenticated user profile (never exposes password hash)."""

    id: int
    full_name: str
    email: str
    created_at: str


@dataclass(frozen=True)
class UserSettings:
    """Per-user application preferences."""

    user_id: int
    currency: str = "PKR"
    theme: str = "dark"
    date_format: str = "YYYY-MM-DD"
