"""Supplier management view with purchase history."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from models.supplier import Supplier
from services.supplier_service import SupplierService
from utils.formatters import format_currency, format_datetime
from utils.validators import ValidationError
from views.theme import Theme
from views.widgets import DataTable, FormDialog, SearchBar


class SupplierFormDialog(FormDialog):
    """Modal dialog for adding or editing a supplier."""

    def __init__(
        self,
        parent: tk.Misc,
        service: SupplierService,
        on_saved: callable,
        supplier: Supplier | None = None,
    ) -> None:
        super().__init__(parent, "Edit Supplier" if supplier else "Add Supplier", width=450, height=360)
        self._service = service
        self._supplier = supplier
        self._on_saved = on_saved

        body = tk.Frame(self, bg=Theme.BG_CARD, padx=20, pady=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        self._company_var = tk.StringVar(value=supplier.company_name if supplier else "")
        self._contact_var = tk.StringVar(value=supplier.contact_person if supplier else "")
        self._phone_var = tk.StringVar(value=supplier.phone if supplier else "")
        self._email_var = tk.StringVar(value=(supplier.email or "") if supplier else "")
        self._addr_var = tk.StringVar(value=supplier.address if supplier else "")

        for idx, (lbl, var) in enumerate([
            ("Company Name *", self._company_var),
            ("Contact Person *", self._contact_var),
            ("Phone *", self._phone_var),
            ("Email", self._email_var),
            ("Address", self._addr_var),
        ]):
            tk.Label(body, text=lbl, bg=Theme.BG_CARD).grid(row=idx, column=0, sticky="w", pady=7)
            ttk.Entry(body, textvariable=var).grid(row=idx, column=1, sticky="ew", padx=(12, 0), pady=7)

        btns = tk.Frame(body, bg=Theme.BG_CARD)
        btns.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        ttk.Button(btns, text="Save", style="Primary.TButton", command=self._save).pack(side="right")
        ttk.Button(btns, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(side="right", padx=(0, 8))

    def _save(self) -> None:
        try:
            if self._supplier and self._supplier.id is not None:
                self._service.update(
                    self._supplier.id,
                    self._company_var.get(),
                    self._contact_var.get(),
                    self._phone_var.get(),
                    self._email_var.get(),
                    self._addr_var.get(),
                )
            else:
                self._service.create(
                    self._company_var.get(),
                    self._contact_var.get(),
                    self._phone_var.get(),
                    self._email_var.get(),
                    self._addr_var.get(),
                )
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)
            return

        self._on_saved()
        self.destroy()


class SupplierView(ttk.Frame):
    """Supplier CRUD and purchase history screen."""

    def __init__(
        self,
        parent: tk.Misc,
        supplier_service: SupplierService,
        currency_symbol: str = "$",
    ) -> None:
        super().__init__(parent)
        self._service = supplier_service
        self._currency = currency_symbol
        self._suppliers: dict[int, Supplier] = {}

        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Supplier Management", style="Title.TLabel").pack(side="left")

        actions = ttk.Frame(header)
        actions.pack(side="right")
        ttk.Button(actions, text="+ Add Supplier", style="Primary.TButton", command=self._add).pack(side="left", padx=(0, 6))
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
                ("company", "Company Name", 200, "w"),
                ("contact", "Contact Person", 160, "w"),
                ("phone", "Phone", 130, "w"),
                ("email", "Email", 180, "w"),
                ("address", "Address", 210, "w"),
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
            text="Supplier Purchase History (Select a supplier above)",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_SUBTITLE,
            anchor="w",
        )
        self._history_lbl.pack(fill="x", pady=(0, 8))

        self._history_table = DataTable(
            history_card,
            columns=[
                ("ref", "Reference #", 180, "w"),
                ("date", "Purchase Date", 150, "w"),
                ("items", "Items", 80, "e"),
                ("total", "Total Amount", 120, "e"),
            ],
            height=6,
        )
        self._history_table.pack(fill="both", expand=True)

    def refresh(self, search: str | None = None) -> None:
        query = search if search is not None else self._search_bar.get_query()
        try:
            suppliers = self._service.get_all(query)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._suppliers = {s.id: s for s in suppliers if s.id is not None}
        self._table.set_rows(
            (str(s.id), (s.company_name, s.contact_person, s.phone, s.email or "-", s.address or "-"), None)
            for s in suppliers
        )
        self._history_table.set_rows([])
        self._history_lbl.config(text="Supplier Purchase History (Select a supplier above)")

    def _load_history(self, iid: str) -> None:
        sup = self._suppliers.get(int(iid))
        if not sup:
            return
        self._history_lbl.config(text=f"Purchase History — {sup.company_name}")
        try:
            rows = self._service.get_purchase_history(int(iid))
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        self._history_table.set_rows(
            (
                str(r["id"]),
                (
                    r["reference_number"],
                    format_datetime(r["purchase_date"]),
                    r["item_count"],
                    format_currency(r["total_amount"], self._currency),
                ),
                None,
            )
            for r in rows
        )

    def _add(self) -> None:
        SupplierFormDialog(self, self._service, on_saved=self.refresh)

    def _edit(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Supplier", "Please select a supplier to edit.", parent=self)
            return
        sup = self._suppliers.get(int(sel))
        if sup:
            SupplierFormDialog(self, self._service, on_saved=self.refresh, supplier=sup)

    def _delete(self) -> None:
        sel = self._table.get_selected_id()
        if not sel:
            messagebox.showinfo("Select Supplier", "Please select a supplier to delete.", parent=self)
            return
        sup = self._suppliers.get(int(sel))
        if not sup:
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete supplier '{sup.company_name}'?", parent=self):
            return
        try:
            self._service.delete(int(sel))
            self.refresh()
        except DatabaseError as exc:
            messagebox.showerror("Delete Failed", str(exc), parent=self)
