"""Login modal/window view."""

import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseError
from models.user import User
from services.auth_service import AuthService
from utils.validators import ValidationError
from views.theme import Theme


class LoginView(tk.Frame):
    """Centered login screen for authenticating staff/admin users."""

    def __init__(
        self,
        parent: tk.Misc,
        auth_service: AuthService,
        on_success: callable,
        app_title: str,
    ) -> None:
        super().__init__(parent, bg=Theme.BG_CANVAS)
        self._auth = auth_service
        self._on_success = on_success

        card = tk.Frame(
            self,
            bg=Theme.BG_CARD,
            highlightbackground="#CBD5E1",
            highlightthickness=1,
            padx=36,
            pady=32,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=400)

        tk.Label(
            card,
            text=app_title,
            bg=Theme.BG_CARD,
            fg=Theme.PRIMARY,
            font=(Theme.FONT_FAMILY, 13, "bold"),
            wraplength=320,
            justify="center",
        ).pack(pady=(0, 6))

        tk.Label(
            card,
            text="Sign in to continue",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_MUTED,
            font=Theme.FONT_BODY,
        ).pack(pady=(0, 20))

        tk.Label(card, text="Username", bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY, anchor="w").pack(fill="x")
        self._username_var = tk.StringVar(value="admin")
        user_entry = ttk.Entry(card, textvariable=self._username_var)
        user_entry.pack(fill="x", pady=(4, 12))

        tk.Label(card, text="Password", bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY, anchor="w").pack(fill="x")
        self._password_var = tk.StringVar()
        pass_entry = ttk.Entry(card, textvariable=self._password_var, show="*")
        pass_entry.pack(fill="x", pady=(4, 18))
        pass_entry.focus_set()

        ttk.Button(
            card,
            text="Sign In",
            style="Primary.TButton",
            command=self._submit,
        ).pack(fill="x")

        tk.Label(
            card,
            text="Default: admin / admin123",
            bg=Theme.BG_CARD,
            fg=Theme.TEXT_MUTED,
            font=Theme.FONT_SMALL,
        ).pack(pady=(14, 0))

        user_entry.bind("<Return>", lambda _e: self._submit())
        pass_entry.bind("<Return>", lambda _e: self._submit())

    def _submit(self) -> None:
        try:
            user: User | None = self._auth.authenticate(
                self._username_var.get(),
                self._password_var.get(),
            )
        except ValidationError as exc:
            messagebox.showwarning("Validation Error", str(exc), parent=self)
            return
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        if not user:
            messagebox.showerror(
                "Authentication Failed",
                "Invalid username or password, or account is inactive.",
                parent=self,
            )
            return

        self._on_success(user)
