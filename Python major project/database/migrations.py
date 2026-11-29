"""Database initialization and schema migration logic."""

from __future__ import annotations

from database.connection import DatabaseManager
from database.schema import SCHEMA_STATEMENTS

CURRENT_SCHEMA_VERSION = 1


def initialize_database(db_manager: DatabaseManager) -> None:
    """Create all FinTrack tables/indexes and record the schema version."""
    with db_manager.connection() as conn:
        for stmt in SCHEMA_STATEMENTS:
            conn.execute(stmt)

        existing = conn.execute("SELECT MAX(version) AS v FROM schema_version;").fetchone()
        current = existing["v"] if existing and existing["v"] is not None else 0
        if current < CURRENT_SCHEMA_VERSION:
            conn.execute(
                "INSERT OR IGNORE INTO schema_version (version) VALUES (?);",
                (CURRENT_SCHEMA_VERSION,),
            )
