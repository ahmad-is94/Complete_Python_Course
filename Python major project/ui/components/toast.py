"""Non-blocking toast notification banner for success, error, and warning messages."""

from __future__ import annotations

import customtkinter as ctk

from ui.styles.theme import font_body, get_palette


class ToastNotification(ctk.CTkFrame):
    """Floating notification banner placed in the top-right corner of the app."""

    def __init__(self, master, message: str, *, kind: str = "success", theme: str = "dark") -> None:
        p = get_palette(theme)
        color_map = {
            "success": (p["success"], "#FFFFFF"),
            "error": (p["danger"], "#FFFFFF"),
            "warning": (p["warning"], "#0F172A"),
            "info": (p["accent"], "#FFFFFF"),
        }
        bg, fg = color_map.get(kind, color_map["info"])
        super().__init__(master, fg_color=bg, corner_radius=10)

        icon = {"success": "✓", "error": "✕", "warning": "⚠", "info": "ℹ"}.get(kind, "ℹ")
        label = ctk.CTkLabel(
            self,
            text=f"  {icon}  {message}  ",
            text_color=fg,
            font=font_body(),
            wraplength=420,
            justify="left",
        )
        label.pack(padx=14, pady=10)

        self.place(relx=0.98, rely=0.03, anchor="ne")
        self.lift()
        self.after(3600, self._dismiss)

    def _dismiss(self) -> None:
        if self.winfo_exists():
            self.destroy()
