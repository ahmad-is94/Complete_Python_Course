"""Matplotlib FigureCanvasTkAgg wrapper for CustomTkinter."""

from __future__ import annotations

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ui.styles.theme import font_body, font_subheading, get_palette


class ChartCard(ctk.CTkFrame):
    """Card container that hosts a themed Matplotlib figure with proper cleanup."""

    def __init__(self, master, title: str, theme: str = "dark", height: int = 280) -> None:
        p = get_palette(theme)
        super().__init__(
            master,
            fg_color=p["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=p["border"],
        )
        self.theme = theme
        self.chart_height = height
        self._canvas: FigureCanvasTkAgg | None = None
        self._figure: Figure | None = None

        ctk.CTkLabel(
            self,
            text=title,
            font=font_subheading(),
            text_color=p["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 4))

        self.body = ctk.CTkFrame(self, fg_color="transparent", height=height)
        self.body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.body.pack_propagate(False)

    def clear(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        if self._figure is not None:
            import matplotlib.pyplot as plt
            plt.close(self._figure)
            self._figure = None
        self._canvas = None

    def show_empty(self, message: str = "No data available for this period.") -> None:
        self.clear()
        p = get_palette(self.theme)
        ctk.CTkLabel(
            self.body,
            text=message,
            font=font_body(),
            text_color=p["text_muted"],
        ).pack(expand=True)

    def render_figure(self, fig: Figure) -> None:
        self.clear()
        self._figure = fig
        self._canvas = FigureCanvasTkAgg(fig, master=self.body)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill="both", expand=True)
