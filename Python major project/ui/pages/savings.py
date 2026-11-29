"""Savings goals management page: create goals, add contributions, track progress."""

from __future__ import annotations

from datetime import date
from tkinter import messagebox
import customtkinter as ctk

from config.helpers import NotFoundError, ValidationError, format_currency, format_display_date
from ui.components.cards import EmptyState
from ui.styles.theme import font_body, font_heading, font_small, font_subheading, font_title, get_palette


class SavingsPage(ctk.CTkScrollableFrame):
    """Create savings goals, record contributions, and view active/completed goals."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p

        self._build_header()
        self._build_create_form()
        self._build_filter_bar()
        self.goals_container = ctk.CTkFrame(self, fg_color="transparent")
        self.goals_container.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        self.refresh()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Savings Goals", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Set target amounts, add contributions, and celebrate completed milestones",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_create_form(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 14))

        ctk.CTkLabel(card, text="Create Savings Goal", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 14))
        for i in range(4):
            row.columnconfigure(i, weight=1)

        ctk.CTkLabel(row, text="Goal Title", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.title_entry = ctk.CTkEntry(row, height=38, placeholder_text="e.g. Emergency Fund")
        self.title_entry.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Target Amount", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.target_entry = ctk.CTkEntry(row, height=38, placeholder_text="e.g. 150000")
        self.target_entry.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Target Date (Optional)", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=2, sticky="w", padx=4)
        self.target_date_entry = ctk.CTkEntry(row, height=38, placeholder_text="YYYY-MM-DD")
        self.target_date_entry.grid(row=1, column=2, sticky="ew", padx=4)

        ctk.CTkButton(
            row,
            text="Create Goal",
            height=38,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._create_goal,
        ).grid(row=1, column=3, sticky="ew", padx=4)

    def _build_filter_bar(self) -> None:
        p = self.palette
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=24, pady=(0, 10))
        ctk.CTkLabel(bar, text="Filter Goals:", font=font_small(), text_color=p["text_secondary"]).pack(side="left", padx=(0, 8))
        self.status_var = ctk.StringVar(value="All")
        ctk.CTkSegmentedButton(
            bar,
            values=["All", "Active", "Completed"],
            variable=self.status_var,
            command=lambda _v: self.refresh(),
        ).pack(side="left")

    def _create_goal(self) -> None:
        try:
            self.app.savings_service.create_goal(
                self.app.current_user.id,
                self.title_entry.get(),
                self.target_entry.get(),
                self.target_date_entry.get(),
            )
            self.app.show_toast("Savings goal created!", kind="success")
            self.title_entry.delete(0, "end")
            self.target_entry.delete(0, "end")
            self.target_date_entry.delete(0, "end")
            self.refresh()
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _add_contribution_dialog(self, goal_id: int, goal_title: str) -> None:
        p = self.palette
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Contribute to {goal_title}")
        dialog.geometry("380x280")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.configure(fg_color=p["bg_card"])

        ctk.CTkLabel(dialog, text=f"Add Contribution: {goal_title}", font=font_subheading(), text_color=p["text_primary"]).pack(
            padx=20, pady=(18, 12), anchor="w"
        )
        amt_entry = ctk.CTkEntry(dialog, width=320, height=38, placeholder_text="Contribution Amount")
        amt_entry.pack(padx=20, pady=6)
        date_entry = ctk.CTkEntry(dialog, width=320, height=38)
        date_entry.insert(0, date.today().strftime("%Y-%m-%d"))
        date_entry.pack(padx=20, pady=6)
        note_entry = ctk.CTkEntry(dialog, width=320, height=38, placeholder_text="Note (optional)")
        note_entry.pack(padx=20, pady=6)

        def submit():
            try:
                self.app.savings_service.add_contribution(
                    self.app.current_user.id,
                    goal_id,
                    amt_entry.get(),
                    date_entry.get(),
                    note_entry.get(),
                )
                dialog.destroy()
                self.app.show_toast("Contribution recorded!", kind="success")
                self.refresh()
            except (ValidationError, NotFoundError) as exc:
                self.app.show_toast(str(exc), kind="error")

        ctk.CTkButton(
            dialog,
            text="Save Contribution",
            width=320,
            height=40,
            fg_color=p["success"],
            hover_color="#059669",
            command=submit,
        ).pack(padx=20, pady=(14, 10))

    def _delete_goal(self, goal_id: int, title: str) -> None:
        if not messagebox.askyesno("Confirm Delete", f"Delete savings goal '{title}' and its contributions?"):
            return
        try:
            self.app.savings_service.delete_goal(self.app.current_user.id, goal_id)
            self.app.show_toast("Savings goal deleted.", kind="success")
            self.refresh()
        except NotFoundError as exc:
            self.app.show_toast(str(exc), kind="error")

    def refresh(self) -> None:
        for child in self.goals_container.winfo_children():
            child.destroy()

        choice = self.status_var.get().lower()
        status_filter = None if choice == "all" else choice
        goals = self.app.savings_service.list_goals(self.app.current_user.id, status=status_filter)

        if not goals:
            EmptyState(
                self.goals_container,
                "No Savings Goals Found",
                "Create a savings goal above to start tracking your progress.",
                theme=self.app.theme,
            ).pack(fill="x", pady=30)
            return

        p = self.palette
        cur = self.app.settings.currency
        dfmt = self.app.settings.date_format

        for g in goals:
            is_done = g.status == "completed"
            card = ctk.CTkFrame(
                self.goals_container,
                fg_color=p["bg_card"],
                corner_radius=14,
                border_width=1,
                border_color=p["success"] if is_done else p["border"],
            )
            card.pack(fill="x", pady=6)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=18, pady=(14, 6))
            ctk.CTkLabel(top, text=g.title, font=font_heading(), text_color=p["text_primary"]).pack(side="left")

            badge_text = "  COMPLETED  " if is_done else "  ACTIVE  "
            badge_color = p["success"] if is_done else p["accent"]
            ctk.CTkLabel(top, text=badge_text, font=font_small(), fg_color=badge_color, text_color="#FFFFFF", corner_radius=6).pack(
                side="left", padx=10
            )

            ctk.CTkButton(
                top,
                text="Delete",
                width=70,
                height=28,
                fg_color=p["danger"],
                hover_color="#B91C1C",
                command=lambda gid=g.id, t=g.title: self._delete_goal(gid, t),
            ).pack(side="right")

            ctk.CTkButton(
                top,
                text="+ Contribute",
                width=110,
                height=28,
                fg_color=p["success"],
                hover_color="#059669",
                command=lambda gid=g.id, t=g.title: self._add_contribution_dialog(gid, t),
            ).pack(side="right", padx=(0, 8))

            bar = ctk.CTkProgressBar(card, height=12, corner_radius=6, progress_color=p["success"] if is_done else p["accent"])
            bar.set(g.progress_pct / 100.0)
            bar.pack(fill="x", padx=18, pady=(4, 8))

            meta = ctk.CTkFrame(card, fg_color="transparent")
            meta.pack(fill="x", padx=18, pady=(0, 14))
            target_info = f"Target Date: {format_display_date(g.target_date, dfmt)}" if g.target_date else "No target date"
            ctk.CTkLabel(
                meta,
                text=f"Saved: {format_currency(g.saved_paisa, cur)} / {format_currency(g.target_paisa, cur)} ({g.progress_pct:.1f}%)  •  {target_info}",
                font=font_body(),
                text_color=p["text_secondary"],
            ).pack(side="left")
            ctk.CTkLabel(
                meta,
                text=f"Remaining: {format_currency(g.remaining_paisa, cur)}",
                font=font_subheading(),
                text_color=p["success"] if is_done else p["text_primary"],
            ).pack(side="right")
