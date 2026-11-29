"""Shared pytest fixtures for FinTrack unit and integration tests."""

from __future__ import annotations

import pytest

from database import DatabaseManager, initialize_database
from services import (
    AnalyticsService,
    AuthService,
    BudgetService,
    ExportService,
    FinanceService,
    SavingsService,
)


@pytest.fixture()
def db_manager(tmp_path) -> DatabaseManager:
    db = DatabaseManager(tmp_path / "test_fintrack.db")
    initialize_database(db)
    return db


@pytest.fixture()
def auth_service(db_manager) -> AuthService:
    return AuthService(db_manager)


@pytest.fixture()
def finance_service(db_manager) -> FinanceService:
    return FinanceService(db_manager)


@pytest.fixture()
def budget_service(db_manager) -> BudgetService:
    return BudgetService(db_manager)


@pytest.fixture()
def savings_service(db_manager) -> SavingsService:
    return SavingsService(db_manager)


@pytest.fixture()
def analytics_service(db_manager) -> AnalyticsService:
    return AnalyticsService(db_manager)


@pytest.fixture()
def export_service(db_manager) -> ExportService:
    return ExportService(db_manager)
