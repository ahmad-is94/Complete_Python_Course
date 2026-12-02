"""Application configuration loaded from environment variables / .env file."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()


@dataclass(frozen=True)
class DatabaseConfig:
    """MySQL connection settings."""

    host: str
    port: int
    database: str
    user: str
    password: str


@dataclass(frozen=True)
class AppConfig:
    """Top-level application settings."""

    title: str
    currency_symbol: str
    invoices_dir: Path
    db: DatabaseConfig


def load_config() -> AppConfig:
    """Load configuration from environment variables with safe non-secret defaults."""
    port_raw = os.getenv("DB_PORT", "3306").strip()
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"Invalid DB_PORT value: {port_raw!r}") from exc

    invoices_dir = BASE_DIR / "assets" / "invoices"
    invoices_dir.mkdir(parents=True, exist_ok=True)

    db_cfg = DatabaseConfig(
        host=os.getenv("DB_HOST", "localhost").strip(),
        port=port,
        database=os.getenv("DB_NAME", "inventory_system").strip(),
        user=os.getenv("DB_USER", "root").strip(),
        password=os.getenv("DB_PASSWORD", ""),
    )
    return AppConfig(
        title=os.getenv("APP_TITLE", "Smart Inventory & Sales Management System").strip(),
        currency_symbol=os.getenv("CURRENCY_SYMBOL", "$").strip() or "$",
        invoices_dir=invoices_dir,
        db=db_cfg,
    )
