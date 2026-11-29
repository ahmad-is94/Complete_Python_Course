# FinTrack — Personal Finance Management System

FinTrack is a full-featured, multi-user **desktop personal finance management application** built with Python, CustomTkinter, SQLite, Matplotlib, Pandas, OpenPyXL, and ReportLab.

---

## Key Features

- **Secure Multi-User Authentication:** Registration, login, logout, `bcrypt` password hashing, show/hide password toggle, duplicate email prevention, and strict per-user data isolation.
- **Executive Financial Dashboard:** Real-time KPI cards (Current Balance, Total Income, Total Expenses, Monthly Income, Monthly Expenses, Monthly Savings Rate, Savings Goals Progress), date filters, quick actions, and 4 interactive Matplotlib charts.
- **Income & Expense Management:** Full CRUD, search, category/source/date filtering, sorting, and `ttk.Treeview` ledger.
- **Category Management:** 14 default categories (5 Income, 9 Expense) seeded per user, plus custom category creation with colors and icons, and referential protection against deleting used categories.
- **Budget Management:** Overall monthly and category-wise budgets with live progress bars, remaining balance, and overspend warnings.
- **Savings Goals:** Target amounts, target dates, contribution tracking, progress bars, and automatic goal completion.
- **Unified Transaction History:** Searchable, filterable, sortable, and paginated transaction ledger.
- **Reports, Export & Backup:** Daily, Weekly, Monthly, and Annual reports with Pie/Bar/Line charts; **CSV**, **Excel (`.xlsx`)**, and **PDF** exports; hot **SQLite Backup & Restore**.
- **Settings & Themes:** Dark and Light themes, Currency selection (default **PKR / Rs.**), Date format selection, Profile & Password updates.

---

## Architecture Overview

FinTrack follows a clean **4-Layer Modular Architecture**:

```text
FinTrack/
├── main.py                  # Desktop entry point
├── requirements.txt         # Python dependencies
├── pytest.ini               # Pytest configuration
├── assets/icons/            # Application icon (.ico / .png)
├── config/                  # Settings, writable AppData paths, Decimal/paisa helpers
├── database/                # SQLite connection manager, schema, migrations, hot backup
├── models/                  # Immutable dataclasses (User, Income, Expense, BudgetStatus, SavingsGoal)
├── services/                # Business logic (Auth, Finance, Budget, Savings, Analytics, Export)
├── ui/                      # CustomTkinter app, dark/light theme, reusable components, 10 pages
└── tests/                   # Automated pytest unit & integration tests
```

- **Financial Precision:** All monetary values are stored in SQLite as **integer paisa** (`100` paisa = `Rs. 1.00`) and parsed via `decimal.Decimal` to eliminate floating-point rounding errors.
- **Database Storage:** Stored in a writable user-data directory (`%LOCALAPPDATA%\FinTrack\fintrack.db` on Windows).

---

## Installation & Running (Development / PyCharm)

1. **Clone or open the project in PyCharm.**
2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Run the application:**
   ```powershell
   python main.py
   ```
4. **Run automated tests:**
   ```powershell
   python -m pytest -v
   ```

---

## Building the Windows Executable (`.exe`)

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --onefile --windowed `
  --name "FinTrack" `
  --icon "assets/icons/fintrack.ico" `
  --add-data "assets;assets" `
  main.py
```

The standalone executable will be generated at `dist\FinTrack.exe`.

---

## Known Limitations

- Designed for single-machine local SQLite storage (not cloud-synced).
- Custom fonts fall back to Windows `Segoe UI`.
