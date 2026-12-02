"""Reports & Analytics view (Daily/Weekly/Monthly Sales, Profit, Best-Sellers, Low-Stock, Customer Summary)."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from services.report_service import ReportService
from utils.formatters import format_currency, format_datetime
from views.theme import Theme
from views.widgets import DataTable, KpiCard


class ReportView(ttk.Frame):
    """Business reports and profit analytics screen."""

    def __init__(
        self,
        parent: tk.Misc,
        report_service: ReportService,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._service = report_service
        self._currency = currency_symbol

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Reports & Profit Analytics", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="Refresh Reports", style="Secondary.TButton", command=self.refresh).pack(side="right")

        # Overall financial KPIs
        kpi_row = ttk.Frame(self)
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1, uniform="rkpi")

        self._kpi_invoices = KpiCard(kpi_row, "ALL-TIME INVOICES", Theme.PRIMARY)
        self._kpi_revenue = KpiCard(kpi_row, "ALL-TIME REVENUE", Theme.SUCCESS)
        self._kpi_cost = KpiCard(kpi_row, "COST OF GOODS SOLD", Theme.WARNING)
        self._kpi_profit = KpiCard(kpi_row, "GROSS PROFIT", "#059669")

        for idx, card in enumerate([self._kpi_invoices, self._kpi_revenue, self._kpi_cost, self._kpi_profit]):
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        # Tab 1: Period Sales & Profit
        sales_tab = ttk.Frame(notebook, padding=10)
        notebook.add(sales_tab, text="Sales & Profit (Daily / Weekly / Monthly)")

        ctrl = ttk.Frame(sales_tab)
        ctrl.pack(fill="x", pady=(0, 10))
        ttk.Label(ctrl, text="Report Period:").pack(side="left", padx=(0, 8))
        self._period_var = tk.StringVar(value="daily")
        for label, val in [("Daily (30d)", "daily"), ("Weekly (90d)", "weekly"), ("Monthly (12m)", "monthly")]:
            ttk.Radiobutton(
                ctrl,
                text=label,
                variable=self._period_var,
                value=val,
                command=self._load_period_report,
            ).pack(side="left", padx=6)

        self._period_table = DataTable(
            sales_tab,
            columns=[
                ("period", "Period", 160, "w"),
                ("invoices", "Invoices", 100, "e"),
                ("revenue", "Total Revenue", 150, "e"),
                ("cost", "COGS", 150, "e"),
                ("profit", "Gross Profit", 150, "e"),
            ],
            height=14,
        )
        self._period_table.pack(fill="both", expand=True)

        # Tab 2: Best-Selling Products
        best_tab = ttk.Frame(notebook, padding=10)
        notebook.add(best_tab, text="Best-Selling Products")
        self._best_table = DataTable(
            best_tab,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("name", "Product", 240, "w"),
                ("category", "Category", 140, "w"),
                ("units", "Units Sold", 100, "e"),
                ("revenue", "Revenue", 130, "e"),
                ("profit", "Profit", 130, "e"),
            ],
            height=15,
        )
        self._best_table.pack(fill="both", expand=True)

        # Tab 3: Low-Stock Products
        low_tab = ttk.Frame(notebook, padding=10)
        notebook.add(low_tab, text="Low-Stock Products")
        self._low_table = DataTable(
            low_tab,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("name", "Product", 240, "w"),
                ("category", "Category", 140, "w"),
                ("stock", "Stock", 80, "e"),
                ("min_alert", "Min Alert", 90, "e"),
                ("cost", "Purchase Price", 110, "e"),
                ("price", "Selling Price", 110, "e"),
            ],
            height=15,
        )
        self._low_table.pack(fill="both", expand=True)

        # Tab 4: Customer Sales History
        cust_tab = ttk.Frame(notebook, padding=10)
        notebook.add(cust_tab, text="Customer Sales Summary")
        self._cust_table = DataTable(
            cust_tab,
            columns=[
                ("name", "Customer", 220, "w"),
                ("phone", "Phone", 150, "w"),
                ("orders", "Total Orders", 110, "e"),
                ("spent", "Total Spent", 140, "e"),
                ("last", "Last Purchase", 160, "w"),
            ],
            height=15,
        )
        self._cust_table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        """Reload all report tabs from MySQL."""
        try:
            fin = self._service.get_overall_financials()
            best = self._service.get_best_selling_products()
            low = self._service.get_low_stock_products()
            cust = self._service.get_customer_sales_summary()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._kpi_invoices.set_value(f"{int(fin['total_invoices']):,}")
        self._kpi_revenue.set_value(format_currency(fin["total_revenue"], self._currency))
        self._kpi_cost.set_value(format_currency(fin["total_cost"], self._currency))
        self._kpi_profit.set_value(format_currency(fin["total_profit"], self._currency))

        self._load_period_report()

        self._best_table.set_rows(
            (
                str(idx),
                (
                    r["sku"],
                    r["product_name"],
                    r["category_name"],
                    r["units_sold"],
                    format_currency(r["revenue"], self._currency),
                    format_currency(r["profit"], self._currency),
                ),
                None,
            )
            for idx, r in enumerate(best)
        )

        self._low_table.set_rows(
            (
                str(idx),
                (
                    r["sku"],
                    r["product_name"],
                    r["category_name"],
                    r["stock_quantity"],
                    r["min_stock_alert"],
                    format_currency(r["purchase_price"], self._currency),
                    format_currency(r["selling_price"], self._currency),
                ),
                "low_stock",
            )
            for idx, r in enumerate(low)
        )

        self._cust_table.set_rows(
            (
                str(idx),
                (
                    r["full_name"],
                    r["phone"],
                    r["total_orders"],
                    format_currency(r["total_spent"], self._currency),
                    format_datetime(r["last_purchase_date"]),
                ),
                None,
            )
            for idx, r in enumerate(cust)
        )

    def _load_period_report(self) -> None:
        try:
            rows = self._service.get_sales_summary(self._period_var.get())
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._period_table.set_rows(
            (
                str(idx),
                (
                    r["period_label"],
                    r["invoice_count"],
                    format_currency(r["total_revenue"], self._currency),
                    format_currency(r["total_cost"], self._currency),
                    format_currency(r["gross_profit"], self._currency),
                ),
                None,
            )
            for idx, r in enumerate(rows)
        )
