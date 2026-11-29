"""Category management page: create, edit, and delete unused categories."""

from __future__ import annotations

from tkinter import messagebox, ttk
import customtkinter as ctk

from config.helpers import ConflictError, NotFoundError, ValidationError
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette

COLOR_PRESETS = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#06B6D4", "#64748B"]
ICON_PRESETS = ["📁", "🍽️", "🎓", "🚗", "🛍️", "🏥", "🎬", "🧾", "🏠", "💼", "💻", "📈", "💰", "🎁"]


class CategoriesPage(ctk.CTkScrollableFrame):
    """Manage income and expense categories with custom icons and colors."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p
        self.editing_id: int | None = None

        self._build_header()
        self._build_form()
        self._build_table()
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Category Management", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Customize income and expense categories with icons and colors",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_form(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 16))

        self.form_title = ctk.CTkLabel(card, text="Create Category", font=font_heading(), text_color=p["text_primary"])
        self.form_title.pack(anchor="w", padx=18, pady=(14, 10))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 12))
        for i in range(4):
            row.columnconfigure(i, weight=1)

        ctk.CTkLabel(row, text="Name", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.name_entry = ctk.CTkEntry(row, height=38, placeholder_text="e.g. Subscriptions")
        self.name_entry.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Type", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.type_var = ctk.StringVar(value="expense")
        self.type_menu = ctk.CTkOptionMenu(row, height=38, variable=self.type_var, values=["expense", "income"])
        self.type_menu.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Color (Hex)", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=2, sticky="w", padx=4)
        self.color_var = ctk.StringVar(value=COLOR_PRESETS[0])
        self.color_menu = ctk.CTkOptionMenu(row, height=38, variable=self.color_var, values=COLOR_PRESETS)
        self.color_menu.grid(row=1, column=2, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Icon", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=3, sticky="w", padx=4)
        self.icon_var = ctk.StringVar(value=ICON_PRESETS[0])
        self.icon_menu = ctk.CTkOptionMenu(row, height=38, variable=self.icon_var, values=ICON_PRESETS)
        self.icon_menu.grid(row=1, column=3, sticky="ew", padx=4)

        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=18, pady=(0, 14))
        self.save_btn = ctk.CTkButton(
            btns,
            text="Save Category",
            height=36,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._save,
        )
        self.save_btn.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btns,
            text="Clear",
            height=36,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            command=self._reset_form,
        ).pack(side="left")

    def _build_table(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(top, text="Your Categories", font=font_heading(), text_color=p["text_primary"]).pack(side="left")
        ctk.CTkButton(
            top,
            text="Delete Unused",
            width=120,
            height=32,
            fg_color=p["danger"],
            hover_color="#B91C1C",
            command=self._delete_selected,
        ).pack(side="right")
        ctk.CTkButton(
            top,
            text="Edit Selected",
            width=110,
            height=32,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._edit_selected,
        ).pack(side="right", padx=(0, 8))

        cols = ("id", "icon", "name", "type", "color", "default")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=14, style="FinTrack.Treeview")
        for col, text, w, anc in [
            ("id", "ID", 60, "center"),
            ("icon", "Icon", 70, "center"),
            ("name", "Category Name", 240, "w"),
            ("type", "Type", 120, "center"),
            ("color", "Color", 120, "center"),
            ("default", "Origin", 120, "center"),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=w, anchor=anc)
        self.tree.pack(fill="both", expand=True, padx=18, pady=(0, 16))

    def _save(self) -> None:
        uid = self.app.current_user.id
        try:
            if self.editing_id is None:
                self.app.finance_service.create_category(
                    uid,
                    self.name_entry.get(),
                    self.type_var.get(),
                    self.color_var.get(),
                    self.icon_var.get(),
                )
                self.app.show_toast("Category created.", kind="success")
            else:
                self.app.finance_service.update_category(
                    uid,
                    self.editing_id,
                    self.name_entry.get(),
                    self.color_var.get(),
                    self.icon_var.get(),
                )
                self.app.show_toast("Category updated.", kind="success")
            self._reset_form()
            self.refresh()
        except (ValidationError, ConflictError, NotFoundError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _edit_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_toast("Select a category to edit.", kind="warning")
            return
        vals = self.tree.item(sel[0], "values")
        self.editing_id = int(vals[0])
        self.form_title.configure(text=f"Edit Category #{self.editing_id}")
        self.save_btn.configure(text="Update Category")
        self.icon_var.set(vals[1])
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, vals[2])
        self.type_var.set(vals[3].lower())
        self.type_menu.configure(state="disabled")
        self.color_var.set(vals[4])

    def _delete_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_toast("Select a category to delete.", kind="warning")
            return
        cat_id = int(self.tree.item(sel[0], "values")[0])
        if not messagebox.askyesno("Confirm Delete", "Delete this unused category?"):
            return
        try:
            self.app.finance_service.delete_category(self.app.current_user.id, cat_id)
            self.app.show_toast("Category deleted.", kind="success")
            self._reset_form()
            self.refresh()
        except (ConflictError, NotFoundError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _reset_form(self) -> None:
        self.editing_id = None
        self.form_title.configure(text="Create Category")
        self.save_btn.configure(text="Save Category")
        self.name_entry.delete(0, "end")
        self.type_menu.configure(state="normal")

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        cats = self.app.finance_service.list_categories(self.app.current_user.id)
        for c in cats:
            self.tree.insert(
                "",
                "end",
                values=(
                    c.id,
                    c.icon,
                    c.name,
                    c.type.capitalize(),
                    c.color,
                    "Default" if c.is_default else "Custom",
                ),
            )
