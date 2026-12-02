"""Sales & Invoicing view (POS + Sales History + Printable Invoices)."""

from decimal import Decimal
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser
from database import DatabaseError
from models.customer import Customer
from models.product import Product
from models.user import User
from services.customer_service import CustomerService
from services.product_service import ProductService
from services.sale_service import SaleService
from utils.formatters import format_currency, format_datetime
from utils.invoice_generator import generate_html_invoice
from utils.validators import ValidationError, parse_decimal, parse_int
from views.theme import Theme
from views.widgets import DataTable, SearchBar


class SaleView(ttk.Frame):
    """Create multi-item sales invoices and browse sales history."""

    def __init__(
        self,
        parent: tk.Misc,
        sale_service: SaleService,
        product_service: ProductService,
        customer_service: CustomerService,
        current_user: User,
        invoices_dir: Path,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._sale_service = sale_service
        self._product_service = product_service
        self._customer_service = customer_service
        self._user = current_user
        self._invoices_dir = invoices_dir
        self._currency = currency_symbol

        self._customers: dict[str, Customer] = {}
        self._products: dict[str, Product] = {}
        self._cart: dict[int, dict] = {}

        ttk.Label(self, text="Sales & Invoicing", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill="both", expand=True)

        self._new_sale_tab = ttk.Frame(self._notebook, padding=10)
        self._history_tab = ttk.Frame(self._notebook, padding=10)
        self._notebook.add(self._new_sale_tab, text="New Sales Invoice")
        self._notebook.add(self._history_tab, text="Sales History")

        self._build_new_sale_tab()
        self._build_history_tab()

    def _build_new_sale_tab(self) -> None:
        top_card = tk.Frame(
            self._new_sale_tab,
            bg=Theme.BG_CARD,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        top_card.pack(fill="x", pady=(0, 12))
        top_card.columnconfigure(1, weight=1)
        top_card.columnconfigure(3, weight=1)

        tk.Label(top_card, text="Customer *", bg=Theme.BG_CARD).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        self._customer_var = tk.StringVar()
        self._customer_cb = ttk.Combobox(top_card, textvariable=self._customer_var, state="readonly")
        self._customer_cb.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=6)

        tk.Label(top_card, text="Notes", bg=Theme.BG_CARD).grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        self._notes_var = tk.StringVar()
        ttk.Entry(top_card, textvariable=self._notes_var).grid(row=0, column=3, sticky="ew", pady=6)

        tk.Label(top_card, text="Product *", bg=Theme.BG_CARD).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        self._product_var = tk.StringVar()
        self._product_cb = ttk.Combobox(top_card, textvariable=self._product_var, state="readonly")
        self._product_cb.grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=6)
        self._product_cb.bind("<<ComboboxSelected>>", self._on_product_selected)

        qty_frame = tk.Frame(top_card, bg=Theme.BG_CARD)
        qty_frame.grid(row=1, column=2, columnspan=2, sticky="ew", pady=6)
        tk.Label(qty_frame, text="Qty:", bg=Theme.BG_CARD).pack(side="left", padx=(0, 6))
        self._qty_var = tk.StringVar(value="1")
        ttk.Entry(qty_frame, textvariable=self._qty_var, width=8).pack(side="left", padx=(0, 14))

        self._stock_info_lbl = tk.Label(qty_frame, text="Available: - | Price: -", bg=Theme.BG_CARD, fg=Theme.TEXT_MUTED)
        self._stock_info_lbl.pack(side="left", padx=(0, 12))

        ttk.Button(qty_frame, text="+ Add to Invoice", style="Primary.TButton", command=self._add_to_cart).pack(side="right")

        # Cart Table
        self._cart_table = DataTable(
            self._new_sale_tab,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("name", "Product", 260, "w"),
                ("qty", "Qty", 70, "e"),
                ("price", "Unit Price", 110, "e"),
                ("total", "Line Total", 120, "e"),
            ],
            height=11,
        )
        self._cart_table.pack(fill="both", expand=True, pady=(0, 12))

        # Bottom summary & actions
        bottom = tk.Frame(
            self._new_sale_tab,
            bg=Theme.BG_CARD,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        bottom.pack(fill="x")

        left_btns = tk.Frame(bottom, bg=Theme.BG_CARD)
        left_btns.pack(side="left")
        ttk.Button(left_btns, text="Remove Selected Item", style="Danger.TButton", command=self._remove_selected_item).pack(side="left", padx=(0, 8))
        ttk.Button(left_btns, text="Clear Cart", style="Secondary.TButton", command=self._clear_cart).pack(side="left")

        totals_frame = tk.Frame(bottom, bg=Theme.BG_CARD)
        totals_frame.pack(side="right")

        tk.Label(totals_frame, text="Subtotal:", bg=Theme.BG_CARD, font=Theme.FONT_BODY_BOLD).grid(row=0, column=0, sticky="e", padx=8, pady=2)
        self._subtotal_lbl = tk.Label(totals_frame, text="$0.00", bg=Theme.BG_CARD, font=Theme.FONT_BODY_BOLD)
        self._subtotal_lbl.grid(row=0, column=1, sticky="e", padx=8, pady=2)

        tk.Label(totals_frame, text="Discount:", bg=Theme.BG_CARD).grid(row=1, column=0, sticky="e", padx=8, pady=2)
        self._discount_var = tk.StringVar(value="0.00")
        disc_entry = ttk.Entry(totals_frame, textvariable=self._discount_var, width=12, justify="right")
        disc_entry.grid(row=1, column=1, sticky="e", padx=8, pady=2)
        disc_entry.bind("<KeyRelease>", lambda _e: self._recalculate_totals())

        tk.Label(totals_frame, text="Grand Total:", bg=Theme.BG_CARD, font=Theme.FONT_SUBTITLE, fg=Theme.PRIMARY).grid(row=2, column=0, sticky="e", padx=8, pady=4)
        self._grand_total_lbl = tk.Label(totals_frame, text="$0.00", bg=Theme.BG_CARD, font=Theme.FONT_SUBTITLE, fg=Theme.PRIMARY)
        self._grand_total_lbl.grid(row=2, column=1, sticky="e", padx=8, pady=4)

        ttk.Button(
            totals_frame,
            text="Complete Sale & Generate Invoice",
            style="Success.TButton",
            command=self._complete_sale,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

    def _build_history_tab(self) -> None:
        top = ttk.Frame(self._history_tab)
        top.pack(fill="x", pady=(0, 10))

        self._history_search = SearchBar(top, on_search=lambda q: self._load_history(q))
        self._history_search.pack(side="left")

        ttk.Button(
            top,
            text="Print / Open Invoice",
            style="Primary.TButton",
            command=self._open_selected_invoice,
        ).pack(side="right")

        split = ttk.Frame(self._history_tab)
        split.pack(fill="both", expand=True)
        split.rowconfigure(0, weight=3)
        split.rowconfigure(1, weight=2)
        split.columnconfigure(0, weight=1)

        self._history_table = DataTable(
            split,
            columns=[
                ("invoice", "Invoice #", 180, "w"),
                ("customer", "Customer", 180, "w"),
                ("cashier", "Cashier", 130, "w"),
                ("date", "Sale Date", 140, "w"),
                ("subtotal", "Subtotal", 100, "e"),
                ("discount", "Discount", 90, "e"),
                ("total", "Grand Total", 110, "e"),
            ],
            on_select=self._load_sale_items,
            height=10,
        )
        self._history_table.grid(row=0, column=0, sticky="nsew", pady=(0, 10))

        items_card = tk.Frame(split, bg=Theme.BG_CARD, highlightbackground="#E2E8F0", highlightthickness=1, padx=12, pady=10)
        items_card.grid(row=1, column=0, sticky="nsew")
        tk.Label(items_card, text="Invoice Line Items", bg=Theme.BG_CARD, font=Theme.FONT_SUBTITLE, anchor="w").pack(fill="x", pady=(0, 6))
        self._history_items_table = DataTable(
            items_card,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("product", "Product", 240, "w"),
                ("qty", "Qty", 70, "e"),
                ("price", "Unit Price", 100, "e"),
                ("total", "Line Total", 110, "e"),
            ],
            height=6,
        )
        self._history_items_table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        """Reload customers, products, and sales history."""
        try:
            customers = self._customer_service.get_all()
            products = self._product_service.get_all()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._customers = {f"{c.full_name} ({c.phone})": c for c in customers}
        self._customer_cb["values"] = list(self._customers.keys())
        if self._customers and self._customer_var.get() not in self._customers:
            self._customer_var.set(next(iter(self._customers)))

        self._products = {f"{p.sku} — {p.name}": p for p in products}
        self._product_cb["values"] = list(self._products.keys())
        if self._products and self._product_var.get() not in self._products:
            self._product_var.set(next(iter(self._products)))
        self._on_product_selected()
        self._recalculate_totals()
        self._load_history(self._history_search.get_query())

    def _on_product_selected(self, _event: tk.Event | None = None) -> None:
        prod = self._products.get(self._product_var.get())
        if prod:
            self._stock_info_lbl.config(
                text=f"Available: {prod.stock_quantity} | Price: {format_currency(prod.selling_price, self._currency)}"
            )
        else:
            self._stock_info_lbl.config(text="Available: - | Price: -")

    def _add_to_cart(self) -> None:
        prod = self._products.get(self._product_var.get())
        if not prod or prod.id is None:
            messagebox.showwarning("Select Product", "Please select a product.", parent=self)
            return
        try:
            qty = parse_int(self._qty_var.get(), "Quantity", allow_zero=False)
        except ValidationError as exc:
            messagebox.showwarning("Invalid Quantity", str(exc), parent=self)
            return

        existing_qty = self._cart[prod.id]["quantity"] if prod.id in self._cart else 0
        if existing_qty + qty > prod.stock_quantity:
            messagebox.showwarning(
                "Insufficient Stock",
                f"Only {prod.stock_quantity} unit(s) of '{prod.name}' available in stock.",
                parent=self,
            )
            return

        self._cart[prod.id] = {
            "product_id": prod.id,
            "sku": prod.sku,
            "name": prod.name,
            "quantity": existing_qty + qty,
            "unit_price": prod.selling_price,
        }
        self._qty_var.set("1")
        self._render_cart()

    def _remove_selected_item(self) -> None:
        sel = self._cart_table.get_selected_id()
        if sel and int(sel) in self._cart:
            del self._cart[int(sel)]
            self._render_cart()

    def _clear_cart(self) -> None:
        self._cart.clear()
        self._discount_var.set("0.00")
        self._notes_var.set("")
        self._render_cart()

    def _render_cart(self) -> None:
        rows = []
        for pid, item in self._cart.items():
            line_total = (item["unit_price"] * item["quantity"]).quantize(Decimal("0.01"))
            rows.append(
                (
                    str(pid),
                    (
                        item["sku"],
                        item["name"],
                        item["quantity"],
                        format_currency(item["unit_price"], self._currency),
                        format_currency(line_total, self._currency),
                    ),
                    None,
                )
            )
        self._cart_table.set_rows(rows)
        self._recalculate_totals()

    def _recalculate_totals(self) -> None:
        subtotal = sum(
            (item["unit_price"] * item["quantity"] for item in self._cart.values()),
            Decimal("0.00"),
        ).quantize(Decimal("0.01"))
        try:
            discount = parse_decimal(self._discount_var.get() or "0", "Discount", allow_zero=True)
        except ValidationError:
            discount = Decimal("0.00")
        grand_total = max(Decimal("0.00"), subtotal - discount).quantize(Decimal("0.01"))
        self._subtotal_lbl.config(text=format_currency(subtotal, self._currency))
        self._grand_total_lbl.config(text=format_currency(grand_total, self._currency))

    def _complete_sale(self) -> None:
        customer = self._customers.get(self._customer_var.get())
        if not customer or customer.id is None:
            messagebox.showwarning("Select Customer", "Please select a customer.", parent=self)
            return
        if not self._cart:
            messagebox.showwarning("Empty Cart", "Please add at least one product to the invoice.", parent=self)
            return

        try:
            sale = self._sale_service.create_sale(
                customer_id=customer.id,
                user_id=self._user.id,
                items=list(self._cart.values()),
                discount=self._discount_var.get() or "0.00",
                notes=self._notes_var.get(),
            )
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Sale Failed", str(exc), parent=self)
            return

        invoice_path = generate_html_invoice(sale, self._invoices_dir, self._currency)
        self._clear_cart()
        self.refresh()

        if messagebox.askyesno(
            "Sale Completed",
            f"Invoice {sale.invoice_number} saved!\n\nOpen printable invoice in browser?",
            parent=self,
        ):
            webbrowser.open(invoice_path.as_uri())

    def _load_history(self, search: str = "") -> None:
        try:
            sales = self._sale_service.get_all(search)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._history_table.set_rows(
            (
                str(s.id),
                (
                    s.invoice_number,
                    s.customer_name,
                    s.user_name or "System",
                    format_datetime(s.sale_date),
                    format_currency(s.subtotal, self._currency),
                    format_currency(s.discount, self._currency),
                    format_currency(s.grand_total, self._currency),
                ),
                None,
            )
            for s in sales
        )
        self._history_items_table.set_rows([])

    def _load_sale_items(self, iid: str) -> None:
        try:
            sale = self._sale_service.get_sale_by_id(int(iid))
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return
        if not sale:
            return

        self._history_items_table.set_rows(
            (
                str(idx),
                (
                    item.product_sku,
                    item.product_name,
                    item.quantity,
                    format_currency(item.unit_price, self._currency),
                    format_currency(item.line_total, self._currency),
                ),
                None,
            )
            for idx, item in enumerate(sale.items)
        )

    def _open_selected_invoice(self) -> None:
        sel = self._history_table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Invoice", "Please select a sales invoice from the table.", parent=self)
            return
        sale = self._sale_service.get_sale_by_id(int(sel))
        if sale:
            path = generate_html_invoice(sale, self._invoices_dir, self._currency)
            webbrowser.open(path.as_uri())
