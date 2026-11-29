"""Database package for FinTrack."""

from database.connection import DatabaseManager
from database.migrations import initialize_database

__all__ = ["DatabaseManager", "initialize_database"]
