"""Database schema, backup/restore, persistence, and foreign key tests."""

from __future__ import annotations

import sqlite3
import pytest

from config.helpers import ConflictError, ValidationError
from database import DatabaseManager, initialize_database
from services import AuthService, FinanceService


def test_schema_tables_and_foreign_keys(db_manager):
    with db_manager.connection() as conn:
        fk_state = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk_state == 1

        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
        }
        expected = {
            "users",
            "categories",
            "income",
            "expenses",
            "budgets",
            "savings_goals",
            "savings_contributions",
            "app_settings",
            "schema_version",
        }
        assert expected.issubset(tables)


def test_backup_restore_and_restart_persistence(tmp_path, db_manager, auth_service, finance_service):
    user = auth_service.register_user("Persist User", "persist@example.com", "pass123")
    inc_cats = finance_service.list_categories(user.id, "income")
    finance_service.add_income(user.id, "50000", "Client", inc_cats[0].id, "2026-11-10", "Project A")

    backup_file = tmp_path / "backup.db"
    db_manager.backup_to(backup_file)
    assert backup_file.exists()

    # Delete income, then restore backup
    incomes = finance_service.list_income(user.id)
    finance_service.delete_income(user.id, incomes[0].id)
    assert len(finance_service.list_income(user.id)) == 0

    db_manager.restore_from(backup_file)

    # Simulate application restart with a fresh DatabaseManager instance
    restarted_db = DatabaseManager(db_manager.db_path)
    initialize_database(restarted_db)
    restarted_finance = FinanceService(restarted_db)
    restarted_auth = AuthService(restarted_db)

    assert restarted_auth.login_user("persist@example.com", "pass123").id == user.id
    restored_incomes = restarted_finance.list_income(user.id)
    assert len(restored_incomes) == 1
    assert restored_incomes[0].amount_paisa == 5000000


def test_restore_rejects_invalid_file(tmp_path, db_manager):
    bad_file = tmp_path / "not_a_db.txt"
    bad_file.write_text("hello world", encoding="utf-8")
    with pytest.raises(ValidationError):
        db_manager.restore_from(bad_file)

    other_db = tmp_path / "other.db"
    conn = sqlite3.connect(str(other_db))
    conn.execute("CREATE TABLE foo (id INTEGER PRIMARY KEY);")
    conn.close()
    with pytest.raises(ValidationError):
        db_manager.restore_from(other_db)


def test_cannot_delete_used_category(auth_service, finance_service):
    user = auth_service.register_user("Cat User", "cat@example.com", "pass123")
    exp_cat = finance_service.list_categories(user.id, "expense")[0]
    finance_service.add_expense(user.id, "250.50", exp_cat.id, "2026-11-15", "Cash", "Dinner")

    with pytest.raises(ConflictError):
        finance_service.delete_category(user.id, exp_cat.id)
