"""Purchase & Stock-In view."""

from decimal import Decimal
import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from models.product import Product
from models.supplier import Supplier
from models.user import User
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.supplier_service import SupplierService
from utils.formatters import format_currency, format_datetime
from utils.validators import ValidationError, parse_decimal, parse_int
from views.theme import Theme
from views.widgets import DataTable, SearchBar


class PurchaseView(ttk.Frame):
    """Record supplier purchases (stock-in) and view purchase history."""

    def __init__(
        self,
        parent: tk.Misc,
        purchase_service: PurchaseService,
        product_service: ProductService,
        supplier_service: SupplierService,
        current_user: User,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._purchase_service = purchase_service
        self._product_service = product_service
        self._supplier_service = supplier_service
        self._user = current_user
        self._currency = currency_symbol

        self._suppliers: dict[str, Supplier] = {}
        self._products: dict[str, Product] = {}
        self._items: dict[int, dict] = {}

        ttk.Label(self, text="Purchase Management (Stock In)", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill="both", expand=True)

        self._new_tab = ttk.Frame(self._notebook, padding=10)
        self._history_tab = ttk.Frame(self._notebook, padding=10)
        self._notebook.add(self._new_tab, text="Record New Purchase")
        self._notebook.add(self._history_tab, text="Purchase History")

        self._build_new_tab()
        self._build_history_tab()

    def _build_new_tab(self) -> None:
        top_card = tk.Frame(
            self._new_tab,
            bg=Theme.BG_CARD,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        top_card.pack(fill="x", pady=(0, 12))
        top_card.columnconfigure(1, weight=1)
        top_card.columnconfigure(3, weight=1)

        tk.Label(top_card, text="Supplier *", bg=Theme.BG_CARD).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        self._supplier_var = tk.StringVar()
        self._supplier_cb = ttk.Combobox(top_card, textvariable=self._supplier_var, state="readonly")
        self._supplier_cb.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=6)

        tk.Label(top_card, text="Notes", bg=Theme.BG_CARD).grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        self._notes_var = tk.StringVar()
        ttk.Entry(top_card, textvariable=self._notes_var).grid(row=0, column=3, sticky="ew", pady=6)

        tk.Label(top_card, text="Product *", bg=Theme.BG_CARD).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        self._product_var = tk.StringVar()
        self._product_cb = ttk.Combobox(top_card, textvariable=self._product_var, state="readonly")
        self._product_cb.grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=6)
        self._product_cb.bind("<<ComboboxSelected>>", self._on_product_selected)

        entry_bar = tk.Frame(top_card, bg=Theme.BG_CARD)
        entry_bar.grid(row=1, column=2, columnspan=2, sticky="ew", pady=6)

        tk.Label(entry_bar, text="Qty:", bg=Theme.BG_CARD).pack(side="left", padx=(0, 4))
        self._qty_var = tk.StringVar(value="10")
        ttk.Entry(entry_bar, textvariable=self._qty_var, width=8).pack(side="left", padx=(0, 12))

        tk.Label(entry_bar, text="Unit Cost:", bg=Theme.BG_CARD).pack(side="left", padx=(0, 4))
        self._cost_var = tk.StringVar(value="0.00")
        ttk.Entry(entry_bar, textvariable=self._cost_var, width=10).pack(side="left", padx=(0, 12))

        ttk.Button(entry_bar, text="+ Add Product", style="Primary.TButton", command=self._add_item).pack(side="right")

        self._cart_table = DataTable(
            self._new_tab,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("name", "Product", 260, "w"),
                ("qty", "Qty", 80, "e"),
                ("cost", "Unit Cost", 110, "e"),
                ("total", "Line Total", 120, "e"),
            ],
            height=11,
        )
        self._cart_table.pack(fill="both", expand=True, pady=(0, 12))

        bottom = tk.Frame(
            self._new_tab,
            bg=Theme.BG_CARD,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        bottom.pack(fill="x")

        left_btns = tk.Frame(bottom, bg=Theme.BG_CARD)
        left_btns.pack(side="left")
        ttk.Button(left_btns, text="Remove Selected", style="Danger.TButton", command=self._remove_item).pack(side="left", padx=(0, 8))
        ttk.Button(left_btns, text="Clear List", style="Secondary.TButton", command=self._clear_items).pack(side="left")

        right_box = tk.Frame(bottom, bg=Theme.BG_CARD)
        right_box.pack(side="right")
        self._total_lbl = tk.Label(right_box, text="Total: $0.00", bg=Theme.BG_CARD, fg=Theme.PRIMARY, font=Theme.FONT_SUBTITLE)
        self._total_lbl.pack(side="left", padx=(0, 16))
        ttk.Button(right_box, text="Complete Purchase (Update Stock)", style="Success.TButton", command=self._complete_purchase).pack(side="left")

    def _build_history_tab(self) -> None:
        self._history_search = SearchBar(self._history_tab, on_search=lambda q: self._load_history(q))
        self._history_search.pack(fill="x", pady=(0, 10))

        split = ttk.Frame(self._history_tab)
        split.pack(fill="both", expand=True)
        split.rowconfigure(0, weight=3)
        split.rowconfigure(1, weight=2)
        split.columnconfigure(0, weight=1)

        self._history_table = DataTable(
            split,
            columns=[
                ("ref", "Reference #", 180, "w"),
                ("supplier", "Supplier", 220, "w"),
                ("user", "Recorded By", 140, "w"),
                ("date", "Purchase Date", 150, "w"),
                ("total", "Total Amount", 120, "e"),
            ],
            on_select=self._load_purchase_items,
            height=10,
        )
        self._history_table.grid(row=0, column=0, sticky="nsew", pady=(0, 10))

        items_card = tk.Frame(split, bg=Theme.BG_CARD, highlightbackground="#E2E8F0", highlightthickness=1, padx=12, pady=10)
        items_card.grid(row=1, column=0, sticky="nsew")
        tk.Label(items_card, text="Purchase Line Items", bg=Theme.BG_CARD, font=Theme.FONT_SUBTITLE, anchor="w").pack(fill="x", pady=(0, 6))
        self._history_items_table = DataTable(
            items_card,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("product", "Product", 240, "w"),
                ("qty", "Qty", 70, "e"),
                ("cost", "Unit Cost", 100, "e"),
                ("total", "Line Total", 110, "e"),
            ],
            height=6,
        )
        self._history_items_table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        try:
            suppliers = self._supplier_service.get_all()
            products = self._product_service.get_all()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._suppliers = {s.company_name: s for s in suppliers}
        self._supplier_cb["values"] = list(self._suppliers.keys())
        if self._suppliers and self._supplier_var.get() not in self._suppliers:
            self._supplier_var.set(next(iter(self._suppliers)))

        self._products = {f"{p.sku} — {p.name}": p for p in products}
        self._product_cb["values"] = list(self._products.keys())
        if self._products and self._product_var.get() not in self._products:
            self._product_var.set(next(iter(self._products)))
        self._on_product_selected()
        self._load_history(self._history_search.get_query())

    def _on_product_selected(self, _event: tk.Event | None = None) -> None:
        prod = self._products.get(self._product_var.get())
        if prod:
            self._cost_var.set(f"{prod.purchase_price:.2f}")

    def _add_item(self) -> None:
        prod = self._products.get(self._product_var.get())
        if not prod or prod.id is None:
            messagebox.showwarning("Select Product", "Please select a product.", parent=self)
            return
        try:
            qty = parse_int(self._qty_var.get(), "Quantity", allow_zero=False)
            cost = parse_decimal(self._cost_var.get(), "Unit Cost", allow_zero=True)
        except ValidationError as exc:
            messagebox.showwarning("Validation Error", str(exc), parent=self)
            return

        existing_qty = self._items[prod.id]["quantity"] if prod.id in self._items else 0
        self._items[prod.id] = {
            "product_id": prod.id,
            "sku": prod.sku,
            "name": prod.name,
            "quantity": existing_qty + qty,
            "unit_cost": cost,
        }
        self._render_items()

    def _remove_item(self) -> None:
        sel = self._cart_table.get_selected_id()
        if sel and int(sel) in self._items:
            del self._items[int(sel)]
            self._render_items()

    def _clear_items(self) -> None:
        self._items.clear()
        self._notes_var.set("")
        self._render_items()

    def _render_items(self) -> None:
        rows = []
        total = Decimal("0.00")
        for pid, item in self._items.items():
            line_total = (item["unit_cost"] * item["quantity"]).quantize(Decimal("0.01"))
            total += line_total
            rows.append(
                (
                    str(pid),
                    (
                        item["sku"],
                        item["name"],
                        item["quantity"],
                        format_currency(item["unit_cost"], self._currency),
                        format_currency(line_total, self._currency),
                    ),
                    None,
                )
            )
        self._cart_table.set_rows(rows)
        self._total_lbl.config(text=f"Total: {format_currency(total, self._currency)}")

    def _complete_purchase(self) -> None:
        supplier = self._suppliers.get(self._supplier_var.get())
        if not supplier or supplier.id is None:
            messagebox.showwarning("Select Supplier", "Please select a supplier.", parent=self)
            return
        if not self._items:
            messagebox.showwarning("Empty List", "Please add at least one product.", parent=self)
            return

        try:
            purchase = self._purchase_service.create_purchase(
                supplier_id=supplier.id,
                user_id=self._user.id,
                items=list(self._items.values()),
                notes=self._notes_var.get(),
            )
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Purchase Failed", str(exc), parent=self)
            return

        self._clear_items()
        self.refresh()
        messagebox.showinfo(
            "Purchase Recorded",
            f"Purchase {purchase.reference_number} recorded and product stock updated!",
            parent=self,
        )

    def _load_history(self, search: str = "") -> None:
        try:
            purchases = self._purchase_service.get_all(search)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._history_table.set_rows(
            (
                str(p.id),
                (
                    p.reference_number,
                    p.supplier_name,
                    p.user_name or "System",
                    format_datetime(p.purchase_date),
                    format_currency(p.total_amount, self._currency),
                ),
                None,
            )
            for p in purchases
        )
        self._history_items_table.set_rows([])

    def _load_purchase_items(self, iid: str) -> None:
        try:
            purchase = self._purchase_service.get_purchase_by_id(int(iid))
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return
        if not purchase:
            return

        self._history_items_table.set_rows(
            (
                str(idx),
                (
                    item.product_sku,
                    item.product_name,
                    item.quantity,
                    format_currency(item.unit_cost, self._currency),
                    format_currency(item.line_total, self._currency),
                ),
                None,
            )
            for idx, item in enumerate(purchase.items)
        )
