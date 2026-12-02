"""Customer management view with purchase history."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from models.customer import Customer
from services.customer_service import CustomerService
from utils.formatters import format_currency, format_datetime
from utils.validators import ValidationError
from views.theme import Theme
from views.widgets import DataTable, FormDialog, SearchBar


class CustomerFormDialog(FormDialog):
    """Modal dialog for adding or editing a customer."""

    def __init__(
        self,
        parent: tk.Misc,
        service: CustomerService,
        on_saved: callable,
        customer: Customer | None = None,
    ) -> None:
        super().__init__(parent, "Edit Customer" if customer else "Add Customer", width=440, height=320)
        self._service = service
        self._customer = customer
        self._on_saved = on_saved

        body = tk.Frame(self, bg=Theme.BG_CARD, padx=20, pady=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        self._name_var = tk.StringVar(value=customer.full_name if customer else "")
        self._phone_var = tk.StringVar(value=customer.phone if customer else "")
        self._email_var = tk.StringVar(value=(customer.email or "") if customer else "")
        self._addr_var = tk.StringVar(value=customer.address if customer else "")

        for idx, (lbl, var) in enumerate([
            ("Full Name *", self._name_var),
            ("Phone *", self._phone_var),
            ("Email", self._email_var),
            ("Address", self._addr_var),
        ]):
            tk.Label(body, text=lbl, bg=Theme.BG_CARD).grid(row=idx, column=0, sticky="w", pady=8)
            ttk.Entry(body, textvariable=var).grid(row=idx, column=1, sticky="ew", padx=(12, 0), pady=8)

        btns = tk.Frame(body, bg=Theme.BG_CARD)
        btns.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        ttk.Button(btns, text="Save", style="Primary.TButton", command=self._save).pack(side="right")
        ttk.Button(btns, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(side="right", padx=(0, 8))

    def _save(self) -> None:
        try:
            if self._customer and self._customer.id is not None:
                self._service.update(
                    self._customer.id,
                    self._name_var.get(),
                    self._phone_var.get(),
                    self._email_var.get(),
                    self._addr_var.get(),
                )
            else:
                self._service.create(
                    self._name_var.get(),
                    self._phone_var.get(),
                    self._email_var.get(),
                    self._addr_var.get(),
                )
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)
            return

        self._on_saved()
        self.destroy()


class CustomerView(ttk.Frame):
    """Customer CRUD and purchase history screen."""

    def __init__(
        self,
        parent: tk.Misc,
        customer_service: CustomerService,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._service = customer_service
        self._currency = currency_symbol
        self._customers: dict[int, Customer] = {}

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Customer Management", style="Title.TLabel").pack(side="left")

        actions = ttk.Frame(header)
        actions.pack(side="right")
        ttk.Button(actions, text="+ Add Customer", style="Primary.TButton", command=self._add).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Edit", style="Secondary.TButton", command=self._edit).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Delete", style="Danger.TButton", command=self._delete).pack(side="left")

        self._search_bar = SearchBar(self, on_search=lambda q: self.refresh(q))
        self._search_bar.pack(fill="x", pady=(0, 10))

        split = ttk.Frame(self)
        split.pack(fill="both", expand=True)
        split.rowconfigure(0, weight=3)
        split.rowconfigure(1, weight=2)
        split.columnconfigure(0, weight=1)

        self._table = DataTable(
            split,
            columns=[
                ("name", "Full Name", 200, "w"),
                ("phone", "Phone", 140, "w"),
                ("email", "Email", 200, "w"),
                ("address", "Address", 260, "w"),
            ],
            on_select=self._load_history,
            on_double_click=lambda _iid: self._edit(),
            height=11,
        )
        self._table.grid(row=0, column=0, sticky="nsew", pady=(0, 12))

        history_card = tk.Frame(split, bg=Theme.BG_CARD, highlightbackground="#E2E8F0", highlightthickness=1, padx=14, pady=10)
        history_card.grid(row=1, column=0, sticky="nsew")
        self._history_lbl = tk.Label(
            history_card,
            text="Customer Purchase History (Select a customer above)",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_SUBTITLE,
            anchor="w",
        )
        self._history_lbl.pack(fill="x", pady=(0, 8))

        self._history_table = DataTable(
            history_card,
            columns=[
                ("invoice", "Invoice #", 170, "w"),
                ("date", "Sale Date", 140, "w"),
                ("items", "Items", 70, "e"),
                ("discount", "Discount", 90, "e"),
                ("total", "Grand Total", 110, "e"),
            ],
            height=6,
        )
        self._history_table.pack(fill="both", expand=True)

    def refresh(self, search: str | None = None) -> None:
        query = search if search is not None else self._search_bar.get_query()
        try:
            customers = self._service.get_all(query)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._customers = {c.id: c for c in customers if c.id is not None}
        self._table.set_rows(
            (str(c.id), (c.full_name, c.phone, c.email or "-", c.address or "-"), None)
            for c in customers
        )
        self._history_table.set_rows([])
        self._history_lbl.config(text="Customer Purchase History (Select a customer above)")

    def _load_history(self, iid: str) -> None:
        cust = self._customers.get(int(iid))
        if not cust:
            return
        self._history_lbl.config(text=f"Purchase History — {cust.full_name}")
        try:
            rows = self._service.get_purchase_history(int(iid))
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._history_table.set_rows(
            (
                str(r["id"]),
                (
                    r["invoice_number"],
                    format_datetime(r["sale_date"]),
                    r["item_count"],
                    format_currency(r["discount"], self._currency),
                    format_currency(r["grand_total"], self._currency),
                ),
                None,
            )
            for r in rows
        )

    def _add(self) -> None:
        CustomerFormDialog(self, self._service, on_saved=self.refresh)

    def _edit(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Customer", "Please select a customer to edit.", parent=self)
            return
        cust = self._customers.get(int(sel))
        if cust:
            CustomerFormDialog(self, self._service, on_saved=self.refresh, customer=cust)

    def _delete(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Customer", "Please select a customer to delete.", parent=self)
            return
        cust = self._customers.get(int(sel))
        if not cust:
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete customer '{cust.full_name}'?", parent=self):
            return
        try:
            self._service.delete(int(sel))
            self.refresh()
        except DatabaseError as exc:
            messagebox.showerror("Delete Failed", str(exc), parent=self)
