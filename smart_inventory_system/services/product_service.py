"""Product CRUD and search service."""

from decimal import Decimal
from database import DatabaseManager
from models.product import Product
from utils.validators import parse_decimal, parse_int, require_non_empty


class ProductService:
    """Manages products and stock queries."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_all(self, search: str = "") -> list[Product]:
        """Return all products, optionally filtered by SKU, name, or category."""
        term = f"%{search.strip()}%"
        if search.strip():
            rows = self._db.fetch_all(
                """
                SELECT p.*, c.name AS category_name
                FROM products p
                INNER JOIN categories c ON p.category_id = c.id
                WHERE p.sku LIKE %s OR p.name LIKE %s OR c.name LIKE %s
                ORDER BY p.name ASC
                """,
                (term, term, term),
            )
        else:
            rows = self._db.fetch_all(
                """
                SELECT p.*, c.name AS category_name
                FROM products p
                INNER JOIN categories c ON p.category_id = c.id
                ORDER BY p.name ASC
                """
            )
        return [Product.from_row(r) for r in rows]

    def get_by_id(self, product_id: int) -> Product | None:
        """Fetch a single product by ID."""
        row = self._db.fetch_one(
            """
            SELECT p.*, c.name AS category_name
            FROM products p
            INNER JOIN categories c ON p.category_id = c.id
            WHERE p.id = %s
            """,
            (product_id,),
        )
        return Product.from_row(row) if row else None

    def create(
        self,
        sku: str,
        name: str,
        category_id: int,
        purchase_price: Decimal | str,
        selling_price: Decimal | str,
        stock_quantity: int | str,
        min_stock_alert: int | str,
        description: str = "",
    ) -> int:
        """Validate and insert a new product."""
        clean_sku = require_non_empty(sku, "SKU", max_length=50).upper()
        clean_name = require_non_empty(name, "Product Name", max_length=150)
        p_price = parse_decimal(purchase_price, "Purchase Price", allow_zero=True)
        s_price = parse_decimal(selling_price, "Selling Price", allow_zero=True)
        qty = parse_int(stock_quantity, "Stock Quantity", allow_zero=True)
        min_alert = parse_int(min_stock_alert, "Minimum Stock Alert", allow_zero=True)
        clean_desc = (description or "").strip()

        return self._db.execute(
            """
            INSERT INTO products
                (sku, name, category_id, purchase_price, selling_price,
                 stock_quantity, min_stock_alert, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                clean_sku,
                clean_name,
                category_id,
                p_price,
                s_price,
                qty,
                min_alert,
                clean_desc or None,
            ),
        )

    def update(
        self,
        product_id: int,
        sku: str,
        name: str,
        category_id: int,
        purchase_price: Decimal | str,
        selling_price: Decimal | str,
        stock_quantity: int | str,
        min_stock_alert: int | str,
        description: str = "",
    ) -> None:
        """Validate and update an existing product."""
        clean_sku = require_non_empty(sku, "SKU", max_length=50).upper()
        clean_name = require_non_empty(name, "Product Name", max_length=150)
        p_price = parse_decimal(purchase_price, "Purchase Price", allow_zero=True)
        s_price = parse_decimal(selling_price, "Selling Price", allow_zero=True)
        qty = parse_int(stock_quantity, "Stock Quantity", allow_zero=True)
        min_alert = parse_int(min_stock_alert, "Minimum Stock Alert", allow_zero=True)
        clean_desc = (description or "").strip()

        self._db.execute(
            """
            UPDATE products
            SET sku = %s,
                name = %s,
                category_id = %s,
                purchase_price = %s,
                selling_price = %s,
                stock_quantity = %s,
                min_stock_alert = %s,
                description = %s
            WHERE id = %s
            """,
            (
                clean_sku,
                clean_name,
                category_id,
                p_price,
                s_price,
                qty,
                min_alert,
                clean_desc or None,
                product_id,
            ),
        )

    def delete(self, product_id: int) -> None:
        """Delete a product by ID."""
        self._db.execute("DELETE FROM products WHERE id = %s", (product_id,))
