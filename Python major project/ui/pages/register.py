"""Registration page for FinTrack."""

from __future__ import annotations

import customtkinter as ctk

from config.helpers import ConflictError, ValidationError
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class RegisterPage(ctk.CTkFrame):
    """Centered fintech registration card with validation and duplicate-email handling."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"])
        self.app = app
        self._show_pw = False

        card = ctk.CTkFrame(
            self,
            width=450,
            fg_color=p["bg_card"],
            corner_radius=18,
            border_width=1,
            border_color=p["border"],
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=36, pady=30)

        ctk.CTkLabel(inner, text="Create FinTrack Account", font=font_title(), text_color=p["accent"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            inner,
            text="Start tracking your income, budgets, and savings goals",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w", pady=(2, 18))

        ctk.CTkLabel(inner, text="Full Name", font=font_small(), text_color=p["text_secondary"]).pack(anchor="w")
        self.name_entry = ctk.CTkEntry(inner, width=370, height=40, corner_radius=10, placeholder_text="Ali Raza")
        self.name_entry.pack(pady=(4, 12))

        ctk.CTkLabel(inner, text="Email Address", font=font_small(), text_color=p["text_secondary"]).pack(anchor="w")
        self.email_entry = ctk.CTkEntry(
            inner, width=370, height=40, corner_radius=10, placeholder_text="ali@example.com"
        )
        self.email_entry.pack(pady=(4, 12))

        ctk.CTkLabel(inner, text="Password (min 6 chars)", font=font_small(), text_color=p["text_secondary"]).pack(
            anchor="w"
        )
        pw_row = ctk.CTkFrame(inner, fg_color="transparent")
        pw_row.pack(fill="x", pady=(4, 12))
        self.pw_entry = ctk.CTkEntry(pw_row, width=305, height=40, corner_radius=10, show="•")
        self.pw_entry.pack(side="left")
        self.toggle_btn = ctk.CTkButton(
            pw_row,
            text="Show",
            width=58,
            height=40,
            corner_radius=10,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            hover_color=p["border"],
            command=self._toggle_password,
        )
        self.toggle_btn.pack(side="right", padx=(6, 0))

        ctk.CTkLabel(inner, text="Confirm Password", font=font_small(), text_color=p["text_secondary"]).pack(anchor="w")
        self.confirm_entry = ctk.CTkEntry(inner, width=370, height=40, corner_radius=10, show="•")
        self.confirm_entry.pack(pady=(4, 10))

        self.error_lbl = ctk.CTkLabel(inner, text="", font=font_small(), text_color=p["danger"], wraplength=360)
        self.error_lbl.pack(anchor="w", pady=(2, 8))

        ctk.CTkButton(
            inner,
            text="Create Account",
            width=370,
            height=44,
            corner_radius=10,
            font=font_heading(),
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._submit,
        ).pack(pady=(4, 12))

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.pack()
        ctk.CTkLabel(footer, text="Already registered?", font=font_small(), text_color=p["text_secondary"]).pack(
            side="left"
        )
        ctk.CTkButton(
            footer,
            text="Sign In",
            width=80,
            height=28,
            fg_color="transparent",
            text_color=p["accent"],
            hover_color=p["bg_card_alt"],
            font=font_small(),
            command=self.app.show_login,
        ).pack(side="left", padx=(4, 0))

    def _toggle_password(self) -> None:
        self._show_pw = not self._show_pw
        char = "" if self._show_pw else "•"
        self.pw_entry.configure(show=char)
        self.confirm_entry.configure(show=char)
        self.toggle_btn.configure(text="Hide" if self._show_pw else "Show")

    def _submit(self) -> None:
        self.error_lbl.configure(text="")
        if self.pw_entry.get() != self.confirm_entry.get():
            self.error_lbl.configure(text="Passwords do not match.")
            return
        try:
            user = self.app.auth_service.register_user(
                self.name_entry.get(),
                self.email_entry.get(),
                self.pw_entry.get(),
            )
            self.app.show_toast("Account created! Welcome to FinTrack.", kind="success")
            self.app.on_login_success(user)
        except (ValidationError, ConflictError) as exc:
            self.error_lbl.configure(text=str(exc))
