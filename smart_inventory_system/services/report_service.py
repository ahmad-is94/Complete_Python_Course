"""Business intelligence and sales/profit reporting service."""

from database import DatabaseManager


class ReportService:
    """Generates sales, revenue, profit, best-seller, and stock reports."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_sales_summary(self, period: str = "daily") -> list[dict]:
        """
        Return grouped sales & profit report for 'daily', 'weekly', or 'monthly'.

        Profit is computed from recorded sale_items.unit_price vs unit_cost,
        accounting for invoice-level discounts.
        """
        if period == "daily":
            bucket_expr = "DATE_FORMAT(s.sale_date, '%Y-%m-%d')"
            days_back = 30
        elif period == "weekly":
            bucket_expr = "DATE_FORMAT(s.sale_date, '%x-W%v')"
            days_back = 90
        elif period == "monthly":
            bucket_expr = "DATE_FORMAT(s.sale_date, '%Y-%m')"
            days_back = 365
        else:
            raise ValueError("Period must be 'daily', 'weekly', or 'monthly'.")

        return self._db.fetch_all(
            f"""
            SELECT
                {bucket_expr} AS period_label,
                COUNT(DISTINCT s.id) AS invoice_count,
                COALESCE(SUM(s.grand_total), 0.00) AS total_revenue,
                COALESCE(SUM(item_agg.total_cost), 0.00) AS total_cost,
                COALESCE(SUM(s.grand_total) - SUM(item_agg.total_cost), 0.00) AS gross_profit
            FROM sales s
            LEFT JOIN (
                SELECT sale_id, SUM(quantity * unit_cost) AS total_cost
                FROM sale_items
                GROUP BY sale_id
            ) item_agg ON s.id = item_agg.sale_id
            WHERE s.sale_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            GROUP BY period_label
            ORDER BY period_label DESC
            """,
            (days_back,),
        )

    def get_overall_financials(self) -> dict:
        """Return all-time total invoices, revenue, cost, and profit."""
        row = self._db.fetch_one(
            """
            SELECT
                COUNT(DISTINCT s.id) AS total_invoices,
                COALESCE(SUM(s.grand_total), 0.00) AS total_revenue,
                COALESCE(SUM(item_agg.total_cost), 0.00) AS total_cost,
                COALESCE(SUM(s.grand_total) - SUM(item_agg.total_cost), 0.00) AS total_profit
            FROM sales s
            LEFT JOIN (
                SELECT sale_id, SUM(quantity * unit_cost) AS total_cost
                FROM sale_items
                GROUP BY sale_id
            ) item_agg ON s.id = item_agg.sale_id
            """
        )
        return row or {
            "total_invoices": 0,
            "total_revenue": 0,
            "total_cost": 0,
            "total_profit": 0,
        }

    def get_best_selling_products(self, limit: int = 20) -> list[dict]:
        """Return top-selling products ranked by units sold and revenue."""
        return self._db.fetch_all(
            """
            SELECT
                p.sku,
                p.name AS product_name,
                c.name AS category_name,
                COALESCE(SUM(si.quantity), 0) AS units_sold,
                COALESCE(SUM(si.line_total), 0.00) AS revenue,
                COALESCE(SUM(si.line_total - (si.quantity * si.unit_cost)), 0.00) AS profit
            FROM sale_items si
            INNER JOIN products p ON si.product_id = p.id
            INNER JOIN categories c ON p.category_id = c.id
            GROUP BY p.id, p.sku, p.name, c.name
            ORDER BY units_sold DESC, revenue DESC
            LIMIT %s
            """,
            (limit,),
        )

    def get_low_stock_products(self) -> list[dict]:
        """Return products at or below minimum stock alert threshold."""
        return self._db.fetch_all(
            """
            SELECT
                p.sku,
                p.name AS product_name,
                c.name AS category_name,
                p.stock_quantity,
                p.min_stock_alert,
                p.purchase_price,
                p.selling_price
            FROM products p
            INNER JOIN categories c ON p.category_id = c.id
            WHERE p.stock_quantity <= p.min_stock_alert
            ORDER BY p.stock_quantity ASC, p.name ASC
            """
        )

    def get_customer_sales_summary(self) -> list[dict]:
        """Return customer sales history aggregated by customer."""
        return self._db.fetch_all(
            """
            SELECT
                c.full_name,
                c.phone,
                COUNT(s.id) AS total_orders,
                COALESCE(SUM(s.grand_total), 0.00) AS total_spent,
                MAX(s.sale_date) AS last_purchase_date
            FROM customers c
            LEFT JOIN sales s ON c.id = s.customer_id
            GROUP BY c.id, c.full_name, c.phone
            ORDER BY total_spent DESC, c.full_name ASC
            """
        )
