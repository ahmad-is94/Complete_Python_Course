"""Executive financial dashboard page with real-time KPIs and Matplotlib charts."""

from __future__ import annotations

from datetime import date, timedelta
from tkinter import ttk
import customtkinter as ctk
from matplotlib.figure import Figure

from config.helpers import format_currency, format_display_date, from_paisa
from ui.components.cards import KpiCard
from ui.components.chart_canvas import ChartCard
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class DashboardPage(ctk.CTkScrollableFrame):
    """Main dashboard displaying KPI cards, 4 analytical charts, and recent transactions."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p

        self._build_header()
        self._build_kpi_rows()
        self._build_charts_grid()
        self._build_recent_table()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 14))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text="Financial Dashboard", font=font_title(), text_color=p["text_primary"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            left,
            text=f"Welcome back, {self.app.current_user.full_name}",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right")

        self.filter_var = ctk.StringVar(value="This Month")
        self.filter_menu = ctk.CTkOptionMenu(
            right,
            values=["This Month", "Last 30 Days", "This Year", "All Time"],
            variable=self.filter_var,
            width=140,
            height=36,
            corner_radius=8,
            command=lambda _v: self.refresh(),
        )
        self.filter_menu.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            right,
            text="+ Add Income",
            height=36,
            corner_radius=8,
            fg_color=p["success"],
            hover_color="#059669",
            command=lambda: self.app.navigate("income"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            right,
            text="+ Add Expense",
            height=36,
            corner_radius=8,
            fg_color=p["danger"],
            hover_color="#DC2626",
            command=lambda: self.app.navigate("expenses"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            right,
            text="Export Report",
            height=36,
            corner_radius=8,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=lambda: self.app.navigate("reports"),
        ).pack(side="left")

    def _build_kpi_rows(self) -> None:
        p = self.palette
        row1 = ctk.CTkFrame(self, fg_color="transparent")
        row1.pack(fill="x", padx=24, pady=(0, 12))
        for i in range(4):
            row1.columnconfigure(i, weight=1, uniform="kpi1")

        self.card_balance = KpiCard(row1, title="Current Balance", value="...", accent_color=p["accent"], theme=self.app.theme)
        self.card_income = KpiCard(row1, title="Total Income", value="...", accent_color=p["success"], theme=self.app.theme)
        self.card_expenses = KpiCard(row1, title="Total Expenses", value="...", accent_color=p["danger"], theme=self.app.theme)
        self.card_savings_rate = KpiCard(row1, title="Monthly Savings Rate", value="...", accent_color=p["info"], theme=self.app.theme)

        self.card_balance.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.card_income.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.card_expenses.grid(row=0, column=2, sticky="ew", padx=(0, 10))
        self.card_savings_rate.grid(row=0, column=3, sticky="ew")

        row2 = ctk.CTkFrame(self, fg_color="transparent")
        row2.pack(fill="x", padx=24, pady=(0, 16))
        for i in range(3):
            row2.columnconfigure(i, weight=1, uniform="kpi2")

        self.card_m_income = KpiCard(row2, title="Monthly Income", value="...", accent_color=p["success"], theme=self.app.theme)
        self.card_m_expenses = KpiCard(row2, title="Monthly Expenses", value="...", accent_color=p["warning"], theme=self.app.theme)
        self.card_goals = KpiCard(row2, title="Savings Goals Progress", value="...", accent_color="#8B5CF6", theme=self.app.theme)

        self.card_m_income.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.card_m_expenses.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.card_goals.grid(row=0, column=2, sticky="ew")

    def _build_charts_grid(self) -> None:
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=24, pady=(0, 16))
        grid.columnconfigure(0, weight=1, uniform="chart")
        grid.columnconfigure(1, weight=1, uniform="chart")

        self.chart_inc_exp = ChartCard(grid, "Income vs Expenses", theme=self.app.theme, height=250)
        self.chart_exp_cat = ChartCard(grid, "Expense Category Distribution", theme=self.app.theme, height=250)
        self.chart_trends = ChartCard(grid, "Monthly Spending Trends (6 Months)", theme=self.app.theme, height=250)
        self.chart_budgets = ChartCard(grid, "Budget Utilization (Current Month)", theme=self.app.theme, height=250)

        self.chart_inc_exp.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 12))
        self.chart_exp_cat.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        self.chart_trends.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.chart_budgets.grid(row=1, column=1, sticky="nsew")

    def _build_recent_table(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(
            self,
            fg_color=p["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=p["border"],
        )
        card.pack(fill="x", padx=24, pady=(0, 24))

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(top, text="Recent Transactions", font=font_heading(), text_color=p["text_primary"]).pack(
            side="left"
        )
        ctk.CTkButton(
            top,
            text="View All →",
            width=95,
            height=30,
            corner_radius=8,
            fg_color="transparent",
            text_color=p["accent"],
            hover_color=p["bg_card_alt"],
            command=lambda: self.app.navigate("transactions"),
        ).pack(side="right")

        cols = ("date", "type", "category", "party", "amount", "description")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=7, style="FinTrack.Treeview")
        self.tree.heading("date", text="Date")
        self.tree.heading("type", text="Type")
        self.tree.heading("category", text="Category")
        self.tree.heading("party", text="Source / Method")
        self.tree.heading("amount", text="Amount")
        self.tree.heading("description", text="Description")

        self.tree.column("date", width=110, anchor="center")
        self.tree.column("type", width=90, anchor="center")
        self.tree.column("category", width=140)
        self.tree.column("party", width=160)
        self.tree.column("amount", width=130, anchor="e")
        self.tree.column("description", width=260)
        self.tree.pack(fill="x", padx=16, pady=(0, 16))

    def _get_date_range(self) -> tuple[str, str]:
        today = date.today()
        choice = self.filter_var.get()
        if choice == "This Month":
            return today.replace(day=1).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        if choice == "Last 30 Days":
            return (today - timedelta(days=29)).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        if choice == "This Year":
            return today.replace(month=1, day=1).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        return "", ""

    def refresh(self) -> None:
        uid = self.app.current_user.id
        cur = self.app.settings.currency
        dfmt = self.app.settings.date_format
        start_d, end_d = self._get_date_range()

        summary = self.app.analytics_service.get_dashboard_summary(uid, start_date=start_d, end_date=end_d)

        self.card_balance.update_data(
            format_currency(summary["current_balance_paisa"], cur),
            "All-time net balance",
        )
        self.card_income.update_data(
            format_currency(summary["period_income_paisa"], cur),
            f"All-time: {format_currency(summary['total_income_paisa'], cur)}",
        )
        self.card_expenses.update_data(
            format_currency(summary["period_expenses_paisa"], cur),
            f"All-time: {format_currency(summary['total_expenses_paisa'], cur)}",
        )
        self.card_savings_rate.update_data(
            f"{summary['monthly_savings_rate_pct']:.1f}%",
            f"Net: {format_currency(summary['monthly_net_savings_paisa'], cur)}",
        )
        self.card_m_income.update_data(
            format_currency(summary["monthly_income_paisa"], cur),
            f"Month: {summary['month']}",
        )
        self.card_m_expenses.update_data(
            format_currency(summary["monthly_expenses_paisa"], cur),
            f"Month: {summary['month']}",
        )
        self.card_goals.update_data(
            format_currency(summary["savings_goals_saved_paisa"], cur),
            f"Target: {format_currency(summary['savings_goals_target_paisa'], cur)}",
        )

        self._render_inc_exp_chart(summary)
        self._render_exp_cat_chart(uid, start_d, end_d)
        self._render_trends_chart(uid)
        self._render_budget_chart(uid, summary["month"])
        self._refresh_recent_table(uid, cur, dfmt)

    def _style_ax(self, fig: Figure, ax) -> None:
        p = self.palette
        fig.patch.set_facecolor(p["bg_card"])
        ax.set_facecolor(p["bg_card"])
        ax.tick_params(colors=p["text_secondary"], labelsize=8.5)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("bottom", "left"):
            ax.spines[spine].set_color(p["border"])

    def _render_inc_exp_chart(self, summary: dict) -> None:
        inc = float(from_paisa(summary["period_income_paisa"]))
        exp = float(from_paisa(summary["period_expenses_paisa"]))
        if inc == 0 and exp == 0:
            self.chart_inc_exp.show_empty("Add income or expenses to compare totals.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        self._style_ax(fig, ax)
        bars = ax.bar(["Income", "Expenses"], [inc, exp], color=[p["success"], p["danger"]], width=0.45)
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h, f"{h:,.0f}", ha="center", va="bottom", color=p["text_primary"], fontsize=8.5)
        fig.tight_layout()
        self.chart_inc_exp.render_figure(fig)

    def _render_exp_cat_chart(self, uid: int, start_d: str, end_d: str) -> None:
        data = self.app.analytics_service.get_expense_by_category(uid, start_date=start_d, end_date=end_d)
        if not data:
            self.chart_exp_cat.show_empty("No expenses recorded for this period.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(p["bg_card"])
        ax.set_facecolor(p["bg_card"])

        labels = [d["category_name"] for d in data[:7]]
        values = [float(from_paisa(d["total_paisa"])) for d in data[:7]]
        colors_list = [d["color"] for d in data[:7]]
        wedges, _, autotexts = ax.pie(
            values,
            labels=labels,
            colors=colors_list,
            autopct="%1.0f%%",
            pctdistance=0.78,
            wedgeprops={"width": 0.45, "edgecolor": p["bg_card"]},
            textprops={"color": p["text_primary"], "fontsize": 8},
        )
        for at in autotexts:
            at.set_color("#FFFFFF")
            at.set_fontsize(7.5)
        fig.tight_layout()
        self.chart_exp_cat.render_figure(fig)

    def _render_trends_chart(self, uid: int) -> None:
        trends = self.app.analytics_service.get_monthly_trends(uid, months=6)
        if not any(t["income_paisa"] or t["expense_paisa"] for t in trends):
            self.chart_trends.show_empty("Monthly trend will appear once transactions exist.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        self._style_ax(fig, ax)

        months = [t["month"][2:] for t in trends]
        inc = [float(from_paisa(t["income_paisa"])) for t in trends]
        exp = [float(from_paisa(t["expense_paisa"])) for t in trends]
        ax.plot(months, inc, marker="o", color=p["success"], linewidth=2, label="Income")
        ax.plot(months, exp, marker="o", color=p["danger"], linewidth=2, label="Expenses")
        ax.legend(frameon=False, labelcolor=p["text_secondary"], fontsize=8)
        fig.tight_layout()
        self.chart_trends.render_figure(fig)

    def _render_budget_chart(self, uid: int, month: str) -> None:
        budgets = self.app.budget_service.list_budgets(uid, month)
        if not budgets:
            self.chart_budgets.show_empty("Set monthly budgets to track utilization here.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        self._style_ax(fig, ax)

        names = [b.category_name[:16] for b in budgets[:6]]
        pcts = [min(b.utilization_pct, 150.0) for b in budgets[:6]]
        bar_colors = [p["danger"] if b.is_exceeded else (p["warning"] if b.utilization_pct >= 75 else p["success"]) for b in budgets[:6]]
        ax.barh(names, pcts, color=bar_colors, height=0.5)
        ax.axvline(100, color=p["danger"], linestyle="--", linewidth=1)
        ax.set_xlabel("Utilization (%)", color=p["text_secondary"], fontsize=8)
        fig.tight_layout()
        self.chart_budgets.render_figure(fig)

    def _refresh_recent_table(self, uid: int, cur: str, dfmt: str) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        rows, _ = self.app.finance_service.list_transactions(uid, limit=10)
        for r in rows:
            sign = "+" if r["tx_type"] == "income" else "-"
            self.tree.insert(
                "",
                "end",
                values=(
                    format_display_date(r["date"], dfmt),
                    r["tx_type"].capitalize(),
                    r["category_name"],
                    r["party_or_method"],
                    f"{sign}{format_currency(r['amount_paisa'], cur)}",
                    r["description"],
                ),
            )
