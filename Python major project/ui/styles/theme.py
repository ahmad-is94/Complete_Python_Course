"""Fintech design system: color palettes, typography, and ttk.Treeview styling."""

from __future__ import annotations

from tkinter import ttk
import customtkinter as ctk

PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg_app": "#0B1120",
        "bg_sidebar": "#111827",
        "bg_card": "#1E293B",
        "bg_card_alt": "#263349",
        "bg_input": "#0F172A",
        "border": "#334155",
        "text_primary": "#F8FAFC",
        "text_secondary": "#94A3B8",
        "text_muted": "#64748B",
        "accent": "#3B82F6",
        "accent_hover": "#2563EB",
        "success": "#10B981",
        "success_bg": "#064E3B",
        "danger": "#EF4444",
        "danger_bg": "#7F1D1D",
        "warning": "#F59E0B",
        "warning_bg": "#78350F",
        "info": "#06B6D4",
        "table_row_even": "#1E293B",
        "table_row_odd": "#162032",
        "table_select": "#2563EB",
    },
    "light": {
        "bg_app": "#F1F5F9",
        "bg_sidebar": "#FFFFFF",
        "bg_card": "#FFFFFF",
        "bg_card_alt": "#F8FAFC",
        "bg_input": "#F8FAFC",
        "border": "#CBD5E1",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "success": "#059669",
        "success_bg": "#D1FAE5",
        "danger": "#DC2626",
        "danger_bg": "#FEE2E2",
        "warning": "#D97706",
        "warning_bg": "#FEF3C7",
        "info": "#0891B2",
        "table_row_even": "#FFFFFF",
        "table_row_odd": "#F8FAFC",
        "table_select": "#3B82F6",
    },
}


def get_palette(theme: str = "dark") -> dict[str, str]:
    return PALETTES.get(theme, PALETTES["dark"])


def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=24, weight="bold")


def font_heading() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=18, weight="bold")


def font_subheading() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=14, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=13)


def font_small() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=11)


def font_kpi() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=22, weight="bold")


def apply_treeview_style(theme: str = "dark") -> None:
    """Style ttk.Treeview to match the active CustomTkinter dark/light palette."""
    p = get_palette(theme)
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "FinTrack.Treeview",
        background=p["table_row_even"],
        foreground=p["text_primary"],
        fieldbackground=p["table_row_even"],
        bordercolor=p["border"],
        borderwidth=0,
        rowheight=34,
        font=("Segoe UI", 10),
    )
    style.configure(
        "FinTrack.Treeview.Heading",
        background=p["bg_card_alt"],
        foreground=p["text_secondary"],
        bordercolor=p["border"],
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        padding=(8, 6),
    )
    style.map(
        "FinTrack.Treeview",
        background=[("selected", p["table_select"])],
        foreground=[("selected", "#FFFFFF")],
    )
    style.map(
        "FinTrack.Treeview.Heading",
        background=[("active", p["border"])],
    )
