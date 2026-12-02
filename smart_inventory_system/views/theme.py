"""Application color palette, typography, and ttk styling."""

import tkinter as tk
from tkinter import ttk


class Theme:
    """Modern Slate & Blue color palette."""

    BG_CANVAS = "#F1F5F9"
    BG_CARD = "#FFFFFF"
    BG_SIDEBAR = "#0F172A"
    BG_SIDEBAR_HOVER = "#1E293B"
    BG_SIDEBAR_ACTIVE = "#2563EB"

    TEXT_PRIMARY = "#0F172A"
    TEXT_SECONDARY = "#475569"
    TEXT_MUTED = "#64748B"
    TEXT_LIGHT = "#F8FAFC"

    PRIMARY = "#2563EB"
    PRIMARY_HOVER = "#1D4ED8"
    SUCCESS = "#16A34A"
    SUCCESS_HOVER = "#15803D"
    WARNING = "#D97706"
    DANGER = "#DC2626"
    DANGER_HOVER = "#B91C1C"
    BORDER = "#CBD5E1"
    ROW_ALT = "#F8FAFC"
    ROW_LOW_STOCK = "#FEE2E2"

    FONT_FAMILY = "Segoe UI"
    FONT_TITLE = (FONT_FAMILY, 18, "bold")
    FONT_SUBTITLE = (FONT_FAMILY, 12, "bold")
    FONT_BODY = (FONT_FAMILY, 10)
    FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
    FONT_SMALL = (FONT_FAMILY, 9)
    FONT_KPI = (FONT_FAMILY, 20, "bold")


def configure_ttk_styles(root: tk.Misc) -> None:
    """Apply consistent modern ttk styles across the application."""
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", font=Theme.FONT_BODY, background=Theme.BG_CANVAS, foreground=Theme.TEXT_PRIMARY)
    style.configure("TFrame", background=Theme.BG_CANVAS)
    style.configure("Card.TFrame", background=Theme.BG_CARD, relief="flat")
    style.configure("TLabel", background=Theme.BG_CANVAS, foreground=Theme.TEXT_PRIMARY)
    style.configure("Card.TLabel", background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY)
    style.configure("Muted.TLabel", background=Theme.BG_CANVAS, foreground=Theme.TEXT_MUTED, font=Theme.FONT_SMALL)
    style.configure("Title.TLabel", background=Theme.BG_CANVAS, foreground=Theme.TEXT_PRIMARY, font=Theme.FONT_TITLE)
    style.configure("Section.TLabel", background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY, font=Theme.FONT_SUBTITLE)

    # Buttons
    style.configure(
        "Primary.TButton",
        background=Theme.PRIMARY,
        foreground="#FFFFFF",
        font=Theme.FONT_BODY_BOLD,
        padding=(14, 7),
        borderwidth=0,
    )
    style.map("Primary.TButton", background=[("active", Theme.PRIMARY_HOVER)])

    style.configure(
        "Success.TButton",
        background=Theme.SUCCESS,
        foreground="#FFFFFF",
        font=Theme.FONT_BODY_BOLD,
        padding=(14, 7),
        borderwidth=0,
    )
    style.map("Success.TButton", background=[("active", Theme.SUCCESS_HOVER)])

    style.configure(
        "Danger.TButton",
        background=Theme.DANGER,
        foreground="#FFFFFF",
        font=Theme.FONT_BODY_BOLD,
        padding=(14, 7),
        borderwidth=0,
    )
    style.map("Danger.TButton", background=[("active", Theme.DANGER_HOVER)])

    style.configure(
        "Secondary.TButton",
        background="#E2E8F0",
        foreground=Theme.TEXT_PRIMARY,
        font=Theme.FONT_BODY,
        padding=(12, 6),
        borderwidth=0,
    )
    style.map("Secondary.TButton", background=[("active", "#CBD5E1")])

    # Treeview
    style.configure(
        "Treeview",
        background=Theme.BG_CARD,
        fieldbackground=Theme.BG_CARD,
        foreground=Theme.TEXT_PRIMARY,
        rowheight=28,
        font=Theme.FONT_BODY,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#1E293B",
        foreground="#FFFFFF",
        font=Theme.FONT_BODY_BOLD,
        padding=(8, 6),
        relief="flat",
    )
    style.map("Treeview.Heading", background=[("active", "#334155")])
    style.map("Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", Theme.TEXT_PRIMARY)])

    # Notebook
    style.configure("TNotebook", background=Theme.BG_CANVAS, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), font=Theme.FONT_BODY_BOLD)
