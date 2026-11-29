"""Financial analytics, dashboard metrics, and reporting queries."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from config.helpers import validate_date
from database.connection import DatabaseManager


class AnalyticsService:
    """Computes real-time dashboard KPIs, category breakdowns, trends, and period reports."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    @staticmethod
    def _calc_savings_rate(net_paisa: int, income_paisa: int) -> float:
        if income_paisa <= 0:
            return 0.0
        return round((net_paisa / income_paisa) * 100.0, 2)

    def get_dashboard_summary(
        self,
        user_id: int,
        *,
        start_date: str = "",
        end_date: str = "",
        month: str = "",
    ) -> dict[str, Any]:
        """Compute all-time, filtered-period, monthly, and savings-goal metrics."""
        target_month = month.strip() if month.strip() else date.today().strftime("%Y-%m")
        month_prefix = f"{target_month}-%"

        with self.db.connection() as conn:
            all_inc = int(
                conn.execute(
                    "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM income WHERE user_id = ?;",
                    (user_id,),
                ).fetchone()["t"]
            )
            all_exp = int(
                conn.execute(
                    "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM expenses WHERE user_id = ?;",
                    (user_id,),
                ).fetchone()["t"]
            )

            m_inc = int(
                conn.execute(
                    "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM income WHERE user_id = ? AND date LIKE ?;",
                    (user_id, month_prefix),
                ).fetchone()["t"]
            )
            m_exp = int(
                conn.execute(
                    "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM expenses WHERE user_id = ? AND date LIKE ?;",
                    (user_id, month_prefix),
                ).fetchone()["t"]
            )

            # Filtered period (defaults to all-time if no start/end provided)
            inc_q = "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM income WHERE user_id = ?"
            exp_q = "SELECT COALESCE(SUM(amount_paisa), 0) AS t FROM expenses WHERE user_id = ?"
            p_params: list[Any] = [user_id]
            if start_date.strip():
                s = validate_date(start_date)
                inc_q += " AND date >= ?"
                exp_q += " AND date >= ?"
                p_params.append(s)
            if end_date.strip():
                e = validate_date(end_date)
                inc_q += " AND date <= ?"
                exp_q += " AND date <= ?"
                p_params.append(e)

            p_inc = int(conn.execute(inc_q + ";", p_params).fetchone()["t"])
            p_exp = int(conn.execute(exp_q + ";", p_params).fetchone()["t"])

            goals_row = conn.execute(
                """
                SELECT COALESCE(SUM(saved_paisa), 0) AS saved_total,
                       COALESCE(SUM(target_paisa), 0) AS target_total
                FROM savings_goals
                WHERE user_id = ?;
                """,
                (user_id,),
            ).fetchone()

        monthly_net = m_inc - m_exp
        period_net = p_inc - p_exp
        return {
            "total_income_paisa": all_inc,
            "total_expenses_paisa": all_exp,
            "current_balance_paisa": all_inc - all_exp,
            "period_income_paisa": p_inc,
            "period_expenses_paisa": p_exp,
            "period_net_savings_paisa": period_net,
            "period_savings_rate_pct": self._calc_savings_rate(period_net, p_inc),
            "monthly_income_paisa": m_inc,
            "monthly_expenses_paisa": m_exp,
            "monthly_net_savings_paisa": monthly_net,
            "monthly_savings_rate_pct": self._calc_savings_rate(monthly_net, m_inc),
            "savings_goals_saved_paisa": int(goals_row["saved_total"]),
            "savings_goals_target_paisa": int(goals_row["target_total"]),
            "month": target_month,
        }

    def get_expense_by_category(
        self,
        user_id: int,
        *,
        start_date: str = "",
        end_date: str = "",
    ) -> list[dict[str, Any]]:
        """Return expense totals grouped by category."""
        return self._group_by_category(user_id, "expenses", start_date=start_date, end_date=end_date)

    def get_income_by_category(
        self,
        user_id: int,
        *,
        start_date: str = "",
        end_date: str = "",
    ) -> list[dict[str, Any]]:
        """Return income totals grouped by category."""
        return self._group_by_category(user_id, "income", start_date=start_date, end_date=end_date)

    def _group_by_category(
        self,
        user_id: int,
        table: str,
        *,
        start_date: str = "",
        end_date: str = "",
    ) -> list[dict[str, Any]]:
        query = f"""
            SELECT c.id AS category_id, c.name AS category_name, c.color AS color,
                   COALESCE(SUM(t.amount_paisa), 0) AS total_paisa,
                   COUNT(t.id) AS tx_count
            FROM {table} t
            JOIN categories c ON c.id = t.category_id
            WHERE t.user_id = ?
        """
        params: list[Any] = [user_id]
        if start_date.strip():
            query += " AND t.date >= ?"
            params.append(validate_date(start_date))
        if end_date.strip():
            query += " AND t.date <= ?"
            params.append(validate_date(end_date))

        query += " GROUP BY c.id, c.name, c.color ORDER BY total_paisa DESC;"

        with self.db.connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_monthly_trends(self, user_id: int, months: int = 6, ref_date: date | None = None) -> list[dict[str, Any]]:
        """Return chronological monthly income, expenses, and net savings for the last N months."""
        anchor = ref_date or date.today()
        month_keys: list[str] = []
        y, m = anchor.year, anchor.month
        for _ in range(months):
            month_keys.append(f"{y:04d}-{m:02d}")
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        month_keys.reverse()

        start_m = month_keys[0]
        with self.db.connection() as conn:
            inc_rows = conn.execute(
                """
                SELECT substr(date, 1, 7) AS ym, COALESCE(SUM(amount_paisa), 0) AS total
                FROM income
                WHERE user_id = ? AND substr(date, 1, 7) >= ?
                GROUP BY ym;
                """,
                (user_id, start_m),
            ).fetchall()
            exp_rows = conn.execute(
                """
                SELECT substr(date, 1, 7) AS ym, COALESCE(SUM(amount_paisa), 0) AS total
                FROM expenses
                WHERE user_id = ? AND substr(date, 1, 7) >= ?
                GROUP BY ym;
                """,
                (user_id, start_m),
            ).fetchall()

        inc_map = {r["ym"]: int(r["total"]) for r in inc_rows}
        exp_map = {r["ym"]: int(r["total"]) for r in exp_rows}

        return [
            {
                "month": ym,
                "income_paisa": inc_map.get(ym, 0),
                "expense_paisa": exp_map.get(ym, 0),
                "net_paisa": inc_map.get(ym, 0) - exp_map.get(ym, 0),
            }
            for ym in month_keys
        ]

    def get_period_report(
        self,
        user_id: int,
        period_type: str = "monthly",
        reference_date: str = "",
    ) -> dict[str, Any]:
        """Generate daily, weekly, monthly, or annual summary + category breakdowns."""
        ref = (
            datetime.strptime(validate_date(reference_date), "%Y-%m-%d").date()
            if reference_date.strip()
            else date.today()
        )

        if period_type == "daily":
            start = end = ref
        elif period_type == "weekly":
            start = ref - timedelta(days=ref.weekday())
            end = start + timedelta(days=6)
        elif period_type == "monthly":
            start = ref.replace(day=1)
            if ref.month == 12:
                end = ref.replace(month=12, day=31)
            else:
                end = ref.replace(month=ref.month + 1, day=1) - timedelta(days=1)
        elif period_type == "annual":
            start = ref.replace(month=1, day=1)
            end = ref.replace(month=12, day=31)
        else:
            raise ValueError("period_type must be 'daily', 'weekly', 'monthly', or 'annual'.")

        start_str = start.strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")

        summary = self.get_dashboard_summary(
            user_id,
            start_date=start_str,
            end_date=end_str,
            month=ref.strftime("%Y-%m"),
        )
        expense_breakdown = self.get_expense_by_category(user_id, start_date=start_str, end_date=end_str)
        income_breakdown = self.get_income_by_category(user_id, start_date=start_str, end_date=end_str)

        return {
            "period_type": period_type,
            "start_date": start_str,
            "end_date": end_str,
            "income_paisa": summary["period_income_paisa"],
            "expenses_paisa": summary["period_expenses_paisa"],
            "net_savings_paisa": summary["period_net_savings_paisa"],
            "savings_rate_pct": summary["period_savings_rate_pct"],
            "savings_goals_saved_paisa": summary["savings_goals_saved_paisa"],
            "savings_goals_target_paisa": summary["savings_goals_target_paisa"],
            "expense_by_category": expense_breakdown,
            "income_by_category": income_breakdown,
        }
