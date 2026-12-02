"""Product & Category management views."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from models.category import Category
from models.product import Product
from services.category_service import CategoryService
from services.product_service import ProductService
from utils.formatters import format_currency
from utils.validators import ValidationError
from views.theme import Theme
from views.widgets import DataTable, FormDialog, SearchBar


class CategoryManagerDialog(FormDialog):
    """Modal dialog to add, edit, and delete product categories."""

    def __init__(self, parent: tk.Misc, category_service: CategoryService, on_change: callable) -> None:
        super().__init__(parent, "Manage Categories", width=520, height=420)
        self._service = category_service
        self._on_change = on_change
        self._categories: dict[int, Category] = {}

        body = tk.Frame(self, bg=Theme.BG_CARD, padx=16, pady=14)
        body.pack(fill="both", expand=True)

        self._table = DataTable(
            body,
            columns=[("name", "Category Name", 180, "w"), ("desc", "Description", 280, "w")],
            height=9,
            on_select=self._on_row_select,
        )
        self._table.pack(fill="both", expand=True, pady=(0, 12))

        form = tk.Frame(body, bg=Theme.BG_CARD)
        form.pack(fill="x", pady=(0, 10))
        form.columnconfigure(1, weight=1)

        tk.Label(form, text="Name:", bg=Theme.BG_CARD).grid(row=0, column=0, sticky="w", pady=4)
        self._name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self._name_var).grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)

        tk.Label(form, text="Description:", bg=Theme.BG_CARD).grid(row=1, column=0, sticky="w", pady=4)
        self._desc_var = tk.StringVar()
        ttk.Entry(form, textvariable=self._desc_var).grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=4)

        btns = tk.Frame(body, bg=Theme.BG_CARD)
        btns.pack(fill="x")
        ttk.Button(btns, text="Add New", style="Success.TButton", command=self._add).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Update Selected", style="Primary.TButton", command=self._update).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Delete Selected", style="Danger.TButton", command=self._delete).pack(side="left")
        ttk.Button(btns, text="Close", style="Secondary.TButton", command=self.destroy).pack(side="right")

        self._reload()

    def _reload(self) -> None:
        cats = self._service.get_all()
        self._categories = {c.id: c for c in cats if c.id is not None}
        self._table.set_rows((str(c.id), (c.name, c.description), None) for c in cats)

    def _on_row_select(self, iid: str) -> None:
        cat = self._categories.get(int(iid))
        if cat:
            self._name_var.set(cat.name)
            self._desc_var.set(cat.description)

    def _add(self) -> None:
        try:
            self._service.create(self._name_var.get(), self._desc_var.get())
            self._name_var.set("")
            self._desc_var.set("")
            self._reload()
            self._on_change()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def _update(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Category", "Please select a category to update.", parent=self)
            return
        try:
            self._service.update(int(sel), self._name_var.get(), self._desc_var.get())
            self._reload()
            self._on_change()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def _delete(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Category", "Please select a category to delete.", parent=self)
            return
        if not messagebox.askyesno("Confirm Delete", "Delete the selected category?", parent=self):
            return
        try:
            self._service.delete(int(sel))
            self._name_var.set("")
            self._desc_var.set("")
            self._reload()
            self._on_change()
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc), parent=self)


class ProductFormDialog(FormDialog):
    """Modal dialog for adding or editing a product."""

    def __init__(
        self,
        parent: tk.Misc,
        product_service: ProductService,
        categories: list[Category],
        on_saved: callable,
        product: Product | None = None,
    ) -> None:
        title = "Edit Product" if product else "Add Product"
        super().__init__(parent, title, width=480, height=470)
        self._service = product_service
        self._product = product
        self._on_saved = on_saved
        self._cat_map = {c.name: c.id for c in categories if c.id is not None}

        body = tk.Frame(self, bg=Theme.BG_CARD, padx=20, pady=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        self._sku_var = tk.StringVar(value=product.sku if product else "")
        self._name_var = tk.StringVar(value=product.name if product else "")
        self._cat_var = tk.StringVar(
            value=product.category_name if product else (categories[0].name if categories else "")
        )
        self._purchase_var = tk.StringVar(value=str(product.purchase_price) if product else "0.00")
        self._selling_var = tk.StringVar(value=str(product.selling_price) if product else "0.00")
        self._stock_var = tk.StringVar(value=str(product.stock_quantity) if product else "0")
        self._min_var = tk.StringVar(value=str(product.min_stock_alert) if product else "5")
        self._desc_var = tk.StringVar(value=product.description if product else "")

        fields = [
            ("SKU *", self._sku_var, "entry"),
            ("Product Name *", self._name_var, "entry"),
            ("Category *", self._cat_var, "combo"),
            ("Purchase Price *", self._purchase_var, "entry"),
            ("Selling Price *", self._selling_var, "entry"),
            ("Stock Quantity *", self._stock_var, "entry"),
            ("Min Stock Alert *", self._min_var, "entry"),
            ("Description", self._desc_var, "entry"),
        ]
        for row_idx, (label, var, kind) in enumerate(fields):
            tk.Label(body, text=label, bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY).grid(
                row=row_idx, column=0, sticky="w", pady=6
            )
            if kind == "combo":
                cb = ttk.Combobox(body, textvariable=var, values=list(self._cat_map.keys()), state="readonly")
                cb.grid(row=row_idx, column=1, sticky="ew", padx=(12, 0), pady=6)
            else:
                ttk.Entry(body, textvariable=var).grid(row=row_idx, column=1, sticky="ew", padx=(12, 0), pady=6)

        btns = tk.Frame(body, bg=Theme.BG_CARD)
        btns.grid(row=len(fields), column=0, columnspan=2, sticky="ew", pady=(16, 0))
        ttk.Button(btns, text="Save Product", style="Primary.TButton", command=self._save).pack(side="right")
        ttk.Button(btns, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(side="right", padx=(0, 8))

    def _save(self) -> None:
        cat_id = self._cat_map.get(self._cat_var.get())
        if not cat_id:
            messagebox.showwarning("Validation Error", "Please select a valid category.", parent=self)
            return
        try:
            if self._product and self._product.id is not None:
                self._service.update(
                    self._product.id,
                    self._sku_var.get(),
                    self._name_var.get(),
                    cat_id,
                    self._purchase_var.get(),
                    self._selling_var.get(),
                    self._stock_var.get(),
                    self._min_var.get(),
                    self._desc_var.get(),
                )
            else:
                self._service.create(
                    self._sku_var.get(),
                    self._name_var.get(),
                    cat_id,
                    self._purchase_var.get(),
                    self._selling_var.get(),
                    self._stock_var.get(),
                    self._min_var.get(),
                    self._desc_var.get(),
                )
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)
            return

        self._on_saved()
        self.destroy()


class ProductView(ttk.Frame):
    """Product management screen."""

    def __init__(
        self,
        parent: tk.Misc,
        product_service: ProductService,
        category_service: CategoryService,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._product_service = product_service
        self._category_service = category_service
        self._currency = currency_symbol
        self._products: dict[int, Product] = {}

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Product Management", style="Title.TLabel").pack(side="left")

        actions = ttk.Frame(header)
        actions.pack(side="right")
        ttk.Button(actions, text="Categories", style="Secondary.TButton", command=self._open_categories).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="+ Add Product", style="Primary.TButton", command=self._add_product).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Edit", style="Secondary.TButton", command=self._edit_product).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Delete", style="Danger.TButton", command=self._delete_product).pack(side="left")

        self._search_bar = SearchBar(self, on_search=lambda q: self.refresh(q))
        self._search_bar.pack(fill="x", pady=(0, 10))

        self._table = DataTable(
            self,
            columns=[
                ("sku", "SKU", 110, "w"),
                ("name", "Product Name", 230, "w"),
                ("category", "Category", 140, "w"),
                ("purchase", "Purchase Price", 110, "e"),
                ("selling", "Selling Price", 110, "e"),
                ("stock", "Stock", 80, "e"),
                ("min_alert", "Min Alert", 85, "e"),
            ],
            on_double_click=lambda _iid: self._edit_product(),
            height=18,
        )
        self._table.pack(fill="both", expand=True)

    def refresh(self, search: str | None = None) -> None:
        """Reload product rows from the database."""
        query = search if search is not None else self._search_bar.get_query()
        try:
            items = self._product_service.get_all(query)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._products = {p.id: p for p in items if p.id is not None}
        self._table.set_rows(
            (
                str(p.id),
                (
                    p.sku,
                    p.name,
                    p.category_name,
                    format_currency(p.purchase_price, self._currency),
                    format_currency(p.selling_price, self._currency),
                    p.stock_quantity,
                    p.min_stock_alert,
                ),
                "low_stock" if p.is_low_stock else None,
            )
            for p in items
        )

    def _open_categories(self) -> None:
        CategoryManagerDialog(self, self._category_service, on_change=self.refresh)

    def _add_product(self) -> None:
        categories = self._category_service.get_all()
        if not categories:
            messagebox.showwarning("No Categories", "Please create at least one category first.", parent=self)
            return
        ProductFormDialog(self, self._product_service, categories, on_saved=self.refresh)

    def _edit_product(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Product", "Please select a product to edit.", parent=self)
            return
        product = self._products.get(int(sel))
        categories = self._category_service.get_all()
        if product:
            ProductFormDialog(self, self._product_service, categories, on_saved=self.refresh, product=product)

    def _delete_product(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Product", "Please select a product to delete.", parent=self)
            return
        product = self._products.get(int(sel))
        if not product:
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete product '{product.name}'?", parent=self):
            return
        try:
            self._product_service.delete(int(sel))
            self.refresh()
        except DatabaseError as exc:
            messagebox.showerror("Delete Failed", str(exc), parent=self)
