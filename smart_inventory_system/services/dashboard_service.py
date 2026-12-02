"""Dashboard KPI and alert queries."""

from dataclasses import dataclass
from decimal import Decimal
from database import DatabaseManager
from models.product import Product
from utils.formatters import to_decimal


@dataclass
class DashboardStats:
    """Live summary metrics queried from the database."""

    total_products: int
    total_customers: int
    total_suppliers: int
    total_sales: int
    total_revenue: Decimal
    low_stock_count: int


class DashboardService:
    """Provides real-time KPIs, low-stock alerts, and recent transactions."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_stats(self) -> DashboardStats:
        """Fetch live aggregate counts and revenue from MySQL."""
        row = self._db.fetch_one(
            """
            SELECT
                (SELECT COUNT(*) FROM products) AS total_products,
                (SELECT COUNT(*) FROM customers) AS total_customers,
                (SELECT COUNT(*) FROM suppliers) AS total_suppliers,
                (SELECT COUNT(*) FROM sales) AS total_sales,
                (SELECT COALESCE(SUM(grand_total), 0.00) FROM sales) AS total_revenue,
                (SELECT COUNT(*) FROM products WHERE stock_quantity <= min_stock_alert) AS low_stock_count
            """
        )
        assert row is not None
        return DashboardStats(
            total_products=int(row["total_products"]),
            total_customers=int(row["total_customers"]),
            total_suppliers=int(row["total_suppliers"]),
            total_sales=int(row["total_sales"]),
            total_revenue=to_decimal(row["total_revenue"]),
            low_stock_count=int(row["low_stock_count"]),
        )

    def get_low_stock_products(self, limit: int = 20) -> list[Product]:
        """Return products whose stock is at or below minimum alert threshold."""
        rows = self._db.fetch_all(
            """
            SELECT p.*, c.name AS category_name
            FROM products p
            INNER JOIN categories c ON p.category_id = c.id
            WHERE p.stock_quantity <= p.min_stock_alert
            ORDER BY p.stock_quantity ASC, p.name ASC
            LIMIT %s
            """,
            (limit,),
        )
        return [Product.from_row(r) for r in rows]

    def get_recent_transactions(self, limit: int = 15) -> list[dict]:
        """Return combined recent sales and purchase transactions."""
        return self._db.fetch_all(
            """
            SELECT 'Sale' AS tx_type,
                   s.invoice_number AS reference,
                   c.full_name AS party_name,
                   s.grand_total AS amount,
                   s.sale_date AS tx_date
            FROM sales s
            INNER JOIN customers c ON s.customer_id = c.id
            UNION ALL
            SELECT 'Purchase' AS tx_type,
                   p.reference_number AS reference,
                   sup.company_name AS party_name,
                   p.total_amount AS amount,
                   p.purchase_date AS tx_date
            FROM purchases p
            INNER JOIN suppliers sup ON p.supplier_id = sup.id
            ORDER BY tx_date DESC
            LIMIT %s
            """,
            (limit,),
        )
