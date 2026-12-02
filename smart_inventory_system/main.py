"""Entry point for the Smart Inventory & Sales Management System."""

import tkinter as tk
from tkinter import messagebox
from database import DatabaseError, DatabaseManager
from models.user import User
from services.auth_service import AuthService
from utils.config import AppConfig, load_config
from views.login_view import LoginView
from views.main_window import MainWindow
from views.theme import Theme, configure_ttk_styles


class InventoryApplication:
    """Top-level Tkinter application controller."""

    def __init__(self) -> None:
        self._config: AppConfig = load_config()
        self._db = DatabaseManager(self._config.db)
        self._auth_service = AuthService(self._db)

        self._root = tk.Tk()
        self._root.title(self._config.title)
        self._root.geometry("1240x760")
        self._root.minsize(1024, 640)
        self._root.configure(bg=Theme.BG_CANVAS)

        configure_ttk_styles(self._root)
        self._active_screen: tk.Widget | None = None

    def run(self) -> None:
        """Verify MySQL connectivity and launch the GUI event loop."""
        try:
            self._db.test_connection()
        except DatabaseError as exc:
            messagebox.showerror(
                "Database Connection Failed",
                f"{exc}\n\nPlease verify MySQL Server is running, database.sql has been imported, "
                "and your .env file has the correct credentials.",
                parent=self._root,
            )
            self._root.destroy()
            return

        self._show_login()
        self._root.mainloop()

    def _clear_screen(self) -> None:
        if self._active_screen is not None:
            self._active_screen.destroy()
            self._active_screen = None

    def _show_login(self) -> None:
        self._clear_screen()
        login = LoginView(
            self._root,
            self._auth_service,
            on_success=self._on_login_success,
            app_title=self._config.title,
        )
        login.pack(fill="both", expand=True)
        self._active_screen = login

    def _on_login_success(self, user: User) -> None:
        self._clear_screen()
        main_win = MainWindow(
            self._root,
            self._db,
            self._config,
            current_user=user,
            on_logout=self._show_login,
        )
        main_win.pack(fill="both", expand=True)
        self._active_screen = main_win


def main() -> None:
    """Application entry point."""
    app = InventoryApplication()
    app.run()


if __name__ == "__main__":
    main()
