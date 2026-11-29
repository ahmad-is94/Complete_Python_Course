"""Reports, analytics, export (CSV/Excel/PDF), and SQLite backup/restore page."""

from __future__ import annotations

from datetime import date
from tkinter import filedialog, messagebox
import customtkinter as ctk
from matplotlib.figure import Figure

from config.helpers import ValidationError, format_currency, from_paisa
from ui.components.cards import KpiCard
from ui.components.chart_canvas import ChartCard
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class ReportsPage(ctk.CTkScrollableFrame):
    """Generates Daily/Weekly/Monthly/Annual reports, charts, exports, and DB backups."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p

        self._build_header()
        self._build_controls()
        self._build_kpis()
        self._build_charts()
        self._build_export_backup()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Reports, Analytics & Export", font=font_title(), text_color=p["text_primary"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            hdr,
            text="Analyze daily, weekly, monthly, or annual performance and export records",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_controls(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 14))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(row, text="Report Period:", font=font_small(), text_color=p["text_secondary"]).pack(side="left", padx=(0, 8))
        self.period_var = ctk.StringVar(value="monthly")
        ctk.CTkSegmentedButton(
            row,
            values=["daily", "weekly", "monthly", "annual"],
            variable=self.period_var,
            command=lambda _v: self.refresh(),
        ).pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row, text="Reference Date:", font=font_small(), text_color=p["text_secondary"]).pack(side="left", padx=(0, 8))
        self.ref_entry = ctk.CTkEntry(row, width=130, height=34)
        self.ref_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.ref_entry.pack(side="left", padx=(0, 10))

        ctk.CTkButton(row, text="Generate", width=100, height=34, command=self.refresh).pack(side="left")
        self.range_lbl = ctk.CTkLabel(row, text="", font=font_small(), text_color=p["text_muted"])
        self.range_lbl.pack(side="right")

    def _build_kpis(self) -> None:
        p = self.palette
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 14))
        for i in range(4):
            row.columnconfigure(i, weight=1, uniform="rkpi")

        self.kpi_inc = KpiCard(row, title="Period Income", value="...", accent_color=p["success"], theme=self.app.theme)
        self.kpi_exp = KpiCard(row, title="Period Expenses", value="...", accent_color=p["danger"], theme=self.app.theme)
        self.kpi_net = KpiCard(row, title="Net Savings", value="...", accent_color=p["accent"], theme=self.app.theme)
        self.kpi_rate = KpiCard(row, title="Savings Rate", value="...", accent_color=p["info"], theme=self.app.theme)

        self.kpi_inc.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.kpi_exp.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.kpi_net.grid(row=0, column=2, sticky="ew", padx=(0, 10))
        self.kpi_rate.grid(row=0, column=3, sticky="ew")

    def _build_charts(self) -> None:
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=24, pady=(0, 16))
        grid.columnconfigure(0, weight=1, uniform="rchart")
        grid.columnconfigure(1, weight=1, uniform="rchart")

        self.chart_pie = ChartCard(grid, "Expense Distribution (Pie)", theme=self.app.theme, height=260)
        self.chart_bar = ChartCard(grid, "Income vs Expense by Category (Bar)", theme=self.app.theme, height=260)
        self.chart_line = ChartCard(grid, "Net Savings Trend (6 Months Line)", theme=self.app.theme, height=260)

        self.chart_pie.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 12))
        self.chart_bar.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        self.chart_line.grid(row=1, column=0, columnspan=2, sticky="nsew")

    def _build_export_backup(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 24))

        ctk.CTkLabel(card, text="Export Reports & Database Backup", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 16))

        ctk.CTkButton(row, text="Export CSV", height=38, fg_color=p["accent"], hover_color=p["accent_hover"], command=self._export_csv).pack(
            side="left", padx=(0, 10)
        )
        ctk.CTkButton(row, text="Export Excel (.xlsx)", height=38, fg_color=p["success"], hover_color="#059669", command=self._export_excel).pack(
            side="left", padx=(0, 10)
        )
        ctk.CTkButton(row, text="Export PDF Report", height=38, fg_color="#8B5CF6", hover_color="#7C3AED", command=self._export_pdf).pack(
            side="left", padx=(0, 24)
        )

        ctk.CTkButton(row, text="Backup Database", height=38, fg_color=p["bg_card_alt"], text_color=p["text_primary"], command=self._backup_db).pack(
            side="right"
        )
        ctk.CTkButton(row, text="Restore Backup", height=38, fg_color=p["warning"], text_color="#0F172A", command=self._restore_db).pack(
            side="right", padx=(0, 10)
        )

    def _export_csv(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile="fintrack_transactions.csv")
        if not path:
            return
        self.app.export_service.export_transactions_csv(self.app.current_user.id, path)
        self.app.show_toast("Transactions exported to CSV.", kind="success")

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")], initialfile="fintrack_report.xlsx")
        if not path:
            return
        self.app.export_service.export_report_excel(
            self.app.current_user.id,
            path,
            currency=self.app.settings.currency,
        )
        self.app.show_toast("Report exported to Excel.", kind="success")

    def _export_pdf(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")], initialfile="fintrack_statement.pdf")
        if not path:
            return
        self.app.export_service.export_report_pdf(
            self.app.current_user.id,
            path,
            user_name=self.app.current_user.full_name,
            currency=self.app.settings.currency,
        )
        self.app.show_toast("PDF financial report generated.", kind="success")

    def _backup_db(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db")],
            initialfile=f"fintrack_backup_{date.today().strftime('%Y%m%d')}.db",
        )
        if not path:
            return
        self.app.db.backup_to(path)
        self.app.show_toast("Database backup saved successfully.", kind="success")

    def _restore_db(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("SQLite Database", "*.db"), ("All files", "*.*")])
        if not path:
            return
        if not messagebox.askyesno("Confirm Restore", "Restoring a backup will replace your current database. Continue?"):
            return
        try:
            self.app.db.restore_from(path)
            self.app.show_toast("Database restored! Please log in again.", kind="success")
            self.app.logout()
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")

    def refresh(self) -> None:
        try:
            rep = self.app.analytics_service.get_period_report(
                self.app.current_user.id,
                period_type=self.period_var.get(),
                reference_date=self.ref_entry.get(),
            )
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")
            return

        cur = self.app.settings.currency
        self.range_lbl.configure(text=f"Range: {rep['start_date']} to {rep['end_date']}")
        self.kpi_inc.update_data(format_currency(rep["income_paisa"], cur), f"{rep['period_type'].capitalize()} total")
        self.kpi_exp.update_data(format_currency(rep["expenses_paisa"], cur), f"{rep['period_type'].capitalize()} total")
        self.kpi_net.update_data(format_currency(rep["net_savings_paisa"], cur), "Income - Expenses")
        self.kpi_rate.update_data(f"{rep['savings_rate_pct']:.1f}%", "Net / Income")

        self._render_pie(rep["expense_by_category"])
        self._render_bar(rep["income_by_category"], rep["expense_by_category"])
        self._render_line()

    def _render_pie(self, exp_cats: list[dict]) -> None:
        if not exp_cats:
            self.chart_pie.show_empty("No expenses in selected period.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(p["bg_card"])
        ax.set_facecolor(p["bg_card"])
        ax.pie(
            [float(from_paisa(c["total_paisa"])) for c in exp_cats[:7]],
            labels=[c["category_name"] for c in exp_cats[:7]],
            colors=[c["color"] for c in exp_cats[:7]],
            autopct="%1.1f%%",
            textprops={"color": p["text_primary"], "fontsize": 8},
        )
        fig.tight_layout()
        self.chart_pie.render_figure(fig)

    def _render_bar(self, inc_cats: list[dict], exp_cats: list[dict]) -> None:
        combined = [(c["category_name"], float(from_paisa(c["total_paisa"])), self.palette["success"]) for c in inc_cats[:4]]
        combined += [(c["category_name"], float(from_paisa(c["total_paisa"])), self.palette["danger"]) for c in exp_cats[:5]]
        if not combined:
            self.chart_bar.show_empty("No transactions in selected period.")
            return
        p = self.palette
        fig = Figure(figsize=(5.2, 2.7), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(p["bg_card"])
        ax.set_facecolor(p["bg_card"])
        ax.tick_params(colors=p["text_secondary"], labelsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("bottom", "left"):
            ax.spines[s].set_color(p["border"])

        ax.bar([x[0][:10] for x in combined], [x[1] for x in combined], color=[x[2] for x in combined], width=0.55)
        fig.tight_layout()
        self.chart_bar.render_figure(fig)

    def _render_line(self) -> None:
        trends = self.app.analytics_service.get_monthly_trends(self.app.current_user.id, months=6)
        if not any(t["income_paisa"] or t["expense_paisa"] for t in trends):
            self.chart_line.show_empty("No historical trend data yet.")
            return
        p = self.palette
        fig = Figure(figsize=(10.5, 2.6), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(p["bg_card"])
        ax.set_facecolor(p["bg_card"])
        ax.tick_params(colors=p["text_secondary"], labelsize=8.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("bottom", "left"):
            ax.spines[s].set_color(p["border"])

        months = [t["month"] for t in trends]
        nets = [float(from_paisa(t["net_paisa"])) for t in trends]
        ax.plot(months, nets, marker="o", color=p["accent"], linewidth=2.2, label="Net Savings")
        ax.axhline(0, color=p["border"], linestyle="--", linewidth=1)
        ax.legend(frameon=False, labelcolor=p["text_secondary"], fontsize=8.5)
        fig.tight_layout()
        self.chart_line.render_figure(fig)
