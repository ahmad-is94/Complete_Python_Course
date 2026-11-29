"""Business logic, paisa precision, budgets, savings, analytics, exports, and multi-user isolation tests."""

from __future__ import annotations

import pytest

from config.helpers import NotFoundError, ValidationError, to_paisa


def test_empty_database_behavior(auth_service, analytics_service):
    user = auth_service.register_user("Empty User", "empty@example.com", "pass123")
    summary = analytics_service.get_dashboard_summary(user.id, month="2026-11")
    assert summary["total_income_paisa"] == 0
    assert summary["total_expenses_paisa"] == 0
    assert summary["current_balance_paisa"] == 0
    assert summary["monthly_savings_rate_pct"] == 0.0
    assert analytics_service.get_expense_by_category(user.id) == []


def test_paisa_precision_and_validation(auth_service, finance_service):
    assert to_paisa("1234.56") == 123456
    assert to_paisa("0.10") + to_paisa("0.20") == 30

    user = auth_service.register_user("Val User", "val@example.com", "pass123")
    exp_cat = finance_service.list_categories(user.id, "expense")[0]

    with pytest.raises(ValidationError):
        finance_service.add_expense(user.id, "-100", exp_cat.id, "2026-11-01")
    with pytest.raises(ValidationError):
        finance_service.add_expense(user.id, "0", exp_cat.id, "2026-11-01")
    with pytest.raises(ValidationError):
        finance_service.add_expense(user.id, "100", exp_cat.id, "2026-99-99")


def test_income_expense_crud_search_and_analytics(auth_service, finance_service, analytics_service):
    user = auth_service.register_user("Fin User", "fin@example.com", "pass123")
    inc_cat = finance_service.list_categories(user.id, "income")[0]
    exp_cats = finance_service.list_categories(user.id, "expense")
    food_cat = next(c for c in exp_cats if c.name == "Food")
    rent_cat = next(c for c in exp_cats if c.name == "Rent")

    inc = finance_service.add_income(user.id, "100000.00", "TechCorp", inc_cat.id, "2026-11-01", "Nov Salary")
    exp1 = finance_service.add_expense(user.id, "1500.50", food_cat.id, "2026-11-05", "Cash", "Groceries")
    exp2 = finance_service.add_expense(user.id, "25000.00", rent_cat.id, "2026-11-02", "Bank Transfer", "Monthly Rent")

    # Edit expense
    updated_exp1 = finance_service.update_expense(
        user.id, exp1.id, "2000.00", food_cat.id, "2026-11-05", "Debit Card", "Groceries updated"
    )
    assert updated_exp1.amount_paisa == 200000

    # Summary math: 100,000 - (2,000 + 25,000) = 73,000
    summary = analytics_service.get_dashboard_summary(user.id, month="2026-11")
    assert summary["total_income_paisa"] == 10000000
    assert summary["total_expenses_paisa"] == 2700000
    assert summary["current_balance_paisa"] == 7300000
    assert summary["monthly_savings_rate_pct"] == 73.0

    # Search & filter
    txs, count = finance_service.list_transactions(user.id, search="Rent", tx_type="expense")
    assert count == 1
    assert txs[0]["id"] == exp2.id

    # Delete
    finance_service.delete_income(user.id, inc.id)
    assert finance_service.list_income(user.id) == []


def test_budgets_and_savings_goals(auth_service, finance_service, budget_service, savings_service):
    user = auth_service.register_user("Plan User", "plan@example.com", "pass123")
    food_cat = next(c for c in finance_service.list_categories(user.id, "expense") if c.name == "Food")

    budget_service.set_budget(user.id, "2026-11", "5000", category_id=food_cat.id)
    finance_service.add_expense(user.id, "6000", food_cat.id, "2026-11-10", "Cash", "Dining")

    budgets = budget_service.list_budgets(user.id, "2026-11")
    assert len(budgets) == 1
    assert budgets[0].spent_paisa == 600000
    assert budgets[0].remaining_paisa == -100000
    assert budgets[0].utilization_pct == 120.0
    assert budgets[0].is_exceeded is True

    goal = savings_service.create_goal(user.id, "Laptop", "100000", "2027-01-01")
    goal = savings_service.add_contribution(user.id, goal.id, "40000", "2026-11-12", "First deposit")
    assert goal.status == "active"
    assert goal.remaining_paisa == 6000000

    goal = savings_service.add_contribution(user.id, goal.id, "60000", "2026-11-20", "Final deposit")
    assert goal.status == "completed"
    assert goal.progress_pct == 100.0


def test_multi_user_data_isolation(auth_service, finance_service, budget_service, savings_service):
    u1 = auth_service.register_user("User A", "a@example.com", "pass123")
    u2 = auth_service.register_user("User B", "b@example.com", "pass123")

    u1_cat = finance_service.list_categories(u1.id, "income")[0]
    u1_inc = finance_service.add_income(u1.id, "5000", "Bonus", u1_cat.id, "2026-11-01")

    assert finance_service.list_income(u2.id) == []
    with pytest.raises(NotFoundError):
        finance_service.delete_income(u2.id, u1_inc.id)
    with pytest.raises(NotFoundError):
        finance_service.add_expense(u2.id, "100", u1_cat.id, "2026-11-01")

    u1_goal = savings_service.create_goal(u1.id, "Private Goal", "10000")
    assert savings_service.list_goals(u2.id) == []
    with pytest.raises(NotFoundError):
        savings_service.add_contribution(u2.id, u1_goal.id, "500", "2026-11-05")


def test_exports_csv_excel_pdf(tmp_path, auth_service, finance_service, export_service):
    user = auth_service.register_user("Export User", "export@example.com", "pass123")
    inc_cat = finance_service.list_categories(user.id, "income")[0]
    exp_cat = finance_service.list_categories(user.id, "expense")[0]

    finance_service.add_income(user.id, "50000", "Salary", inc_cat.id, "2026-11-01")
    finance_service.add_expense(user.id, "1200", exp_cat.id, "2026-11-02", "Cash", "Lunch")

    csv_path = export_service.export_transactions_csv(user.id, tmp_path / "tx.csv")
    xlsx_path = export_service.export_report_excel(user.id, tmp_path / "rep.xlsx")
    pdf_path = export_service.export_report_pdf(user.id, tmp_path / "rep.pdf", user_name=user.full_name)

    assert csv_path.exists() and csv_path.stat().st_size > 0
    assert xlsx_path.exists() and xlsx_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0
