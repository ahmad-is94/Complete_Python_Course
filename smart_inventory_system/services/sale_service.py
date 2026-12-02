"""Transactional Sales & Invoicing service."""

from datetime import datetime
from decimal import Decimal
import uuid
from database import DatabaseManager
from models.sale import Sale, SaleItem
from utils.formatters import to_decimal
from utils.validators import ValidationError, parse_decimal


class SaleService:
    """Handles sales invoice creation, atomic stock deduction, and history."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def generate_invoice_number() -> str:
        """Generate a unique human-readable invoice number."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        suffix = uuid.uuid4().hex[:4].upper()
        return f"INV-{stamp}-{suffix}"

    def create_sale(
        self,
        customer_id: int,
        user_id: int | None,
        items: list[dict],
        discount: Decimal | str = Decimal("0.00"),
        notes: str = "",
    ) -> Sale:
        """
        Create a sales invoice atomically.

        Each entry in `items` must contain:
            {"product_id": int, "quantity": int, "unit_price": Decimal (optional)}
        """
        if not items:
            raise ValidationError("Cannot create an invoice with no products.")

        discount_dec = parse_decimal(discount, "Discount", allow_zero=True)
        invoice_number = self.generate_invoice_number()
        clean_notes = (notes or "").strip()[:255]

        # Merge duplicate product_ids if any
        merged: dict[int, int] = {}
        custom_prices: dict[int, Decimal] = {}
        for entry in items:
            pid = int(entry["product_id"])
            qty = int(entry["quantity"])
            if qty <= 0:
                raise ValidationError("Item quantity must be greater than zero.")
            merged[pid] = merged.get(pid, 0) + qty
            if "unit_price" in entry and entry["unit_price"] is not None:
                custom_prices[pid] = parse_decimal(entry["unit_price"], "Unit Price", allow_zero=True)

        with self._db.transaction() as cur:
            subtotal = Decimal("0.00")
            resolved_items: list[SaleItem] = []

            for pid, qty in merged.items():
                # Lock product row to prevent concurrent overselling
                cur.execute(
                    """
                    SELECT id, sku, name, purchase_price, selling_price, stock_quantity
                    FROM products
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (pid,),
                )
                product = cur.fetchone()
                if not product:
                    raise ValidationError(f"Product ID {pid} no longer exists.")

                available = int(product["stock_quantity"])
                if qty > available:
                    raise ValidationError(
                        f"Insufficient stock for '{product['name']}'. "
                        f"Requested: {qty}, Available: {available}."
                    )

                unit_price = custom_prices.get(pid, to_decimal(product["selling_price"]))
                unit_cost = to_decimal(product["purchase_price"])
                sale_item = SaleItem(
                    product_id=pid,
                    quantity=qty,
                    unit_price=unit_price,
                    unit_cost=unit_cost,
                    product_sku=product["sku"],
                    product_name=product["name"],
                )
                subtotal += sale_item.line_total
                resolved_items.append(sale_item)

            if discount_dec > subtotal:
                raise ValidationError("Discount cannot exceed the invoice subtotal.")

            grand_total = (subtotal - discount_dec).quantize(Decimal("0.01"))

            cur.execute(
                """
                INSERT INTO sales (invoice_number, customer_id, user_id, subtotal, discount, grand_total, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    invoice_number,
                    customer_id,
                    user_id,
                    subtotal,
                    discount_dec,
                    grand_total,
                    clean_notes or None,
                ),
            )
            sale_id = cur.lastrowid

            for item in resolved_items:
                cur.execute(
                    """
                    INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, unit_cost, line_total)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        sale_id,
                        item.product_id,
                        item.quantity,
                        item.unit_price,
                        item.unit_cost,
                        item.line_total,
                    ),
                )
                cur.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity - %s
                    WHERE id = %s AND stock_quantity >= %s
                    """,
                    (item.quantity, item.product_id, item.quantity),
                )
                if cur.rowcount != 1:
                    raise ValidationError(
                        f"Stock update failed for '{item.product_name}' due to insufficient stock."
                    )

        sale = self.get_sale_by_id(sale_id)
        assert sale is not None
        return sale

    def get_all(self, search: str = "") -> list[Sale]:
        """Return all sales invoices, optionally filtered by invoice number or customer."""
        if search.strip():
            term = f"%{search.strip()}%"
            rows = self._db.fetch_all(
                """
                SELECT s.*, c.full_name AS customer_name, u.full_name AS user_name
                FROM sales s
                INNER JOIN customers c ON s.customer_id = c.id
                LEFT JOIN users u ON s.user_id = u.id
                WHERE s.invoice_number LIKE %s OR c.full_name LIKE %s
                ORDER BY s.sale_date DESC
                """,
                (term, term),
            )
        else:
            rows = self._db.fetch_all(
                """
                SELECT s.*, c.full_name AS customer_name, u.full_name AS user_name
                FROM sales s
                INNER JOIN customers c ON s.customer_id = c.id
                LEFT JOIN users u ON s.user_id = u.id
                ORDER BY s.sale_date DESC
                """
            )
        return [Sale.from_row(r) for r in rows]

    def get_sale_by_id(self, sale_id: int) -> Sale | None:
        """Fetch a complete Sale with its SaleItems."""
        header = self._db.fetch_one(
            """
            SELECT s.*, c.full_name AS customer_name, u.full_name AS user_name
            FROM sales s
            INNER JOIN customers c ON s.customer_id = c.id
            LEFT JOIN users u ON s.user_id = u.id
            WHERE s.id = %s
            """,
            (sale_id,),
        )
        if not header:
            return None

        sale = Sale.from_row(header)
        item_rows = self._db.fetch_all(
            """
            SELECT si.*, p.sku AS product_sku, p.name AS product_name
            FROM sale_items si
            INNER JOIN products p ON si.product_id = p.id
            WHERE si.sale_id = %s
            ORDER BY si.id ASC
            """,
            (sale_id,),
        )
        sale.items = [SaleItem.from_row(r) for r in item_rows]
        return sale
