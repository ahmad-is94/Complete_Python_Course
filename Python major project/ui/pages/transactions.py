"""Unified transaction history page with search, filters, sorting, and pagination."""

from __future__ import annotations

from tkinter import messagebox, ttk
import customtkinter as ctk

from config.helpers import NotFoundError, ValidationError, format_currency, format_display_date
from ui.styles.theme import font_body, font_small, font_title, get_palette

PAGE_SIZE = 25


class TransactionsPage(ctk.CTkScrollableFrame):
    """Searchable, filterable, paginated table of all income and expense transactions."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p
        self.page_index = 0
        self.total_count = 0
        self._cat_map: dict[str, int] = {}

        self._build_header()
        self._build_filters_and_table()
        self._load_categories()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Transaction History", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Unified ledger of all income and expense records",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_filters_and_table(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.pack(fill="x", padx=18, pady=(14, 10))

        self.search_entry = ctk.CTkEntry(bar, width=180, height=34, placeholder_text="Search...")
        self.search_entry.pack(side="left", padx=(0, 8))

        self.type_var = ctk.StringVar(value="All Types")
        ctk.CTkOptionMenu(
            bar,
            width=115,
            height=34,
            variable=self.type_var,
            values=["All Types", "Income", "Expense"],
            command=lambda _v: self._apply_filters(),
        ).pack(side="left", padx=(0, 8))

        self.cat_var = ctk.StringVar(value="All Categories")
        self.cat_menu = ctk.CTkOptionMenu(bar, width=140, height=34, variable=self.cat_var, values=["All Categories"])
        self.cat_menu.pack(side="left", padx=(0, 8))

        self.start_entry = ctk.CTkEntry(bar, width=110, height=34, placeholder_text="From YYYY-MM-DD")
        self.start_entry.pack(side="left", padx=(0, 8))

        self.end_entry = ctk.CTkEntry(bar, width=110, height=34, placeholder_text="To YYYY-MM-DD")
        self.end_entry.pack(side="left", padx=(0, 8))

        self.sort_var = ctk.StringVar(value="Newest First")
        ctk.CTkOptionMenu(
            bar,
            width=130,
            height=34,
            variable=self.sort_var,
            values=["Newest First", "Oldest First", "Highest Amount", "Lowest Amount", "Category A-Z"],
            command=lambda _v: self._apply_filters(),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(bar, text="Apply", width=70, height=34, command=self._apply_filters).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            bar,
            text="Reset",
            width=65,
            height=34,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            command=self._reset_filters,
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Delete",
            width=80,
            height=34,
            fg_color=p["danger"],
            hover_color="#B91C1C",
            command=self._delete_selected,
        ).pack(side="right")

        cols = ("id", "type", "date", "category", "party", "amount", "description")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=16, style="FinTrack.Treeview")
        for col, text, w, anc in [
            ("id", "ID", 60, "center"),
            ("type", "Type", 90, "center"),
            ("date", "Date", 110, "center"),
            ("category", "Category", 150, "w"),
            ("party", "Source / Method", 170, "w"),
            ("amount", "Amount", 140, "e"),
            ("description", "Description", 280, "w"),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=w, anchor=anc)
        self.tree.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        # Pagination footer
        pag = ctk.CTkFrame(card, fg_color="transparent")
        pag.pack(fill="x", padx=18, pady=(0, 14))
        self.page_lbl = ctk.CTkLabel(pag, text="Page 1", font=font_small(), text_color=p["text_secondary"])
        self.page_lbl.pack(side="left")

        ctk.CTkButton(pag, text="Next →", width=80, height=30, command=self._next_page).pack(side="right")
        ctk.CTkButton(pag, text="← Prev", width=80, height=30, command=self._prev_page).pack(side="right", padx=(0, 8))

    def _load_categories(self) -> None:
        cats = self.app.finance_service.list_categories(self.app.current_user.id)
        self._cat_map = {f"{c.name} ({c.type})": c.id for c in cats}
        vals = ["All Categories"] + list(self._cat_map.keys())
        self.cat_menu.configure(values=vals)
        if self.cat_var.get() not in vals:
            self.cat_var.set("All Categories")

    def _apply_filters(self) -> None:
        self.page_index = 0
        self.refresh()

    def _reset_filters(self) -> None:
        self.search_entry.delete(0, "end")
        self.type_var.set("All Types")
        self.cat_var.set("All Categories")
        self.start_entry.delete(0, "end")
        self.end_entry.delete(0, "end")
        self.sort_var.set("Newest First")
        self.page_index = 0
        self.refresh()

    def _prev_page(self) -> None:
        if self.page_index > 0:
            self.page_index -= 1
            self.refresh()

    def _next_page(self) -> None:
        if (self.page_index + 1) * PAGE_SIZE < self.total_count:
            self.page_index += 1
            self.refresh()

    def _delete_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_toast("Select a transaction to delete.", kind="warning")
            return
        vals = self.tree.item(sel[0], "values")
        tx_id = int(vals[0])
        tx_type = str(vals[1]).lower()
        if not messagebox.askyesno("Confirm Delete", f"Delete {tx_type} record #{tx_id}?"):
            return
        try:
            if tx_type == "income":
                self.app.finance_service.delete_income(self.app.current_user.id, tx_id)
            else:
                self.app.finance_service.delete_expense(self.app.current_user.id, tx_id)
            self.app.show_toast("Transaction deleted.", kind="success")
            self.refresh()
        except NotFoundError as exc:
            self.app.show_toast(str(exc), kind="error")

    def refresh(self) -> None:
        self._load_categories()
        for item in self.tree.get_children():
            self.tree.delete(item)

        type_map = {"All Types": "all", "Income": "income", "Expense": "expense"}
        sort_map = {
            "Newest First": "date_desc",
            "Oldest First": "date_asc",
            "Highest Amount": "amount_desc",
            "Lowest Amount": "amount_asc",
            "Category A-Z": "category_asc",
        }
        cat_id = self._cat_map.get(self.cat_var.get()) if self.cat_var.get() != "All Categories" else None

        try:
            rows, total = self.app.finance_service.list_transactions(
                self.app.current_user.id,
                search=self.search_entry.get(),
                tx_type=type_map.get(self.type_var.get(), "all"),
                category_id=cat_id,
                start_date=self.start_entry.get(),
                end_date=self.end_entry.get(),
                sort_by=sort_map.get(self.sort_var.get(), "date_desc"),
                limit=PAGE_SIZE,
                offset=self.page_index * PAGE_SIZE,
            )
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")
            return

        self.total_count = total
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        self.page_lbl.configure(text=f"Page {self.page_index + 1} of {total_pages}  ({total} records)")

        cur = self.app.settings.currency
        dfmt = self.app.settings.date_format
        for r in rows:
            sign = "+" if r["tx_type"] == "income" else "-"
            self.tree.insert(
                "",
                "end",
                values=(
                    r["id"],
                    r["tx_type"].capitalize(),
                    format_display_date(r["date"], dfmt),
                    r["category_name"],
                    r["party_or_method"],
                    f"{sign}{format_currency(r['amount_paisa'], cur)}",
                    r["description"],
                ),
            )
