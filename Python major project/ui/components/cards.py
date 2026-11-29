"""Reusable fintech KPI cards and empty-state components."""

from __future__ import annotations

import customtkinter as ctk

from ui.styles.theme import font_body, font_kpi, font_small, font_subheading, get_palette


class KpiCard(ctk.CTkFrame):
    """Rounded summary card displaying a financial KPI, subtitle, and accent bar."""

    def __init__(
        self,
        master,
        *,
        title: str,
        value: str,
        subtitle: str = "",
        accent_color: str = "#3B82F6",
        theme: str = "dark",
    ) -> None:
        p = get_palette(theme)
        super().__init__(
            master,
            fg_color=p["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=p["border"],
        )

        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(14, 4))

        dot = ctk.CTkFrame(top_row, width=10, height=10, corner_radius=5, fg_color=accent_color)
        dot.pack(side="left", padx=(0, 8))

        self.title_lbl = ctk.CTkLabel(
            top_row,
            text=title,
            font=font_small(),
            text_color=p["text_secondary"],
        )
        self.title_lbl.pack(side="left")

        self.value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=font_kpi(),
            text_color=p["text_primary"],
            anchor="w",
        )
        self.value_lbl.pack(fill="x", padx=16, pady=(2, 2))

        self.sub_lbl = ctk.CTkLabel(
            self,
            text=subtitle,
            font=font_small(),
            text_color=p["text_muted"],
            anchor="w",
        )
        self.sub_lbl.pack(fill="x", padx=16, pady=(0, 14))

    def update_data(self, value: str, subtitle: str = "") -> None:
        self.value_lbl.configure(text=value)
        if subtitle is not None:
            self.sub_lbl.configure(text=subtitle)


class EmptyState(ctk.CTkFrame):
    """Centered empty-state message when a list or chart has no data yet."""

    def __init__(self, master, title: str, message: str, theme: str = "dark") -> None:
        p = get_palette(theme)
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(self, text="📊", font=ctk.CTkFont(size=32)).pack(pady=(16, 4))
        ctk.CTkLabel(self, text=title, font=font_subheading(), text_color=p["text_primary"]).pack()
        ctk.CTkLabel(
            self,
            text=message,
            font=font_body(),
            text_color=p["text_secondary"],
            wraplength=360,
        ).pack(pady=(4, 16))
