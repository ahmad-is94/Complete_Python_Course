"""Application-wide settings, constants, and path resolution for FinTrack."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "FinTrack"
APP_VERSION = "1.0.0"
WINDOW_TITLE = "FinTrack — Personal Finance Management System"

DEFAULT_WIDTH = 1440
DEFAULT_HEIGHT = 900
MIN_WIDTH = 1100
MIN_HEIGHT = 700

CURRENCIES: dict[str, str] = {
    "PKR": "Rs.",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "AED": "AED ",
    "SAR": "SAR ",
}

DATE_FORMATS: dict[str, str] = {
    "YYYY-MM-DD": "%Y-%m-%d",
    "DD/MM/YYYY": "%d/%m/%Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD-MMM-YYYY": "%d-%b-%Y",
}

PAYMENT_METHODS: list[str] = [
    "Cash",
    "Bank Transfer",
    "Debit Card",
    "Credit Card",
    "Mobile Wallet",
    "Other",
]

DEFAULT_INCOME_CATEGORIES: list[dict[str, str]] = [
    {"name": "Salary", "color": "#10B981", "icon": "💼"},
    {"name": "Freelancing", "color": "#06B6D4", "icon": "💻"},
    {"name": "Business", "color": "#3B82F6", "icon": "🏢"},
    {"name": "Investments", "color": "#8B5CF6", "icon": "📈"},
    {"name": "Other income", "color": "#64748B", "icon": "💰"},
]

DEFAULT_EXPENSE_CATEGORIES: list[dict[str, str]] = [
    {"name": "Food", "color": "#F59E0B", "icon": "🍽️"},
    {"name": "Education", "color": "#3B82F6", "icon": "🎓"},
    {"name": "Transport", "color": "#06B6D4", "icon": "🚗"},
    {"name": "Shopping", "color": "#EC4899", "icon": "🛍️"},
    {"name": "Healthcare", "color": "#EF4444", "icon": "🏥"},
    {"name": "Entertainment", "color": "#8B5CF6", "icon": "🎬"},
    {"name": "Bills", "color": "#F97316", "icon": "🧾"},
    {"name": "Rent", "color": "#6366F1", "icon": "🏠"},
    {"name": "Other", "color": "#64748B", "icon": "📦"},
]


def get_resource_path(relative_path: str) -> Path:
    """Resolve a bundled resource path in both development and PyInstaller builds."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base_path / relative_path


def get_data_dir() -> Path:
    """Return a writable user-data directory for FinTrack's SQLite database and logs."""
    override = os.environ.get("FINTRACK_DATA_DIR")
    if override:
        data_dir = Path(override)
    elif sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        data_dir = Path(local_app_data) / APP_NAME
    else:
        data_dir = Path.home() / f".{APP_NAME.lower()}"

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_db_path() -> Path:
    """Return the default SQLite database file path."""
    return get_data_dir() / "fintrack.db"
