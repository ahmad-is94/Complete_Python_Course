"""Settings page: profile, password, currency, theme, date format, and logout."""

from __future__ import annotations

import customtkinter as ctk

from config.helpers import AuthenticationError, ConflictError, ValidationError
from config.settings import CURRENCIES, DATE_FORMATS
from ui.styles.theme import font_body, font_heading, font_small, font_title, get_palette


class SettingsPage(ctk.CTkScrollableFrame):
    """Manage user profile, security, currency, theme, and date preferences."""

    def __init__(self, master, app) -> None:
        p = get_palette(app.theme)
        super().__init__(master, fg_color=p["bg_app"], corner_radius=0)
        self.app = app
        self.palette = p

        self._build_header()
        self._build_profile_card()
        self._build_password_card()
        self._build_preferences_card()

    def _build_header(self) -> None:
        p = self.palette
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(hdr, text="Settings", font=font_title(), text_color=p["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Manage your profile, security, and application preferences",
            font=font_body(),
            text_color=p["text_secondary"],
        ).pack(anchor="w")

    def _build_profile_card(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 14))

        ctk.CTkLabel(card, text="Profile Information", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 14))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)

        ctk.CTkLabel(row, text="Full Name", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.name_entry = ctk.CTkEntry(row, height=38)
        self.name_entry.insert(0, self.app.current_user.full_name)
        self.name_entry.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Email Address", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.email_entry = ctk.CTkEntry(row, height=38)
        self.email_entry.insert(0, self.app.current_user.email)
        self.email_entry.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkButton(
            row,
            text="Save Profile",
            height=38,
            fg_color=p["accent"],
            hover_color=p["accent_hover"],
            command=self._save_profile,
        ).grid(row=1, column=2, padx=(12, 4))

    def _build_password_card(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 14))

        ctk.CTkLabel(card, text="Change Password", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 14))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)

        ctk.CTkLabel(row, text="Current Password", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.cur_pw = ctk.CTkEntry(row, height=38, show="•")
        self.cur_pw.grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="New Password", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.new_pw = ctk.CTkEntry(row, height=38, show="•")
        self.new_pw.grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkButton(
            row,
            text="Update Password",
            height=38,
            fg_color=p["warning"],
            text_color="#0F172A",
            command=self._change_password,
        ).grid(row=1, column=2, padx=(12, 4))

    def _build_preferences_card(self) -> None:
        p = self.palette
        card = ctk.CTkFrame(self, fg_color=p["bg_card"], corner_radius=14, border_width=1, border_color=p["border"])
        card.pack(fill="x", padx=24, pady=(0, 24))

        ctk.CTkLabel(card, text="Application Preferences", font=font_heading(), text_color=p["text_primary"]).pack(
            anchor="w", padx=18, pady=(14, 10)
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 14))
        for i in range(3):
            row.columnconfigure(i, weight=1)

        ctk.CTkLabel(row, text="Currency", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=0, sticky="w", padx=4)
        self.currency_var = ctk.StringVar(value=self.app.settings.currency)
        ctk.CTkOptionMenu(row, height=38, variable=self.currency_var, values=list(CURRENCIES.keys())).grid(row=1, column=0, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Theme", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=1, sticky="w", padx=4)
        self.theme_var = ctk.StringVar(value=self.app.settings.theme)
        ctk.CTkOptionMenu(row, height=38, variable=self.theme_var, values=["dark", "light"]).grid(row=1, column=1, sticky="ew", padx=4)

        ctk.CTkLabel(row, text="Date Format", font=font_small(), text_color=p["text_secondary"]).grid(row=0, column=2, sticky="w", padx=4)
        self.dfmt_var = ctk.StringVar(value=self.app.settings.date_format)
        ctk.CTkOptionMenu(row, height=38, variable=self.dfmt_var, values=list(DATE_FORMATS.keys())).grid(row=1, column=2, sticky="ew", padx=4)

        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=18, pady=(4, 16))
        ctk.CTkButton(
            btns,
            text="Save Preferences",
            height=38,
            fg_color=p["success"],
            hover_color="#059669",
            command=self._save_preferences,
        ).pack(side="left")

        ctk.CTkButton(
            btns,
            text="Logout",
            height=38,
            fg_color=p["danger"],
            hover_color="#B91C1C",
            command=self.app.logout,
        ).pack(side="right")

    def _save_profile(self) -> None:
        try:
            updated = self.app.auth_service.update_profile(
                self.app.current_user.id,
                self.name_entry.get(),
                self.email_entry.get(),
            )
            self.app.current_user = updated
            self.app.show_toast("Profile updated.", kind="success")
            self.app.rebuild_shell("settings")
        except (ValidationError, ConflictError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _change_password(self) -> None:
        try:
            self.app.auth_service.change_password(
                self.app.current_user.id,
                self.cur_pw.get(),
                self.new_pw.get(),
            )
            self.cur_pw.delete(0, "end")
            self.new_pw.delete(0, "end")
            self.app.show_toast("Password updated successfully.", kind="success")
        except (ValidationError, AuthenticationError) as exc:
            self.app.show_toast(str(exc), kind="error")

    def _save_preferences(self) -> None:
        try:
            new_settings = self.app.auth_service.update_settings(
                self.app.current_user.id,
                currency=self.currency_var.get(),
                theme=self.theme_var.get(),
                date_format=self.dfmt_var.get(),
            )
            self.app.apply_settings(new_settings, current_route="settings")
            self.app.show_toast("Preferences saved.", kind="success")
        except ValidationError as exc:
            self.app.show_toast(str(exc), kind="error")

    def refresh(self) -> None:
        pass
