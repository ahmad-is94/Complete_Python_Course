"""Main CustomTkinter application controller for FinTrack."""

from __future__ import annotations

import customtkinter as ctk

from config.settings import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_HEIGHT,
    MIN_WIDTH,
    WINDOW_TITLE,
    get_resource_path,
)
from database import DatabaseManager, initialize_database
from models.user import User, UserSettings
from services import (
    AnalyticsService,
    AuthService,
    BudgetService,
    ExportService,
    FinanceService,
    SavingsService,
)
from ui.components import Sidebar, ToastNotification
from ui.pages import (
    BudgetsPage,
    CategoriesPage,
    DashboardPage,
    ExpensesPage,
    IncomePage,
    LoginPage,
    RegisterPage,
    ReportsPage,
    SavingsPage,
    SettingsPage,
    TransactionsPage,
)
from ui.styles.theme import apply_treeview_style, get_palette


class FinTrackApp(ctk.CTk):
    """Top-level desktop window, session manager, and page router."""

    def __init__(self, db_manager: DatabaseManager | None = None) -> None:
        super().__init__()
        self.db = db_manager or DatabaseManager()
        initialize_database(self.db)

        # Services
        self.auth_service = AuthService(self.db)
        self.finance_service = FinanceService(self.db)
        self.budget_service = BudgetService(self.db)
        self.savings_service = SavingsService(self.db)
        self.analytics_service = AnalyticsService(self.db)
        self.export_service = ExportService(self.db)

        # Session state
        self.current_user: User | None = None
        self.settings: UserSettings = UserSettings(user_id=0)
        self.theme: str = "dark"
        self.active_route: str = "dashboard"

        # Window setup
        self.title(WINDOW_TITLE)
        self.geometry(f"{DEFAULT_WIDTH}x{DEFAULT_HEIGHT}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self._load_window_icon()

        ctk.set_appearance_mode(self.theme)
        apply_treeview_style(self.theme)

        self.root_container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.root_container.pack(fill="both", expand=True)

        self.sidebar: Sidebar | None = None
        self.content_area: ctk.CTkFrame | None = None
        self.current_page = None

        self.show_login()

    def _load_window_icon(self) -> None:
        ico_path = get_resource_path("assets/icons/fintrack.ico")
        if ico_path.exists():
            try:
                self.iconbitmap(str(ico_path))
            except Exception:
                pass

    def _clear_root(self) -> None:
        for child in self.root_container.winfo_children():
            child.destroy()
        self.sidebar = None
        self.content_area = None
        self.current_page = None

    def show_toast(self, message: str, *, kind: str = "info") -> None:
        ToastNotification(self, message, kind=kind, theme=self.theme)

    def show_login(self) -> None:
        self._clear_root()
        page = LoginPage(self.root_container, self)
        page.pack(fill="both", expand=True)
        self.current_page = page

    def show_register(self) -> None:
        self._clear_root()
        page = RegisterPage(self.root_container, self)
        page.pack(fill="both", expand=True)
        self.current_page = page

    def on_login_success(self, user: User) -> None:
        self.current_user = user
        self.settings = self.auth_service.get_settings(user.id)
        self.theme = self.settings.theme
        ctk.set_appearance_mode(self.theme)
        apply_treeview_style(self.theme)
        self.rebuild_shell("dashboard")

    def rebuild_shell(self, route: str = "dashboard") -> None:
        if self.current_user is None:
            self.show_login()
            return
        self._clear_root()
        p = get_palette(self.theme)
        self.root_container.configure(fg_color=p["bg_app"])

        self.sidebar = Sidebar(
            self.root_container,
            user_name=self.current_user.full_name,
            user_email=self.current_user.email,
            theme=self.theme,
            on_navigate=self.navigate,
            on_toggle_theme=self.toggle_theme,
            on_logout=self.logout,
        )
        self.sidebar.pack(side="left", fill="y")

        self.content_area = ctk.CTkFrame(self.root_container, fg_color=p["bg_app"], corner_radius=0)
        self.content_area.pack(side="right", fill="both", expand=True)

        self.navigate(route)

    def navigate(self, route: str) -> None:
        if self.current_user is None or self.content_area is None:
            return
        self.active_route = route
        if self.sidebar:
            self.sidebar.set_active(route)

        for child in self.content_area.winfo_children():
            child.destroy()

        page_map = {
            "dashboard": DashboardPage,
            "income": IncomePage,
            "expenses": ExpensesPage,
            "budgets": BudgetsPage,
            "savings": SavingsPage,
            "transactions": TransactionsPage,
            "categories": CategoriesPage,
            "reports": ReportsPage,
            "settings": SettingsPage,
        }
        page_cls = page_map.get(route, DashboardPage)
        self.current_page = page_cls(self.content_area, self)
        self.current_page.pack(fill="both", expand=True)

    def toggle_theme(self) -> None:
        new_theme = "light" if self.theme == "dark" else "dark"
        if self.current_user is not None:
            new_settings = self.auth_service.update_settings(
                self.current_user.id,
                currency=self.settings.currency,
                theme=new_theme,
                date_format=self.settings.date_format,
            )
            self.apply_settings(new_settings, current_route=self.active_route)
        else:
            self.theme = new_theme
            ctk.set_appearance_mode(self.theme)
            apply_treeview_style(self.theme)

    def apply_settings(self, new_settings: UserSettings, current_route: str = "settings") -> None:
        self.settings = new_settings
        self.theme = new_settings.theme
        ctk.set_appearance_mode(self.theme)
        apply_treeview_style(self.theme)
        self.rebuild_shell(current_route)

    def logout(self) -> None:
        self.current_user = None
        self.settings = UserSettings(user_id=0)
        self.active_route = "dashboard"
        self.show_login()
