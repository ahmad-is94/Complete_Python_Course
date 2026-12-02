"""Reusable Tkinter/ttk widgets for cards, searchable tables, and modal dialogs."""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable
from views.theme import Theme


class KpiCard(tk.Frame):
    """Dashboard metric card with a colored top accent bar."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        accent_color: str = Theme.PRIMARY,
    ) -> None:
        super().__init__(
            parent,
            bg=Theme.BG_CARD,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
        )
        accent = tk.Frame(self, bg=accent_color, height=4)
        accent.pack(fill="x", side="top")

        body = tk.Frame(self, bg=Theme.BG_CARD, padx=16, pady=12)
        body.pack(fill="both", expand=True)

        self._title_lbl = tk.Label(
            body,
            text=title,
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_MUTED,
            font=Theme.FONT_SMALL,
            anchor="w",
        )
        self._title_lbl.pack(fill="x")

        self._value_lbl = tk.Label(
            body,
            text="0",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_KPI,
            anchor="w",
        )
        self._value_lbl.pack(fill="x", pady=(6, 0))

    def set_value(self, value: str) -> None:
        """Update the displayed KPI value."""
        self._value_lbl.config(text=value)


class SearchBar(ttk.Frame):
    """Reusable search input with Search and Clear buttons."""

    def __init__(
        self,
        parent: tk.Misc,
        placeholder: str = "Search...",
        on_search: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_search = on_search
        self._var = tk.StringVar()

        ttk.Label(self, text="Search:").pack(side="left", padx=(0, 6))
        self._entry = ttk.Entry(self, textvariable=self._var, width=32)
        self._entry.pack(side="left", padx=(0, 6))
        self._entry.bind("<Return>", lambda _e: self._trigger())

        ttk.Button(
            self,
            text="Search",
            style="Primary.TButton",
            command=self._trigger,
        ).pack(side="left", padx=(0, 4))

        ttk.Button(
            self,
            text="Clear",
            style="Secondary.TButton",
            command=self.clear,
        ).pack(side="left")

        if placeholder:
            self._entry.focus_set()

    def _trigger(self) -> None:
        if self._on_search:
            self._on_search(self._var.get())

    def clear(self) -> None:
        """Reset search query and trigger refresh."""
        self._var.set("")
        self._trigger()

    def get_query(self) -> str:
        """Return current search text."""
        return self._var.get()


class DataTable(ttk.Frame):
    """Scrollable ttk.Treeview wrapper with zebra striping and selection helpers."""

    def __init__(
        self,
        parent: tk.Misc,
        columns: list[tuple[str, str, int, str]],
        on_double_click: Callable[[str], None] | None = None,
        on_select: Callable[[str], None] | None = None,
        height: int = 14,
    ) -> None:
        """
        Initialize table.

        `columns`: list of (col_id, heading_text, width, anchor)
        """
        super().__init__(parent)
        self._on_double_click = on_double_click
        self._on_select = on_select

        col_ids = [c[0] for c in columns]
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            selectmode="browse",
            height=height,
        )
        for col_id, heading, width, anchor in columns:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, minwidth=max(50, width // 2), anchor=anchor)

        self.tree.tag_configure("odd", background=Theme.BG_CARD)
        self.tree.tag_configure("even", background=Theme.ROW_ALT)
        self.tree.tag_configure("low_stock", background=Theme.ROW_LOW_STOCK)

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        if self._on_double_click:
            self.tree.bind("<Double-1>", self._handle_double_click)
        if self._on_select:
            self.tree.bind("<<TreeviewSelect>>", self._handle_select)

    def set_rows(self, rows: Iterable[tuple[str, tuple, str | None]]) -> None:
        """
        Populate the table.

        Each item in `rows` is `(iid, values_tuple, optional_tag)`.
        """
        self.tree.delete(*self.tree.get_children())
        for idx, (iid, values, custom_tag) in enumerate(rows):
            tag = custom_tag if custom_tag else ("even" if idx % 2 == 0 else "odd")
            self.tree.insert("", "end", iid=str(iid), values=values, tags=(tag,))

    def get_selected_id(self) -> str | None:
        """Return the selected row's iid or None."""
        sel = self.tree.selection()
        return sel[0] if sel else None

    def _handle_double_click(self, _event: tk.Event) -> None:
        iid = self.get_selected_id()
        if iid and self._on_double_click:
            self._on_double_click(iid)

    def _handle_select(self, _event: tk.Event) -> None:
        iid = self.get_selected_id()
        if iid and self._on_select:
            self._on_select(iid)


class FormDialog(tk.Toplevel):
    """Centered modal dialog base class."""

    def __init__(self, parent: tk.Misc, title: str, width: int = 460, height: int = 420) -> None:
        super().__init__(parent)
        self.title(title)
        self.configure(bg=Theme.BG_CARD)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.resizable(False, False)

        self.update_idletasks()
        px = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        py = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{px}+{py}")
        self.bind("<Escape>", lambda _e: self.destroy())
