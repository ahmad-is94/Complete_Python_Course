"""Main application shell with sidebar navigation and view switching."""

import tkinter as tk
from tkinter import ttk
from database import DatabaseManager
from models.user import User
from services.category_service import CategoryService
from services.customer_service import CustomerService
from services.dashboard_service import DashboardService
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.report_service import ReportService
from services.sale_service import SaleService
from services.supplier_service import SupplierService
from utils.config import AppConfig
from views.customer_view import CustomerView
from views.dashboard_view import DashboardView
from views.product_view import ProductView
from views.purchase_view import PurchaseView
from views.report_view import ReportView
from views.sale_view import SaleView
from views.supplier_view import SupplierView
from views.theme import Theme


class MainWindow(tk.Frame):
    """Main workspace with sidebar navigation and dynamic content views."""

    def __init__(
        self,
        parent: tk.Misc,
        db: DatabaseManager,
        config: AppConfig,
        current_user: User,
        on_logout: callable,
    ) -> None:
        super().__init__(parent, bg=Theme.BG_CANVAS)
        self._on_logout = on_logout

        # Instantiate services
        dashboard_srv = DashboardService(db)
        category_srv = CategoryService(db)
        product_srv = ProductService(db)
        customer_srv = CustomerService(db)
        supplier_srv = SupplierService(db)
        sale_srv = SaleService(db)
        purchase_srv = PurchaseService(db)
        report_srv = ReportService(db)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Sidebar
        sidebar = tk.Frame(self, bg=Theme.BG_SIDEBAR, width=230)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)

        brand = tk.Frame(sidebar, bg=Theme.BG_SIDEBAR, padx=18, pady=20)
        brand.pack(fill="x")
        tk.Label(
            brand,
            text="Smart Inventory",
            bg=Theme.BG_SIDEBAR,
            fg="#FFFFFF",
            font=(Theme.FONT_FAMILY, 15, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand,
            text="Sales & Stock Suite",
            bg=Theme.BG_SIDEBAR,
            fg="#94A3B8",
            font=Theme.FONT_SMALL,
            anchor="w",
        ).pack(fill="x")

        tk.Frame(sidebar, bg="#1E293B", height=1).pack(fill="x", padx=12, pady=(0, 10))

        # Content area
        self._content = ttk.Frame(self, padding=20)
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.rowconfigure(0, weight=1)
        self._content.columnconfigure(0, weight=1)

        # Views
        self._views: dict[str, ttk.Frame] = {
            "dashboard": DashboardView(self._content, dashboard_srv, config.currency_symbol),
            "products": ProductView(self._content, product_srv, category_srv, config.currency_symbol),
            "customers": CustomerView(self._content, customer_srv, config.currency_symbol),
            "suppliers": SupplierView(self._content, supplier_srv, config.currency_symbol),
            "sales": SaleView(
                self._content,
                sale_srv,
                product_srv,
                customer_srv,
                current_user,
                config.invoices_dir,
                config.currency_symbol,
            ),
            "purchases": PurchaseView(
                self._content,
                purchase_srv,
                product_srv,
                supplier_srv,
                current_user,
                config.currency_symbol,
            ),
            "reports": ReportView(self._content, report_srv, config.currency_symbol),
        }

        nav_items = [
            ("dashboard", "Dashboard"),
            ("products", "Products & Stock"),
            ("customers", "Customers"),
            ("suppliers", "Suppliers"),
            ("sales", "Sales & Invoices"),
            ("purchases", "Purchases"),
            ("reports", "Reports & Profit"),
        ]

        self._nav_buttons: dict[str, tk.Button] = {}
        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                bg=Theme.BG_SIDEBAR,
                fg=Theme.TEXT_LIGHT,
                activebackground=Theme.BG_SIDEBAR_HOVER,
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                anchor="w",
                padx=16,
                pady=11,
                font=Theme.FONT_BODY_BOLD,
                cursor="hand2",
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav_buttons[key] = btn

        # Footer with user badge & logout
        footer = tk.Frame(sidebar, bg="#1E293B", padx=16, pady=14)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text=current_user.full_name,
            bg="#1E293B",
            fg="#FFFFFF",
            font=Theme.FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            footer,
            text=f"Role: {current_user.role.title()}",
            bg="#1E293B",
            fg="#94A3B8",
            font=Theme.FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        tk.Button(
            footer,
            text="Sign Out",
            bg="#334155",
            fg="#FFFFFF",
            activebackground=Theme.DANGER,
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self._on_logout,
        ).pack(fill="x")

        self.show_view("dashboard")

    def show_view(self, key: str) -> None:
        """Switch the active content view and refresh its data."""
        for name, btn in self._nav_buttons.items():
            btn.config(bg=Theme.BG_SIDEBAR_ACTIVE if name == key else Theme.BG_SIDEBAR)

        for name, frame in self._views.items():
            if name == key:
                frame.grid(row=0, column=0, sticky="nsew")
                if hasattr(frame, "refresh"):
                    frame.refresh()
            else:
                frame.grid_forget()
