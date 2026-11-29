"""Income management page: Add, Edit, Delete, Search, and Filter income records."""

from __future__ import annotations

from datetime import date
from tkinter import messagebox, ttk
import customtkinter as ctk

from config.helpers import NotFoundError, ValidationError, format_currency, format_display_date
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class IncomePage(ctk.CTkScrollableFrame):
    """CRUD and filtering interface for user income records."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p
        self.editing_id: int | None = None
        self._cat_map: dict[str, int] = {}

        self._build_header()
        self._build_form()
        self._build_filters_and_table()
        self._load_categories()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Income Management", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Record, edit, search, and filter all your income streams",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_form(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 16))

        self.form_title = ctk.CTkLabel(card, text="Add New Income", font=font_heading(), text_color=p["text_primary"])
        self.form_title.pack(anchor="w", padx=18, pady=(14, 10))

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=18, pady=(0, 10))
        for i in range(5):
            grid.columnconfigure(i, weight=1)

        ctk.CTkLabel(grid, text="Amount", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.amount_entry = ctk.CTkEntry(grid, height=38, placeholder_text="e.g. 85000")
        self.amount_entry.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(grid, text="Source", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.source_entry = ctk.CTkEntry(grid, height=38, placeholder_text="e.g. Acme Corp")
        self.source_entry.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkLabel(grid, text="Category", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=2, sticky="w", padx=4)
        self.cat_var = ctk.StringVar()
        self.cat_menu = ctk.CTkOptionMenu(grid, height=38, variable=self.cat_var, values=["Salary"])
        self.cat_menu.grid(row=1, column=2, sticky="ew", padx=4)

        ctk.CTkLabel(grid, text="Date (YYYY-MM-DD)", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=3, sticky="w", padx=4)
        self.date_entry = ctk.CTkEntry(grid, height=38)
        self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=1, column=3, sticky="ew", padx=4)

        ctk.CTkLabel(grid, text="Description", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=4, sticky="w", padx=4)
        self.desc_entry = ctk.CTkEntry(grid, height=38, placeholder_text="Optional note")
        self.desc_entry.grid(row=1, column=4, sticky="ew", padx=4)

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(4, 14))

        self.save_btn = ctk.CTkButton(
            btn_row,
            text="Save Income",
            height=36,
            corner_radius=8,
            fg_color=p["success"],
            hover_color="#059669",
            command=self._save_income,
        )
        self.save_btn.pack(side="left", padx=(0, 8))

        self.cancel_btn = ctk.CTkButton(
            btn_row,
            text="Clear / Cancel",
            height=36,
            corner_radius=8,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            hover_color=p["border"],
            command=self._reset_form,
        )
        self.cancel_btn.pack(side="left")

    def _build_filters_and_table(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.pack(fill="x", padx=18, pady=(14, 10))

        self.search_entry = ctk.CTkEntry(bar, width=220, height=34, placeholder_text="Search source or note...")
        self.search_entry.pack(side="left", padx=(0, 8))

        self.source_filter = ctk.CTkEntry(bar, width=150, height=34, placeholder_text="Filter by source...")
        self.source_filter.pack(side="left", padx=(0, 8))

        self.start_filter = ctk.CTkEntry(bar, width=120, height=34, placeholder_text="From YYYY-MM-DD")
        self.start_filter.pack(side="left", padx=(0, 8))

        self.end_filter = ctk.CTkEntry(bar, width=120, height=34, placeholder_text="To YYYY-MM-DD")
        self.end_filter.pack(side="left", padx=(0, 8))

        ctk.CTkButton(bar, text="Apply", width=80, height=34, command=self.refresh).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            bar,
            text="Reset",
            width=70,
            height=34,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            command=self._reset_filters,
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Delete Selected",
            width=120,
            height=34,
            fg_color=p["danger"],
            hover_color="#B91C1C",
            command=self._delete_selected,
        ).pack(side="right")

        ctk.CTkButton(
            bar,
            text="Edit Selected",
            width=110,
            height=34,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._edit_selected,
        ).pack(side="right", padx=(0, 8))

        cols = ("id", "date", "category", "source", "amount", "description")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=12, style="FinTrack.Treeview")
        for col, text, w, anc in [
            ("id", "ID", 60, "center"),
            ("date", "Date", 110, "center"),
            ("category", "Category", 150, "w"),
            ("source", "Source", 180, "w"),
            ("amount", "Amount", 140, "e"),
            ("description", "Description", 300, "w"),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=w, anchor=anc)
        self.tree.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.tree.bind("<Double-1>", lambda _e: self._edit_selected())

    def _load_categories(self) -> None:
        cats = self.app.finance_service.list_categories(self.app.current_user.id, "income")
        self._cat_map = {c.name: c.id for c in cats}
        names = list(self._cat_map.keys()) or ["Salary"]
        self.cat_menu.configure(values=names)
        if not self.cat_var.get() or self.cat_var.get() not in self._cat_map:
            self.cat_var.set(names[0])

    def _save_income(self) -> None:
        uid = self.app.current_user.id
        cat_id = self._cat_map.get(self.cat_var.get())
        if cat_id is None:
            self.app.show_toast("Please create an income category first.", kind="error")
            return
        try:
            if self.editing_id is None:
                self.app.finance_service.add_income(
                    uid,
                    self.amount_entry.get(),
                    self.source_entry.get(),
                    cat_id,
                    self.date_entry.get(),
                    self.desc_entry.get(),
                )
                self.app.show_toast("Income added successfully.", kind="success")
            else:
                self.app.finance_service.update_income(
                    uid,
                    self.editing_id,
                    self.amount_entry.get(),
                    self.source_entry.get(),
                    cat_id,
                    self.date_entry.get(),
                    self.desc_entry.get(),
                )
                self.app.show_toast("Income updated successfully.", kind="success")
            self._reset_form()
            self.refresh()
        except (ValidationError, NotFoundError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _edit_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_toast("Select an income record to edit.", kind="warning")
            return
        inc_id = int(self.tree.item(sel[0], "values")[0])
        try:
            inc = self.app.finance_service.get_income(self.app.current_user.id, inc_id)
        except NotFoundError as exc:
            self.app.show_toast(str(exc), kind="error")
            return

        self.editing_id = inc.id
        self.form_title.configure(text=f"Edit Income #{inc.id}")
        self.save_btn.configure(text="Update Income")
        self.amount_entry.delete(0, "end")
        self.amount_entry.insert(0, str(inc.amount_decimal))
        self.source_entry.delete(0, "end")
        self.source_entry.insert(0, inc.source)
        self.cat_var.set(inc.category_name)
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, inc.date)
        self.desc_entry.delete(0, "end")
        self.desc_entry.insert(0, inc.description)

    def _delete_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_toast("Select an income record to delete.", kind="warning")
            return
        inc_id = int(self.tree.item(sel[0], "values")[0])
        if not messagebox.askyesno("Confirm Delete", f"Delete income record #{inc_id}?"):
            return
        try:
            self.app.finance_service.delete_income(self.app.current_user.id, inc_id)
            self.app.show_toast("Income deleted.", kind="success")
            if self.editing_id == inc_id:
                self._reset_form()
            self.refresh()
        except NotFoundError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _reset_form(self) -> None:
        self.editing_id = None
        self.form_title.configure(text="Add New Income")
        self.save_btn.configure(text="Save Income")
        self.amount_entry.delete(0, "end")
        self.source_entry.delete(0, "end")
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        self.desc_entry.delete(0, "end")

    def _reset_filters(self) -> None:
        self.search_entry.delete(0, "end")
        self.source_filter.delete(0, "end")
        self.start_filter.delete(0, "end")
        self.end_filter.delete(0, "end")
        self.refresh()

    def refresh(self) -> None:
        self._load_categories()
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            rows = self.app.finance_service.list_income(
                self.app.current_user.id,
                search=self.search_entry.get(),
                source=self.source_filter.get(),
                start_date=self.start_filter.get(),
                end_date=self.end_filter.get(),
            )
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")
            return

        cur = self.app.settings.currency
        dfmt = self.app.settings.date_format
        for inc in rows:
            self.tree.insert(
                "",
                "end",
                values=(
                    inc.id,
                    format_display_date(inc.date, dfmt),
                    inc.category_name,
                    inc.source,
                    format_currency(inc.amount_paisa, cur),
                    inc.description,
                ),
            )
