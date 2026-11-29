"""Savings goals and contribution tracking service."""

from __future__ import annotations

from config.helpers import NotFoundError, ValidationError, to_paisa, validate_date
from database.connection import DatabaseManager
from models.savings import SavingsContribution, SavingsGoal


class SavingsService:
    """Manages savings goals and contributions with automatic goal completion."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def create_goal(
        self,
        user_id: int,
        title: str,
        target_amount: str | int | float,
        target_date: str = "",
    ) -> SavingsGoal:
        clean_title = (title or "").strip()
        if not clean_title:
            raise ValidationError("Goal title is required.")
        target_paisa = to_paisa(target_amount)
        clean_target_date = validate_date(target_date) if target_date.strip() else ""

        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO savings_goals (user_id, title, target_paisa, saved_paisa, target_date, status)
                VALUES (?, ?, ?, 0, ?, 'active');
                """,
                (user_id, clean_title, target_paisa, clean_target_date),
            )
            goal_id = int(cur.lastrowid)

        return self.get_goal(user_id, goal_id)

    def get_goal(self, user_id: int, goal_id: int) -> SavingsGoal:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, user_id, title, target_paisa, saved_paisa, target_date, status, created_at
                FROM savings_goals
                WHERE id = ? AND user_id = ?;
                """,
                (goal_id, user_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("Savings goal not found.")
        return SavingsGoal(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            target_paisa=row["target_paisa"],
            saved_paisa=row["saved_paisa"],
            target_date=row["target_date"],
            status=row["status"],
            created_at=row["created_at"],
        )

    def update_goal(
        self,
        user_id: int,
        goal_id: int,
        title: str,
        target_amount: str | int | float,
        target_date: str = "",
    ) -> SavingsGoal:
        clean_title = (title or "").strip()
        if not clean_title:
            raise ValidationError("Goal title is required.")
        target_paisa = to_paisa(target_amount)
        clean_target_date = validate_date(target_date) if target_date.strip() else ""

        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT saved_paisa FROM savings_goals WHERE id = ? AND user_id = ?;",
                (goal_id, user_id),
            ).fetchone()
            if row is None:
                raise NotFoundError("Savings goal not found.")

            new_status = "completed" if int(row["saved_paisa"]) >= target_paisa else "active"
            conn.execute(
                """
                UPDATE savings_goals
                SET title = ?, target_paisa = ?, target_date = ?, status = ?, updated_at = datetime('now')
                WHERE id = ? AND user_id = ?;
                """,
                (clean_title, target_paisa, clean_target_date, new_status, goal_id, user_id),
            )

        return self.get_goal(user_id, goal_id)

    def delete_goal(self, user_id: int, goal_id: int) -> None:
        with self.db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM savings_goals WHERE id = ? AND user_id = ?;",
                (goal_id, user_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("Savings goal not found.")

    def add_contribution(
        self,
        user_id: int,
        goal_id: int,
        amount: str | int | float,
        date: str,
        note: str = "",
    ) -> SavingsGoal:
        """Record a contribution toward a goal and update its saved total & status."""
        amount_paisa = to_paisa(amount)
        iso_date = validate_date(date)
        clean_note = (note or "").strip()

        with self.db.connection() as conn:
            goal_row = conn.execute(
                "SELECT target_paisa, saved_paisa FROM savings_goals WHERE id = ? AND user_id = ?;",
                (goal_id, user_id),
            ).fetchone()
            if goal_row is None:
                raise NotFoundError("Savings goal not found.")

            conn.execute(
                """
                INSERT INTO savings_contributions (goal_id, user_id, amount_paisa, date, note)
                VALUES (?, ?, ?, ?, ?);
                """,
                (goal_id, user_id, amount_paisa, iso_date, clean_note),
            )

            new_saved = int(goal_row["saved_paisa"]) + amount_paisa
            new_status = "completed" if new_saved >= int(goal_row["target_paisa"]) else "active"
            conn.execute(
                """
                UPDATE savings_goals
                SET saved_paisa = ?, status = ?, updated_at = datetime('now')
                WHERE id = ? AND user_id = ?;
                """,
                (new_saved, new_status, goal_id, user_id),
            )

        return self.get_goal(user_id, goal_id)

    def list_goals(self, user_id: int, status: str | None = None) -> list[SavingsGoal]:
        query = """
            SELECT id, user_id, title, target_paisa, saved_paisa, target_date, status, created_at
            FROM savings_goals
            WHERE user_id = ?
        """
        params: list = [user_id]
        if status in {"active", "completed"}:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY (status = 'completed'), id DESC;"

        with self.db.connection() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            SavingsGoal(
                id=r["id"],
                user_id=r["user_id"],
                title=r["title"],
                target_paisa=r["target_paisa"],
                saved_paisa=r["saved_paisa"],
                target_date=r["target_date"],
                status=r["status"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def list_contributions(self, user_id: int, goal_id: int) -> list[SavingsContribution]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, goal_id, user_id, amount_paisa, date, note, created_at
                FROM savings_contributions
                WHERE user_id = ? AND goal_id = ?
                ORDER BY date DESC, id DESC;
                """,
                (user_id, goal_id),
            ).fetchall()

        return [
            SavingsContribution(
                id=r["id"],
                goal_id=r["goal_id"],
                user_id=r["user_id"],
                amount_paisa=r["amount_paisa"],
                date=r["date"],
                note=r["note"],
                created_at=r["created_at"],
            )
            for r in rows
        ]
