"""Formatting helpers for currency, decimals, and timestamps."""

from datetime import datetime
from decimal import Decimal


def to_decimal(value: object, default: str = "0.00") -> Decimal:
    """Convert database numeric values cleanly to Decimal."""
    if value is None:
        return Decimal(default)
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def format_currency(amount: Decimal | int | float | None, symbol: str = "$") -> str:
    """Format a monetary amount with thousands separators and 2 decimal places."""
    dec = to_decimal(amount)
    sign = "-" if dec < 0 else ""
    return f"{sign}{symbol}{abs(dec):,.2f}"


def format_datetime(value: datetime | str | None) -> str:
    """Format a datetime for display in tables and invoices."""
    if value is None:
        return "-"
    if isinstance(value, str):
        return value
    return value.strftime("%Y-%m-%d %H:%M")
