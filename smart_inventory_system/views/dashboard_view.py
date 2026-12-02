"""Dashboard view displaying live KPIs, low-stock alerts, and recent transactions."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from services.dashboard_service import DashboardService
from utils.formatters import format_currency, format_datetime
from views.theme import Theme
from views.widgets import DataTable, KpiCard


class DashboardView(ttk.Frame):
    """Main executive dashboard."""

    def __init__(
        self,
        parent: tk.Misc,
        dashboard_service: DashboardService,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._service = dashboard_service
        self._currency = currency_symbol

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="Dashboard Overview", style="Title.TLabel").pack(side="left")
        ttk.Button(
            header,
            text="Refresh",
            style="Secondary.TButton",
            command=self.refresh,
        ).pack(side="right")

        # KPI Cards Grid (3x2)
        kpi_frame = ttk.Frame(self)
        kpi_frame.pack(fill="x", pady=(0, 16))
        for col in range(3):
            kpi_frame.columnconfigure(col, weight=1, uniform="kpi")

        self._card_products = KpiCard(kpi_frame, "TOTAL PRODUCTS", Theme.PRIMARY)
        self._card_customers = KpiCard(kpi_frame, "TOTAL CUSTOMERS", "#0EA5E9")
        self._card_suppliers = KpiCard(kpi_frame, "TOTAL SUPPLIERS", "#8B5CF6")
        self._card_sales = KpiCard(kpi_frame, "TOTAL SALES INVOICES", Theme.SUCCESS)
        self._card_revenue = KpiCard(kpi_frame, "TOTAL REVENUE", "#059669")
        self._card_low_stock = KpiCard(kpi_frame, "LOW-STOCK ALERTS", Theme.DANGER)

        cards = [
            self._card_products,
            self._card_customers,
            self._card_suppliers,
            self._card_sales,
            self._card_revenue,
            self._card_low_stock,
        ]
        for idx, card in enumerate(cards):
            r, c = divmod(idx, 3)
            card.grid(row=r, column=c, sticky="nsew", padx=(0 if c == 0 else 8, 0), pady=(0, 10))

        # Lower split: Low-Stock Alerts & Recent Transactions
        split = ttk.Frame(self)
        split.pack(fill="both", expand=True)
        split.columnconfigure(0, weight=1)
        split.columnconfigure(1, weight=1)
        split.rowconfigure(0, weight=1)

        left_card = tk.Frame(split, bg=Theme.BG_CARD, highlightbackground="#E2E8F0", highlightthickness=1, padx=14, pady=12)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(
            left_card,
            text="Low-Stock Alerts",
            bg=Theme.BG_CARD,
            fg=Theme.DANGER,
            font=Theme.FONT_SUBTITLE,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        self._low_stock_table = DataTable(
            left_card,
            columns=[
                ("sku", "SKU", 90, "w"),
                ("name", "Product", 170, "w"),
                ("stock", "Stock", 65, "e"),
                ("min", "Min Alert", 75, "e"),
            ],
            height=10,
        )
        self._low_stock_table.pack(fill="both", expand=True)

        right_card = tk.Frame(split, bg=Theme.BG_CARD, highlightbackground="#E2E8F0", highlightthickness=1, padx=14, pady=12)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(
            right_card,
            text="Recent Transactions",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_SUBTITLE,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        self._tx_table = DataTable(
            right_card,
            columns=[
                ("type", "Type", 75, "w"),
                ("ref", "Reference", 130, "w"),
                ("party", "Customer / Supplier", 140, "w"),
                ("amount", "Amount", 90, "e"),
                ("date", "Date", 120, "w"),
            ],
            height=10,
        )
        self._tx_table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        """Reload all dashboard KPIs and tables from the database."""
        try:
            stats = self._service.get_stats()
            low_stock = self._service.get_low_stock_products()
            recent_tx = self._service.get_recent_transactions()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._card_products.set_value(f"{stats.total_products:,}")
        self._card_customers.set_value(f"{stats.total_customers:,}")
        self._card_suppliers.set_value(f"{stats.total_suppliers:,}")
        self._card_sales.set_value(f"{stats.total_sales:,}")
        self._card_revenue.set_value(format_currency(stats.total_revenue, self._currency))
        self._card_low_stock.set_value(f"{stats.low_stock_count:,}")

        self._low_stock_table.set_rows(
            (str(p.id), (p.sku, p.name, p.stock_quantity, p.min_stock_alert), "low_stock")
            for p in low_stock
        )
        self._tx_table.set_rows(
            (
                f"{idx}",
                (
                    tx["tx_type"],
                    tx["reference"],
                    tx["party_name"],
                    format_currency(tx["amount"], self._currency),
                    format_datetime(tx["tx_date"]),
                ),
                None,
            )
            for idx, tx in enumerate(recent_tx)
        )
