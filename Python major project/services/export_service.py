"""Export service for CSV, Excel (.xlsx), and PDF financial reports."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config.helpers import format_currency, from_paisa
from database.connection import DatabaseManager
from services.analytics_service import AnalyticsService
from services.budget_service import BudgetService
from services.finance_service import FinanceService


class ExportService:
    """Exports user financial records and reports to CSV, Excel, and PDF."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.finance = FinanceService(db)
        self.analytics = AnalyticsService(db)
        self.budgets = BudgetService(db)

    def export_transactions_csv(
        self,
        user_id: int,
        dest_path: Path | str,
        *,
        tx_type: str = "all",
        start_date: str = "",
        end_date: str = "",
    ) -> Path:
        """Export filtered transactions to a UTF-8 CSV file."""
        rows, _ = self.finance.list_transactions(
            user_id,
            tx_type=tx_type,
            start_date=start_date,
            end_date=end_date,
        )
        out = Path(dest_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        with out.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(["ID", "Type", "Date", "Category", "Source / Payment Method", "Amount", "Description"])
            for r in rows:
                writer.writerow(
                    [
                        r["id"],
                        r["tx_type"].capitalize(),
                        r["date"],
                        r["category_name"],
                        r["party_or_method"],
                        f"{from_paisa(r['amount_paisa']):.2f}",
                        r["description"],
                    ]
                )
        return out

    def export_report_excel(
        self,
        user_id: int,
        dest_path: Path | str,
        *,
        start_date: str = "",
        end_date: str = "",
        currency: str = "PKR",
        month: str = "",
    ) -> Path:
        """Export Summary, Income, Expenses, and Budgets to a multi-sheet Excel workbook."""
        out = Path(dest_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        summary = self.analytics.get_dashboard_summary(
            user_id, start_date=start_date, end_date=end_date, month=month
        )
        incomes = self.finance.list_income(user_id, start_date=start_date, end_date=end_date)
        expenses = self.finance.list_expenses(user_id, start_date=start_date, end_date=end_date)
        budgets = self.budgets.list_budgets(user_id, summary["month"])

        summary_df = pd.DataFrame(
            [
                {"Metric": "Total Income (All-Time)", "Value": format_currency(summary["total_income_paisa"], currency)},
                {"Metric": "Total Expenses (All-Time)", "Value": format_currency(summary["total_expenses_paisa"], currency)},
                {"Metric": "Current Balance", "Value": format_currency(summary["current_balance_paisa"], currency)},
                {"Metric": "Period Income", "Value": format_currency(summary["period_income_paisa"], currency)},
                {"Metric": "Period Expenses", "Value": format_currency(summary["period_expenses_paisa"], currency)},
                {"Metric": "Period Net Savings", "Value": format_currency(summary["period_net_savings_paisa"], currency)},
                {"Metric": "Period Savings Rate (%)", "Value": f"{summary['period_savings_rate_pct']:.2f}%"},
                {"Metric": "Savings Goals Saved", "Value": format_currency(summary["savings_goals_saved_paisa"], currency)},
            ]
        )

        income_df = pd.DataFrame(
            [
                {
                    "ID": i.id,
                    "Date": i.date,
                    "Category": i.category_name,
                    "Source": i.source,
                    "Amount": float(i.amount_decimal),
                    "Description": i.description,
                }
                for i in incomes
            ]
            or [{"ID": "", "Date": "", "Category": "", "Source": "", "Amount": 0.0, "Description": "No records"}]
        )

        expense_df = pd.DataFrame(
            [
                {
                    "ID": e.id,
                    "Date": e.date,
                    "Category": e.category_name,
                    "Payment Method": e.payment_method,
                    "Amount": float(e.amount_decimal),
                    "Description": e.description,
                }
                for e in expenses
            ]
            or [{"ID": "", "Date": "", "Category": "", "Payment Method": "", "Amount": 0.0, "Description": "No records"}]
        )

        budget_df = pd.DataFrame(
            [
                {
                    "Month": b.month,
                    "Category": b.category_name,
                    "Limit": float(from_paisa(b.limit_paisa)),
                    "Spent": float(from_paisa(b.spent_paisa)),
                    "Remaining": float(from_paisa(b.remaining_paisa)),
                    "Utilization (%)": b.utilization_pct,
                }
                for b in budgets
            ]
            or [{"Month": summary["month"], "Category": "No budgets set", "Limit": 0.0, "Spent": 0.0, "Remaining": 0.0, "Utilization (%)": 0.0}]
        )

        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            summary_df.to_excel(writer, sheet_name="Summary", index=False)
            income_df.to_excel(writer, sheet_name="Income", index=False)
            expense_df.to_excel(writer, sheet_name="Expenses", index=False)
            budget_df.to_excel(writer, sheet_name="Budgets", index=False)

        return out

    def export_report_pdf(
        self,
        user_id: int,
        dest_path: Path | str,
        *,
        user_name: str,
        start_date: str = "",
        end_date: str = "",
        currency: str = "PKR",
    ) -> Path:
        """Generate a clean PDF financial statement using ReportLab."""
        out = Path(dest_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        summary = self.analytics.get_dashboard_summary(user_id, start_date=start_date, end_date=end_date)
        exp_cats = self.analytics.get_expense_by_category(user_id, start_date=start_date, end_date=end_date)
        txs, _ = self.finance.list_transactions(user_id, start_date=start_date, end_date=end_date, limit=30)

        doc = SimpleDocTemplate(
            str(out),
            pagesize=A4,
            rightMargin=16 * mm,
            leftMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
        )
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("FinTrack — Personal Financial Report", styles["Title"]))
        period_label = f"{start_date or 'All-Time'} to {end_date or 'Present'}"
        elements.append(
            Paragraph(
                f"Account Holder: <b>{user_name}</b> &nbsp;|&nbsp; Period: <b>{period_label}</b> &nbsp;|&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 10))

        # Summary Table
        elements.append(Paragraph("Financial Summary", styles["Heading2"]))
        summary_data = [
            ["Metric", "Amount"],
            ["Current Balance (All-Time)", format_currency(summary["current_balance_paisa"], currency)],
            ["Period Income", format_currency(summary["period_income_paisa"], currency)],
            ["Period Expenses", format_currency(summary["period_expenses_paisa"], currency)],
            ["Period Net Savings", format_currency(summary["period_net_savings_paisa"], currency)],
            ["Period Savings Rate", f"{summary['period_savings_rate_pct']:.2f}%"],
            ["Savings Goals Total Saved", format_currency(summary["savings_goals_saved_paisa"], currency)],
        ]
        t_summary = Table(summary_data, colWidths=[95 * mm, 75 * mm])
        t_summary.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(t_summary)
        elements.append(Spacer(1, 12))

        # Expense by Category
        elements.append(Paragraph("Expense Breakdown by Category", styles["Heading2"]))
        cat_data = [["Category", "Transactions", "Total"]]
        if exp_cats:
            for c in exp_cats:
                cat_data.append(
                    [c["category_name"], str(c["tx_count"]), format_currency(c["total_paisa"], currency)]
                )
        else:
            cat_data.append(["No expenses recorded", "0", format_currency(0, currency)])

        t_cat = Table(cat_data, colWidths=[80 * mm, 35 * mm, 55 * mm])
        t_cat.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(t_cat)
        elements.append(Spacer(1, 12))

        # Recent Transactions
        elements.append(Paragraph("Recent Transactions (Up to 30)", styles["Heading2"]))
        tx_data = [["Date", "Type", "Category", "Source / Method", "Amount"]]
        if txs:
            for tx in txs:
                tx_data.append(
                    [
                        tx["date"],
                        tx["tx_type"].capitalize(),
                        tx["category_name"],
                        tx["party_or_method"][:22],
                        format_currency(tx["amount_paisa"], currency),
                    ]
                )
        else:
            tx_data.append(["-", "-", "No transactions", "-", format_currency(0, currency)])

        t_tx = Table(tx_data, colWidths=[26 * mm, 22 * mm, 38 * mm, 44 * mm, 40 * mm])
        t_tx.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(t_tx)

        doc.build(elements)
        return out
