"""Core financial CRUD service for categories, income, expenses, and transactions."""

from __future__ import annotations

import sqlite3
from typing import Any

from config.helpers import ConflictError, NotFoundError, ValidationError, to_paisa, validate_date
from database.connection import DatabaseManager
from models.category import Category
from models.expense import Expense
from models.income import Income


class FinanceService:
    """Manages per-user categories, income records, expense records, and unified transactions."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    def list_categories(self, user_id: int, cat_type: str | None = None) -> list[Category]:
        """List categories owned by user_id, optionally filtered by 'income' or 'expense'."""
        query = """
            SELECT id, user_id, name, type, color, icon, is_default
            FROM categories
            WHERE user_id = ?
        """
        params: list[Any] = [user_id]
        if cat_type:
            if cat_type not in {"income", "expense"}:
                raise ValidationError("Category type must be 'income' or 'expense'.")
            query += " AND type = ?"
            params.append(cat_type)
        query += " ORDER BY is_default DESC, name ASC;"

        with self.db.connection() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            Category(
                id=r["id"],
                user_id=r["user_id"],
                name=r["name"],
                type=r["type"],
                color=r["color"],
                icon=r["icon"],
                is_default=bool(r["is_default"]),
            )
            for r in rows
        ]

    def create_category(
        self,
        user_id: int,
        name: str,
        cat_type: str,
        color: str = "#3B82F6",
        icon: str = "📁",
    ) -> Category:
        """Create a custom category for a user."""
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValidationError("Category name is required.")
        if cat_type not in {"income", "expense"}:
            raise ValidationError("Category type must be 'income' or 'expense'.")
        clean_color = (color or "#3B82F6").strip()
        clean_icon = (icon or "📁").strip()

        with self.db.connection() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO categories (user_id, name, type, color, icon, is_default)
                    VALUES (?, ?, ?, ?, ?, 0);
                    """,
                    (user_id, clean_name, cat_type, clean_color, clean_icon),
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError(f"Category '{clean_name}' already exists for {cat_type}.") from exc

            row = conn.execute(
                "SELECT id, user_id, name, type, color, icon, is_default FROM categories WHERE id = ?;",
                (cur.lastrowid,),
            ).fetchone()

        return Category(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            type=row["type"],
            color=row["color"],
            icon=row["icon"],
            is_default=bool(row["is_default"]),
        )

    def update_category(
        self,
        user_id: int,
        category_id: int,
        name: str,
        color: str,
        icon: str,
    ) -> Category:
        """Update a category owned by user_id."""
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValidationError("Category name is required.")

        with self.db.connection() as conn:
            try:
                cur = conn.execute(
                    """
                    UPDATE categories
                    SET name = ?, color = ?, icon = ?
                    WHERE id = ? AND user_id = ?;
                    """,
                    (clean_name, color.strip(), icon.strip(), category_id, user_id),
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError(f"Category '{clean_name}' already exists.") from exc

            if cur.rowcount == 0:
                raise NotFoundError("Category not found.")

            row = conn.execute(
                "SELECT id, user_id, name, type, color, icon, is_default FROM categories WHERE id = ?;",
                (category_id,),
            ).fetchone()

        return Category(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            type=row["type"],
            color=row["color"],
            icon=row["icon"],
            is_default=bool(row["is_default"]),
        )

    def delete_category(self, user_id: int, category_id: int) -> None:
        """Delete an unused category owned by user_id."""
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id FROM categories WHERE id = ? AND user_id = ?;",
                (category_id, user_id),
            ).fetchone()
            if row is None:
                raise NotFoundError("Category not found.")

            try:
                conn.execute(
                    "DELETE FROM categories WHERE id = ? AND user_id = ?;",
                    (category_id, user_id),
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError(
                    "Cannot delete this category because it is used by existing transactions."
                ) from exc

    def _require_category(self, conn: sqlite3.Connection, user_id: int, category_id: int, expected_type: str) -> None:
        row = conn.execute(
            "SELECT id, type FROM categories WHERE id = ? AND user_id = ?;",
            (category_id, user_id),
        ).fetchone()
        if row is None:
            raise NotFoundError("Selected category does not exist.")
        if row["type"] != expected_type:
            raise ValidationError(f"Selected category is not an {expected_type} category.")

    # ------------------------------------------------------------------
    # Income
    # ------------------------------------------------------------------
    def add_income(
        self,
        user_id: int,
        amount: str | int | float,
        source: str,
        category_id: int,
        date: str,
        description: str = "",
    ) -> Income:
        """Create a new income record for user_id."""
        amount_paisa = to_paisa(amount)
        clean_source = (source or "").strip()
        if not clean_source:
            raise ValidationError("Income source is required.")
        iso_date = validate_date(date)
        clean_desc = (description or "").strip()

        with self.db.connection() as conn:
            self._require_category(conn, user_id, category_id, "income")
            cur = conn.execute(
                """
                INSERT INTO income (user_id, category_id, amount_paisa, source, date, description)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (user_id, category_id, amount_paisa, clean_source, iso_date, clean_desc),
            )
            income_id = int(cur.lastrowid)

        return self.get_income(user_id, income_id)

    def get_income(self, user_id: int, income_id: int) -> Income:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT i.id, i.user_id, i.category_id, c.name AS category_name,
                       i.amount_paisa, i.source, i.date, i.description, i.created_at
                FROM income i
                JOIN categories c ON c.id = i.category_id
                WHERE i.id = ? AND i.user_id = ?;
                """,
                (income_id, user_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("Income record not found.")
        return Income(
            id=row["id"],
            user_id=row["user_id"],
            category_id=row["category_id"],
            category_name=row["category_name"],
            amount_paisa=row["amount_paisa"],
            source=row["source"],
            date=row["date"],
            description=row["description"],
            created_at=row["created_at"],
        )

    def update_income(
        self,
        user_id: int,
        income_id: int,
        amount: str | int | float,
        source: str,
        category_id: int,
        date: str,
        description: str = "",
    ) -> Income:
        """Update an existing income record owned by user_id."""
        amount_paisa = to_paisa(amount)
        clean_source = (source or "").strip()
        if not clean_source:
            raise ValidationError("Income source is required.")
        iso_date = validate_date(date)
        clean_desc = (description or "").strip()

        with self.db.connection() as conn:
            self._require_category(conn, user_id, category_id, "income")
            cur = conn.execute(
                """
                UPDATE income
                SET category_id = ?, amount_paisa = ?, source = ?, date = ?, description = ?,
                    updated_at = datetime('now')
                WHERE id = ? AND user_id = ?;
                """,
                (category_id, amount_paisa, clean_source, iso_date, clean_desc, income_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Income record not found.")

        return self.get_income(user_id, income_id)

    def delete_income(self, user_id: int, income_id: int) -> None:
        with self.db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM income WHERE id = ? AND user_id = ?;",
                (income_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Income record not found.")

    def list_income(
        self,
        user_id: int,
        *,
        search: str = "",
        source: str = "",
        category_id: int | None = None,
        start_date: str = "",
        end_date: str = "",
    ) -> list[Income]:
        """List income records with optional search and filters."""
        query = """
            SELECT i.id, i.user_id, i.category_id, c.name AS category_name,
                   i.amount_paisa, i.source, i.date, i.description, i.created_at
            FROM income i
            JOIN categories c ON c.id = i.category_id
            WHERE i.user_id = ?
        """
        params: list[Any] = [user_id]
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (i.source LIKE ? OR i.description LIKE ? OR c.name LIKE ?)"
            params.extend([like, like, like])
        if source.strip():
            query += " AND i.source LIKE ?"
            params.append(f"%{source.strip()}%")
        if category_id is not None:
            query += " AND i.category_id = ?"
            params.append(category_id)
        if start_date.strip():
            query += " AND i.date >= ?"
            params.append(validate_date(start_date))
        if end_date.strip():
            query += " AND i.date <= ?"
            params.append(validate_date(end_date))

        query += " ORDER BY i.date DESC, i.id DESC;"

        with self.db.connection() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            Income(
                id=r["id"],
                user_id=r["user_id"],
                category_id=r["category_id"],
                category_name=r["category_name"],
                amount_paisa=r["amount_paisa"],
                source=r["source"],
                date=r["date"],
                description=r["description"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Expenses
    # ------------------------------------------------------------------
    def add_expense(
        self,
        user_id: int,
        amount: str | int | float,
        category_id: int,
        date: str,
        payment_method: str = "Cash",
        description: str = "",
    ) -> Expense:
        """Create a new expense record for user_id."""
        amount_paisa = to_paisa(amount)
        iso_date = validate_date(date)
        clean_pm = (payment_method or "Cash").strip() or "Cash"
        clean_desc = (description or "").strip()

        with self.db.connection() as conn:
            self._require_category(conn, user_id, category_id, "expense")
            cur = conn.execute(
                """
                INSERT INTO expenses (user_id, category_id, amount_paisa, payment_method, date, description)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (user_id, category_id, amount_paisa, clean_pm, iso_date, clean_desc),
            )
            expense_id = int(cur.lastrowid)

        return self.get_expense(user_id, expense_id)

    def get_expense(self, user_id: int, expense_id: int) -> Expense:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT e.id, e.user_id, e.category_id, c.name AS category_name,
                       e.amount_paisa, e.payment_method, e.date, e.description, e.created_at
                FROM expenses e
                JOIN categories c ON c.id = e.category_id
                WHERE e.id = ? AND e.user_id = ?;
                """,
                (expense_id, user_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("Expense record not found.")
        return Expense(
            id=row["id"],
            user_id=row["user_id"],
            category_id=row["category_id"],
            category_name=row["category_name"],
            amount_paisa=row["amount_paisa"],
            payment_method=row["payment_method"],
            date=row["date"],
            description=row["description"],
            created_at=row["created_at"],
        )

    def update_expense(
        self,
        user_id: int,
        expense_id: int,
        amount: str | int | float,
        category_id: int,
        date: str,
        payment_method: str = "Cash",
        description: str = "",
    ) -> Expense:
        """Update an existing expense record owned by user_id."""
        amount_paisa = to_paisa(amount)
        iso_date = validate_date(date)
        clean_pm = (payment_method or "Cash").strip() or "Cash"
        clean_desc = (description or "").strip()

        with self.db.connection() as conn:
            self._require_category(conn, user_id, category_id, "expense")
            cur = conn.execute(
                """
                UPDATE expenses
                SET category_id = ?, amount_paisa = ?, payment_method = ?, date = ?, description = ?,
                    updated_at = datetime('now')
                WHERE id = ? AND user_id = ?;
                """,
                (category_id, amount_paisa, clean_pm, iso_date, clean_desc, expense_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Expense record not found.")

        return self.get_expense(user_id, expense_id)

    def delete_expense(self, user_id: int, expense_id: int) -> None:
        with self.db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM expenses WHERE id = ? AND user_id = ?;",
                (expense_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Expense record not found.")

    def list_expenses(
        self,
        user_id: int,
        *,
        search: str = "",
        category_id: int | None = None,
        start_date: str = "",
        end_date: str = "",
        sort_by: str = "date_desc",
    ) -> list[Expense]:
        """List expense records with optional search, filters, and sorting."""
        sort_map = {
            "date_desc": "e.date DESC, e.id DESC",
            "date_asc": "e.date ASC, e.id ASC",
            "amount_desc": "e.amount_paisa DESC, e.id DESC",
            "amount_asc": "e.amount_paisa ASC, e.id ASC",
            "category_asc": "c.name ASC, e.date DESC",
        }
        order_clause = sort_map.get(sort_by, sort_map["date_desc"])

        query = """
            SELECT e.id, e.user_id, e.category_id, c.name AS category_name,
                   e.amount_paisa, e.payment_method, e.date, e.description, e.created_at
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.user_id = ?
        """
        params: list[Any] = [user_id]
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (e.description LIKE ? OR e.payment_method LIKE ? OR c.name LIKE ?)"
            params.extend([like, like, like])
        if category_id is not None:
            query += " AND e.category_id = ?"
            params.append(category_id)
        if start_date.strip():
            query += " AND e.date >= ?"
            params.append(validate_date(start_date))
        if end_date.strip():
            query += " AND e.date <= ?"
            params.append(validate_date(end_date))

        query += f" ORDER BY {order_clause};"

        with self.db.connection() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            Expense(
                id=r["id"],
                user_id=r["user_id"],
                category_id=r["category_id"],
                category_name=r["category_name"],
                amount_paisa=r["amount_paisa"],
                payment_method=r["payment_method"],
                date=r["date"],
                description=r["description"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Unified Transaction History
    # ------------------------------------------------------------------
    def list_transactions(
        self,
        user_id: int,
        *,
        search: str = "",
        tx_type: str = "all",
        category_id: int | None = None,
        start_date: str = "",
        end_date: str = "",
        sort_by: str = "date_desc",
        limit: int | None = None,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Return unified income + expense rows with total count for pagination."""
        base_union = """
            SELECT
                i.id AS id,
                'income' AS tx_type,
                i.date AS date,
                i.category_id AS category_id,
                c.name AS category_name,
                c.color AS category_color,
                i.source AS party_or_method,
                i.amount_paisa AS amount_paisa,
                i.description AS description
            FROM income i
            JOIN categories c ON c.id = i.category_id
            WHERE i.user_id = ?
            UNION ALL
            SELECT
                e.id AS id,
                'expense' AS tx_type,
                e.date AS date,
                e.category_id AS category_id,
                c.name AS category_name,
                c.color AS category_color,
                e.payment_method AS party_or_method,
                e.amount_paisa AS amount_paisa,
                e.description AS description
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.user_id = ?
        """
        params: list[Any] = [user_id, user_id]
        where_clauses: list[str] = ["1=1"]

        if tx_type in {"income", "expense"}:
            where_clauses.append("tx_type = ?")
            params.append(tx_type)
        if category_id is not None:
            where_clauses.append("category_id = ?")
            params.append(category_id)
        if start_date.strip():
            where_clauses.append("date >= ?")
            params.append(validate_date(start_date))
        if end_date.strip():
            where_clauses.append("date <= ?")
            params.append(validate_date(end_date))
        if search.strip():
            like = f"%{search.strip()}%"
            where_clauses.append("(category_name LIKE ? OR party_or_method LIKE ? OR description LIKE ?)")
            params.extend([like, like, like])

        where_sql = " AND ".join(where_clauses)
        sort_map = {
            "date_desc": "date DESC, id DESC",
            "date_asc": "date ASC, id ASC",
            "amount_desc": "amount_paisa DESC, date DESC",
            "amount_asc": "amount_paisa ASC, date DESC",
            "category_asc": "category_name ASC, date DESC",
        }
        order_sql = sort_map.get(sort_by, sort_map["date_desc"])

        with self.db.connection() as conn:
            count_row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM ({base_union}) WHERE {where_sql};",
                params,
            ).fetchone()
            total_count = int(count_row["cnt"])

            data_sql = f"SELECT * FROM ({base_union}) WHERE {where_sql} ORDER BY {order_sql}"
            data_params = list(params)
            if limit is not None:
                data_sql += " LIMIT ? OFFSET ?"
                data_params.extend([limit, offset])
            data_sql += ";"
            rows = conn.execute(data_sql, data_params).fetchall()

        return [dict(r) for r in rows], total_count
