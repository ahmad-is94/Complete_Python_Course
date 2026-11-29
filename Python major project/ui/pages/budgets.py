"""Budget management page with live utilization bars and overspend warnings."""

from __future__ import annotations

from datetime import date
from tkinter import messagebox
import customtkinter as ctk

from config.helpers import NotFoundError, ValidationError, format_currency
from ui.components.cards import EmptyState
from ui.styles.theme import font_body, font_heading, font_small, font_subheading, font_title, get_palette


class BudgetsPage(ctk.CTkScrollableFrame):
    """Set monthly overall/category budgets and monitor live spending progress."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p
        self._cat_map: dict[str, int | None] = {}

        self._build_header()
        self._build_form()
        self.list_container = ctk.CTkFrame(self, fg_color="transparent")
        self.list_container.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        self._load_categories()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Budget Management", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Set monthly spending limits and monitor real-time utilization",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_form(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 16))

        ctk.CTkLabel(card, text="Set / Update Monthly Budget", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 14))
        for i in range(4):
            row.columnconfigure(i, weight=1)

        ctk.CTkLabel(row, text="Month (YYYY-MM)", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.month_entry = ctk.CTkEntry(row, height=38)
        self.month_entry.insert(0, date.today().strftime("%Y-%m"))
        self.month_entry.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Scope / Category", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.cat_var = ctk.StringVar(value="Overall Monthly Budget")
        self.cat_menu = ctk.CTkOptionMenu(row, height=38, variable=self.cat_var, values=["Overall Monthly Budget"])
        self.cat_menu.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Budget Limit", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=2, sticky="w", padx=4)
        self.limit_entry = ctk.CTkEntry(row, height=38, placeholder_text="e.g. 25000")
        self.limit_entry.grid(row=1, column=2, sticky="ew", padx=4)

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.grid(row=1, column=3, sticky="ew", padx=4)
        ctk.CTkButton(
            btns,
            text="Save Budget",
            height=38,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._save_budget,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            btns,
            text="Load Month",
            height=38,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            command=self.refresh,
        ).pack(side="left")

    def _load_categories(self) -> None:
        cats = self.app.finance_service.list_categories(self.app.current_user.id, "expense")
        self._cat_map = {"Overall Monthly Budget": None}
        for c in cats:
            self._cat_map[c.name] = c.id
        vals = list(self._cat_map.keys())
        self.cat_menu.configure(values=vals)
        if self.cat_var.get() not in self._cat_map:
            self.cat_var.set("Overall Monthly Budget")

    def _save_budget(self) -> None:
        uid = self.app.current_user.id
        cat_id = self._cat_map.get(self.cat_var.get())
        try:
            self.app.budget_service.set_budget(uid, self.month_entry.get(), self.limit_entry.get(), category_id=cat_id)
            self.app.show_toast("Budget saved.", kind="success")
            self.limit_entry.delete(0, "end")
            self.refresh()
        except (ValidationError, NotFoundError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _delete_budget(self, budget_id: int, label: str) -> None:
        if not messagebox.askyesno("Confirm Delete", f"Delete budget for '{label}'?"):
            return
        try:
            self.app.budget_service.delete_budget(self.app.current_user.id, budget_id)
            self.app.show_toast("Budget deleted.", kind="success")
            self.refresh()
        except NotFoundError as exc:
            self.app.show_toast(str(exc), kind="error")

    def refresh(self) -> None:
        self._load_categories()
        for child in self.list_container.winfo_children():
            child.destroy()

        try:
            budgets = self.app.budget_service.list_budgets(self.app.current_user.id, self.month_entry.get())
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")
            return

        if not budgets:
            EmptyState(
                self.list_container,
                "No Budgets Set for This Month",
                "Use the form above to set an overall monthly budget or category-specific limits.",
                theme=self.app.theme,
            ).pack(fill="x", pady=30)
            return

        p = self.palette
        cur = self.app.settings.currency

        for b in budgets:
            card = ctk.CTkFrame(
                self.list_container,
                fg_color=p["bg_card"],
                corner_radius=14,
                border_width=1,
                border_color=p["danger"] if b.is_exceeded else p["border"],
            )
            card.pack(fill="x", pady=6)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=18, pady=(14, 6))

            ctk.CTkLabel(
                top,
                text=f"{b.category_name}  ({b.month})",
                font=font_subheading(),
                text_color=p["text_primary"],
            ).pack(side="left")

            if b.is_exceeded:
                ctk.CTkLabel(
                    top,
                    text="  EXCEEDED  ",
                    font=font_small(),
                    fg_color=p["danger"],
                    text_color="#FFFFFF",
                    corner_radius=6,
                ).pack(side="left", padx=10)

            ctk.CTkButton(
                top,
                text="Delete",
                width=70,
                height=28,
                fg_color=p["danger"],
                hover_color="#B91C1C",
                command=lambda bid=b.id, lbl=b.category_name: self._delete_budget(bid, lbl),
            ).pack(side="right")

            bar_color = p["danger"] if b.is_exceeded else (p["warning"] if b.utilization_pct >= 75 else p["success"])
            progress = ctk.CTkProgressBar(card, height=12, corner_radius=6, progress_color=bar_color)
            progress.set(min(1.0, b.utilization_pct / 100.0))
            progress.pack(fill="x", padx=18, pady=(4, 8))

            meta = ctk.CTkFrame(card, fg_color="transparent")
            meta.pack(fill="x", padx=18, pady=(0, 14))
            ctk.CTkLabel(
                meta,
                text=f"Spent: {format_currency(b.spent_paisa, cur)}  /  Limit: {format_currency(b.limit_paisa, cur)}  ({b.utilization_pct:.1f}%)",
                font=font_body(),
                text_color=p["text_secondary"],
            ).pack(side="left")

            rem_color = p["danger"] if b.remaining_paisa < 0 else p["success"]
            rem_label = (
                f"Over by {format_currency(abs(b.remaining_paisa), cur)}"
                if b.remaining_paisa < 0
                else f"Remaining: {format_currency(b.remaining_paisa, cur)}"
            )
            ctk.CTkLabel(meta, text=rem_label, font=font_subheading(), text_color=rem_color).pack(side="right")
