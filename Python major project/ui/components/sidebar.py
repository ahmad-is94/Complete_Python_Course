"""Modern fintech navigation sidebar for FinTrack."""

from __future__ import annotations

from typing import Callable
import customtkinter as ctk

from ui.styles.theme import font_body, font_heading, font_small, get_palette

NAV_ITEMS: list[tuple[str, str, str]] = [
    ("dashboard", "📊", "Dashboard"),
    ("income", "💵", "Income"),
    ("expenses", "🧾", "Expenses"),
    ("budgets", "🎯", "Budgets"),
    ("savings", "🏦", "Savings Goals"),
    ("transactions", "📜", "Transactions"),
    ("categories", "🏷️", "Categories"),
    ("reports", "📈", "Reports & Export"),
    ("settings", "⚙️", "Settings"),
]


class Sidebar(ctk.CTkFrame):
    """Left navigation sidebar with active route highlighting and user footer."""

    def __init__(
        self,
        master,
        *,
        user_name: str,
        user_email: str,
        theme: str,
        on_navigate: Callable[[str], None],
        on_toggle_theme: Callable[[], None],
        on_logout: Callable[[], None],
    ) -> None:
        p = get_palette(theme)
        super().__init__(
            master,
            width=240,
            fg_color=p["bg_sidebar"],
            corner_radius=0,
            border_width=1,
            border_color=p["border"],
        )
        self.pack_propagate(False)
        self.theme = theme
        self.on_navigate = on_navigate
        self.buttons: dict[str, ctk.CTkButton] = {}

        # Brand Header
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(22, 18))
        ctk.CTkLabel(
            brand,
            text="💎 FinTrack",
            font=font_heading(),
            text_color=p["accent"],
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            brand,
            text="Personal Finance Suite",
            font=font_small(),
            text_color=p["text_muted"],
            anchor="w",
        ).pack(fill="x")

        # Navigation Buttons
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=12)

        for key, icon, label in NAV_ITEMS:
            btn = ctk.CTkButton(
                nav_frame,
                text=f"  {icon}   {label}",
                anchor="w",
                height=40,
                corner_radius=10,
                font=font_body(),
                fg_color="transparent",
                text_color=p["text_secondary"],
                hover_color=p["bg_card_alt"],
                command=lambda k=key: self.on_navigate(k),
            )
            btn.pack(fill="x", pady=3)
            self.buttons[key] = btn

        # Footer
        footer = ctk.CTkFrame(
            self,
            fg_color=p["bg_card_alt"],
            corner_radius=12,
        )
        footer.pack(fill="x", padx=12, pady=14)

        ctk.CTkLabel(
            footer,
            text=user_name,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=p["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 0))

        ctk.CTkLabel(
            footer,
            text=user_email,
            font=font_small(),
            text_color=p["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 8))

        btn_row = ctk.CTkFrame(footer, fg_color="transparent")
        btn_row.pack(fill="x", padx=10, pady=(0, 10))

        theme_label = "☀️ Light" if theme == "dark" else "🌙 Dark"
        ctk.CTkButton(
            btn_row,
            text=theme_label,
            width=90,
            height=30,
            corner_radius=8,
            font=font_small(),
            fg_color=p["bg_card"],
            text_color=p["text_primary"],
            hover_color=p["border"],
            command=on_toggle_theme,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Logout",
            width=90,
            height=30,
            corner_radius=8,
            font=font_small(),
            fg_color=p["danger"],
            hover_color="#B91C1C",
            text_color="#FFFFFF",
            command=on_logout,
        ).pack(side="right")

    def set_active(self, active_key: str) -> None:
        p = get_palette(self.theme)
        for key, btn in self.buttons.items():
            if key == active_key:
                btn.configure(fg_color=p["accent"], text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=p["text_secondary"])
