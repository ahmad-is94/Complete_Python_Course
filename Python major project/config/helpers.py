"""Validation, currency precision (integer paisa), and formatting helpers."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from config.settings import CURRENCIES, DATE_FORMATS


class ValidationError(ValueError):
    """Raised when user input fails business or format validation."""


class AuthenticationError(Exception):
    """Raised when login or credential verification fails."""


class NotFoundError(Exception):
    """Raised when a requested record does not exist or is not owned by the user."""


class ConflictError(Exception):
    """Raised when an operation violates uniqueness or referential constraints."""


_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def to_paisa(amount: str | int | float | Decimal, *, allow_zero: bool = False) -> int:
    """Convert a rupee/currency amount into integer paisa using Decimal precision."""
    if amount is None:
        raise ValidationError("Amount is required.")
    raw = str(amount).strip().replace(",", "")
    if not raw:
        raise ValidationError("Amount cannot be empty.")
    try:
        dec = Decimal(raw)
    except InvalidOperation as exc:
        raise ValidationError("Amount must be a valid number.") from exc

    if not dec.is_finite():
        raise ValidationError("Amount must be a finite number.")
    if allow_zero:
        if dec < 0:
            raise ValidationError("Amount cannot be negative.")
    else:
        if dec <= 0:
            raise ValidationError("Amount must be greater than zero.")

    paisa_dec = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paisa_dec)


def from_paisa(paisa: int) -> Decimal:
    """Convert integer paisa to a 2-decimal-place Decimal amount."""
    return (Decimal(int(paisa)) / Decimal("100")).quantize(Decimal("0.01"))


def format_currency(paisa: int, currency_code: str = "PKR") -> str:
    """Format integer paisa as a localized currency string (e.g., 'Rs. 1,250.00')."""
    symbol = CURRENCIES.get(currency_code, CURRENCIES["PKR"])
    negative = paisa < 0
    abs_val = from_paisa(abs(int(paisa)))
    formatted_num = f"{abs_val:,.2f}"
    prefix = "-" if negative else ""
    if symbol in {"$", "€", "£"}:
        return f"{prefix}{symbol}{formatted_num}"
    return f"{prefix}{symbol} {formatted_num}".replace("  ", " ")


def validate_date(date_str: str) -> str:
    """Validate a date string and normalize it to ISO YYYY-MM-DD."""
    if not date_str or not str(date_str).strip():
        raise ValidationError("Date is required.")
    cleaned = str(date_str).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%Y"):
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValidationError("Invalid date. Use YYYY-MM-DD format (e.g., 2026-11-29).")


def format_display_date(iso_date: str, date_format: str = "YYYY-MM-DD") -> str:
    """Format an ISO YYYY-MM-DD date string using the user's preferred format."""
    if not iso_date:
        return ""
    fmt = DATE_FORMATS.get(date_format, "%Y-%m-%d")
    try:
        parsed = datetime.strptime(iso_date[:10], "%Y-%m-%d")
        return parsed.strftime(fmt)
    except ValueError:
        return iso_date


def validate_email(email: str) -> str:
    """Normalize and validate an email address."""
    cleaned = (email or "").strip().lower()
    if not cleaned or not _EMAIL_REGEX.match(cleaned):
        raise ValidationError("Please enter a valid email address.")
    return cleaned


def validate_password(password: str) -> str:
    """Enforce minimum password strength rules."""
    if not password or len(password) < 6:
        raise ValidationError("Password must be at least 6 characters long.")
    if len(password) > 128:
        raise ValidationError("Password must be 128 characters or fewer.")
    return password
