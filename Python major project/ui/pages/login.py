"""Login page for FinTrack."""

from __future__ import annotations

import customtkinter as ctk

from config.helpers import AuthenticationError, ValidationError
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class LoginPage(ctk.CTkFrame):
    """Centered fintech login card with show/hide password and validation."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"])
        self.app = app
        self._show_pw = False

        card = ctk.CTkFrame(
            self,
            width=430,
            fg_color=p["bg_card"],
            corner_radius=18,
            border_width=1,
            border_color=p["border"],
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=36, pady=34)

        ctk.CTkLabel(inner, text="💎 FinTrack", font=font_title(), text_color=p["accent"]).pack(anchor="w")
        ctk.CTkLabel(
            inner,
            text="Sign in to manage your personal finances",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w", pady=(2, 22))

        ctk.CTkLabel(inner, text="Email Address", font=font_small(), text_color=p["text_secondary"]).pack(anchor="w")
        self.email_entry = ctk.CTkEntry(
            inner,
            width=350,
            height=42,
            corner_radius=10,
            placeholder_text="you@example.com",
        )
        self.email_entry.pack(pady=(4, 14))

        ctk.CTkLabel(inner, text="Password", font=font_small(), text_color=p["text_secondary"]).pack(anchor="w")
        pw_row = ctk.CTkFrame(inner, fg_color="transparent")
        pw_row.pack(fill="x", pady=(4, 10))

        self.pw_entry = ctk.CTkEntry(
            pw_row,
            width=285,
            height=42,
            corner_radius=10,
            show="•",
            placeholder_text="Enter your password",
        )
        self.pw_entry.pack(side="left")

        self.toggle_btn = ctk.CTkButton(
            pw_row,
            text="Show",
            width=58,
            height=42,
            corner_radius=10,
            fg_color=p["bg_card_alt"],
            text_color=p["text_primary"],
            hover_color=p["border"],
            command=self._toggle_password,
        )
        self.toggle_btn.pack(side="right", padx=(6, 0))

        self.error_lbl = ctk.CTkLabel(inner, text="", font=font_small(), text_color=p["danger"])
        self.error_lbl.pack(anchor="w", pady=(2, 10))

        ctk.CTkButton(
            inner,
            text="Sign In",
            width=350,
            height=44,
            corner_radius=10,
            font=font_heading(),
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._submit,
        ).pack(pady=(4, 14))

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.pack()
        ctk.CTkLabel(footer, text="Don't have an account?", font=font_small(), text_color=p["text_secondary"]).pack(
            side="left"
        )
        ctk.CTkButton(
            footer,
            text="Create Account",
            width=110,
            height=28,
            fg_color="transparent",
            text_color=p["accent"],
            hover_color=p["bg_card_alt"],
            font=font_small(),
            command=self.app.show_register,
        ).pack(side="left", padx=(4, 0))

        self.email_entry.bind("<Return>", lambda _e: self._submit())
        self.pw_entry.bind("<Return>", lambda _e: self._submit())

    def _toggle_password(self) -> None:
        self._show_pw = not self._show_pw
        self.pw_entry.configure(show="" if self._show_pw else "•")
        self.toggle_btn.configure(text="Hide" if self._show_pw else "Show")

    def _submit(self) -> None:
        self.error_lbl.configure(text="")
        try:
            user = self.app.auth_service.login_user(self.email_entry.get(), self.pw_entry.get())
            self.app.on_login_success(user)
        except (ValidationError, AuthenticationError) as exc:
            self.error_lbl.configure(text=str(exc))
