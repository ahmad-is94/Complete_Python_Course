"""Input validation helpers for forms and service layers."""

from decimal import Decimal, InvalidOperation
import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{5,30}$")


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def require_non_empty(value: str, field_name: str, max_length: int | None = None) -> str:
    """Validate that a string is non-empty after stripping whitespace."""
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValidationError(f"{field_name} is required.")
    if max_length is not None and len(cleaned) > max_length:
        raise ValidationError(f"{field_name} must be at most {max_length} characters.")
    return cleaned


def parse_decimal(
    value: str | int | float | Decimal,
    field_name: str,
    allow_zero: bool = True,
) -> Decimal:
    """Parse and validate a non-negative (or strictly positive) Decimal."""
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if dec.is_nan() or dec.is_infinite():
        raise ValidationError(f"{field_name} must be a finite number.")
    if allow_zero and dec < Decimal("0"):
        raise ValidationError(f"{field_name} cannot be negative.")
    if not allow_zero and dec <= Decimal("0"):
        raise ValidationError(f"{field_name} must be greater than zero.")
    return dec.quantize(Decimal("0.01"))


def parse_int(value: str | int, field_name: str, allow_zero: bool = True) -> int:
    """Parse and validate a non-negative (or strictly positive) integer."""
    raw = str(value).strip()
    if not raw:
        raise ValidationError(f"{field_name} is required.")
    try:
        num = int(raw)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a whole number.") from exc

    if allow_zero and num < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    if not allow_zero and num <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return num


def validate_optional_email(value: str, field_name: str = "Email") -> str | None:
    """Validate an optional email address, returning None if blank."""
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    if not EMAIL_REGEX.match(cleaned):
        raise ValidationError(f"{field_name} format is invalid.")
    return cleaned


def validate_phone(value: str, field_name: str = "Phone") -> str:
    """Validate a required phone number."""
    cleaned = require_non_empty(value, field_name, max_length=30)
    if not PHONE_REGEX.match(cleaned):
        raise ValidationError(f"{field_name} contains invalid characters.")
    return cleaned
