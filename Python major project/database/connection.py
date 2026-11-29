"""SQLite connection management, transaction safety, and backup/restore."""

from __future__ import annotations

import shutil
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config.helpers import ValidationError
from config.settings import get_db_path


class DatabaseManager:
    """Manages SQLite connections with foreign keys enabled and safe backup/restore."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else get_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection inside a committed/rolled-back transaction."""
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def backup_to(self, destination: Path | str) -> Path:
        """Create a consistent hot backup of the SQLite database."""
        dest_path = Path(destination)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as src_conn:
            dest_conn = sqlite3.connect(str(dest_path))
            try:
                src_conn.backup(dest_conn)
            finally:
                dest_conn.close()
        return dest_path

    def restore_from(self, source: Path | str) -> None:
        """Validate and restore the SQLite database from a backup file."""
        src_path = Path(source)
        if not src_path.exists() or not src_path.is_file():
            raise ValidationError("Selected backup file does not exist.")

        # Verify the backup is a valid FinTrack SQLite database before overwriting.
        try:
            test_conn = sqlite3.connect(str(src_path))
            try:
                tables = {
                    row[0]
                    for row in test_conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table';"
                    ).fetchall()
                }
            finally:
                test_conn.close()
        except sqlite3.DatabaseError as exc:
            raise ValidationError("Selected file is not a valid SQLite database.") from exc

        required_tables = {"users", "categories", "income", "expenses", "budgets", "savings_goals"}
        if not required_tables.issubset(tables):
            raise ValidationError("Backup file does not contain a valid FinTrack schema.")

        shutil.copy2(src_path, self.db_path)
