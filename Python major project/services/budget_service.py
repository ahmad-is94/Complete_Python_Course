"""Monthly and category-wise budget management service."""

from __future__ import annotations

import re

from config.helpers import NotFoundError, ValidationError, to_paisa
from database.connection import DatabaseManager
from models.budget import BudgetStatus

_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class BudgetService:
    """Manages monthly overall and category-wise budgets with live spending calculation."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    @staticmethod
    def validate_month(month: str) -> str:
        cleaned = (month or "").strip()
        if not _MONTH_RE.match(cleaned):
            raise ValidationError("Month must be in YYYY-MM format (e.g., 2026-11).")
        return cleaned

    def set_budget(
        self,
        user_id: int,
        month: str,
        limit_amount: str | int | float,
        category_id: int | None = None,
    ) -> BudgetStatus:
        """Create or update a monthly budget (overall when category_id is None)."""
        clean_month = self.validate_month(month)
        limit_paisa = to_paisa(limit_amount)

        with self.db.connection() as conn:
            if category_id is not None:
                cat = conn.execute(
                    "SELECT id, type FROM categories WHERE id = ? AND user_id = ?;",
                    (category_id, user_id),
                ).fetchone()
                if cat is None:
                    raise NotFoundError("Selected category does not exist.")
                if cat["type"] != "expense":
                    raise ValidationError("Budgets can only be set for expense categories.")

                existing = conn.execute(
                    "SELECT id FROM budgets WHERE user_id = ? AND month = ? AND category_id = ?;",
                    (user_id, clean_month, category_id),
                ).fetchone()
            else:
                existing = conn.execute(
                    "SELECT id FROM budgets WHERE user_id = ? AND month = ? AND category_id IS NULL;",
                    (user_id, clean_month),
                ).fetchone()

            if existing:
                budget_id = int(existing["id"])
                conn.execute(
                    "UPDATE budgets SET limit_paisa = ?, updated_at = datetime('now') WHERE id = ?;",
                    (limit_paisa, budget_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO budgets (user_id, category_id, month, limit_paisa)
                    VALUES (?, ?, ?, ?);
                    """,
                    (user_id, category_id, clean_month, limit_paisa),
                )
                budget_id = int(cur.lastrowid)

        return self.get_budget(user_id, budget_id)

    def get_budget(self, user_id: int, budget_id: int) -> BudgetStatus:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT b.id, b.user_id, b.category_id, b.month, b.limit_paisa,
                       COALESCE(c.name, 'Overall Monthly Budget') AS category_name,
                       COALESCE(c.color, '#3B82F6') AS category_color
                FROM budgets b
                LEFT JOIN categories c ON c.id = b.category_id
                WHERE b.id = ? AND b.user_id = ?;
                """,
                (budget_id, user_id),
            ).fetchone()
            if row is None:
                raise NotFoundError("Budget not found.")
            spent = self._calculate_spent(conn, user_id, row["month"], row["category_id"])

        return BudgetStatus(
            id=row["id"],
            user_id=row["user_id"],
            category_id=row["category_id"],
            category_name=row["category_name"],
            category_color=row["category_color"],
            month=row["month"],
            limit_paisa=row["limit_paisa"],
            spent_paisa=spent,
        )

    def delete_budget(self, user_id: int, budget_id: int) -> None:
        with self.db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM budgets WHERE id = ? AND user_id = ?;",
                (budget_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Budget not found.")

    def list_budgets(self, user_id: int, month: str) -> list[BudgetStatus]:
        """List all budgets for a user in a given YYYY-MM month with live spending."""
        clean_month = self.validate_month(month)
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT b.id, b.user_id, b.category_id, b.month, b.limit_paisa,
                       COALESCE(c.name, 'Overall Monthly Budget') AS category_name,
                       COALESCE(c.color, '#3B82F6') AS category_color
                FROM budgets b
                LEFT JOIN categories c ON c.id = b.category_id
                WHERE b.user_id = ? AND b.month = ?
                ORDER BY (b.category_id IS NOT NULL), category_name ASC;
                """,
                (user_id, clean_month),
            ).fetchall()

            results: list[BudgetStatus] = []
            for row in rows:
                spent = self._calculate_spent(conn, user_id, clean_month, row["category_id"])
                results.append(
                    BudgetStatus(
                        id=row["id"],
                        user_id=row["user_id"],
                        category_id=row["category_id"],
                        category_name=row["category_name"],
                        category_color=row["category_color"],
                        month=row["month"],
                        limit_paisa=row["limit_paisa"],
                        spent_paisa=spent,
                    )
                )
        return results

    @staticmethod
    def _calculate_spent(conn, user_id: int, month: str, category_id: int | None) -> int:
        month_prefix = f"{month}-%"
        if category_id is None:
            row = conn.execute(
                "SELECT COALESCE(SUM(amount_paisa), 0) AS total FROM expenses WHERE user_id = ? AND date LIKE ?;",
                (user_id, month_prefix),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COALESCE(SUM(amount_paisa), 0) AS total
                FROM expenses
                WHERE user_id = ? AND category_id = ? AND date LIKE ?;
                """,
                (user_id, category_id, month_prefix),
            ).fetchone()
        return int(row["total"])
