# Smart Inventory & Sales Management System

A desktop **Inventory, Purchasing, Sales & Profit Analytics** application built with **Python 3**, **Tkinter / ttk**, and **MySQL 8.0** using clean Object-Oriented Programming (OOP) and layered architecture.

---

## Key Features

- **Dashboard**: Real-time KPIs (Total Products, Customers, Suppliers, Sales Invoices, Total Revenue, Low-Stock Alerts) and Recent Transactions feed.
- **Product & Category Management**: Full CRUD, SKU/name/category search, purchase & selling prices, stock quantities, minimum stock alert thresholds, and category manager.
- **Customer Management**: Full CRUD, search by name/phone/email, and per-customer purchase history.
- **Supplier Management**: Full CRUD, search, contact details, and per-supplier purchase order history.
- **Sales & Invoicing (POS)**: Multi-product invoices, live subtotal/discount/grand total calculation using `decimal.Decimal`, atomic MySQL transactions with row-level locking (`FOR UPDATE`) to prevent negative stock, and printable HTML invoice generation.
- **Purchase Management (Stock-In)**: Record supplier purchases with multiple products, automatically increasing stock and updating unit cost inside a database transaction.
- **Reports & Profit Analytics**: Daily, Weekly, and Monthly sales & gross profit reports, best-selling products, low-stock alerts, and customer sales summary.

---

## Project Structure

```text
smart_inventory_system/
├── main.py                     # Application entry point & controller
├── database.py                 # MySQL connection pool & transaction manager
├── database.sql                # Complete normalized MySQL schema & seed data
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template (copy to .env)
├── README.md                   # Setup, configuration, and SQL test queries
├── assets/
│   ├── .gitkeep
│   └── invoices/               # Auto-generated printable HTML invoices
├── models/                     # Domain dataclasses
│   ├── __init__.py
│   ├── user.py
│   ├── category.py
│   ├── product.py
│   ├── customer.py
│   ├── supplier.py
│   ├── sale.py
│   └── purchase.py
├── services/                   # Business logic & parameterized SQL queries
│   ├── __init__.py
│   ├── auth_service.py
│   ├── dashboard_service.py
│   ├── category_service.py
│   ├── product_service.py
│   ├── customer_service.py
│   ├── supplier_service.py
│   ├── sale_service.py
│   ├── purchase_service.py
│   └── report_service.py
├── views/                      # Tkinter / ttk GUI views & reusable widgets
│   ├── __init__.py
│   ├── theme.py
│   ├── widgets.py
│   ├── login_view.py
│   ├── main_window.py
│   ├── dashboard_view.py
│   ├── product_view.py
│   ├── customer_view.py
│   ├── supplier_view.py
│   ├── sale_view.py
│   ├── purchase_view.py
│   └── report_view.py
└── utils/                      # Config, security, validation, formatting, invoices
    ├── __init__.py
    ├── config.py
    ├── security.py
    ├── validators.py
    ├── formatters.py
    └── invoice_generator.py
```

---

## 1. MySQL Database Setup

1. Ensure **MySQL Server 8.0+** is running (on Windows, verify `MySQL80` is **Running** in `services.msc`).
2. Open **MySQL Workbench** and connect to your local MySQL instance.
3. Open `database.sql` (`File -> Open SQL Script...`) and execute the entire script (`Ctrl+Shift+Enter`).
   - This creates the `inventory_system` database, all **9 normalized tables** with primary/foreign keys, `CHECK` constraints, and indexes, plus initial seed data.
   - Default login credentials: **`admin` / `admin123`**.

---

## 2. Environment Configuration

Copy `.env.example` to `.env` in `smart_inventory_system/` and set your MySQL credentials:

```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=inventory_system
DB_USER=root
DB_PASSWORD=your_mysql_password_here
APP_TITLE=Smart Inventory & Sales Management System
CURRENCY_SYMBOL=$
```

> **Note:** Never commit `.env` to Git. Credentials are loaded at runtime via `python-dotenv` in `utils/config.py`.

---

## 3. Installation & Running in PyCharm (Windows)

1. Open the `smart_inventory_system` folder in **PyCharm** (`File -> Open...`).
2. Configure a Python 3.x interpreter (`Settings -> Project -> Python Interpreter -> Add Interpreter -> Virtualenv Environment`).
3. Open the PyCharm **Terminal** and install dependencies:

```powershell
pip install -r requirements.txt
```

4. Run the application:

```powershell
python main.py
```

Or right-click `main.py` in PyCharm and select **Run 'main'**.

---

## 4. Sample SQL Queries to Test the Database

Run these queries in **MySQL Workbench** after creating a few sales and purchases:

```sql
USE inventory_system;

-- 1. View all products with category names and low-stock flag
SELECT p.sku, p.name, c.name AS category, p.stock_quantity, p.min_stock_alert,
       (p.stock_quantity <= p.min_stock_alert) AS is_low_stock
FROM products p
INNER JOIN categories c ON p.category_id = c.id
ORDER BY p.name;

-- 2. Inspect complete sales invoices with customer and cashier
SELECT s.invoice_number, s.sale_date, c.full_name AS customer,
       u.full_name AS cashier, s.subtotal, s.discount, s.grand_total
FROM sales s
INNER JOIN customers c ON s.customer_id = c.id
LEFT JOIN users u ON s.user_id = u.id
ORDER BY s.sale_date DESC;

-- 3. Calculate profit per product from recorded sale items
SELECT p.sku, p.name,
       SUM(si.quantity) AS units_sold,
       SUM(si.line_total) AS total_revenue,
       SUM(si.quantity * si.unit_cost) AS total_cost,
       SUM(si.line_total - (si.quantity * si.unit_cost)) AS gross_profit
FROM sale_items si
INNER JOIN products p ON si.product_id = p.id
GROUP BY p.id, p.sku, p.name
ORDER BY gross_profit DESC;

-- 4. Customer lifetime spend summary
SELECT c.full_name, COUNT(s.id) AS orders, COALESCE(SUM(s.grand_total), 0.00) AS total_spent
FROM customers c
LEFT JOIN sales s ON c.id = s.customer_id
GROUP BY c.id, c.full_name
ORDER BY total_spent DESC;
```
