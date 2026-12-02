"""Transactional Purchase & Stock-In service."""

from datetime import datetime
from decimal import Decimal
import uuid
from database import DatabaseManager
from models.purchase import Purchase, PurchaseItem
from utils.validators import ValidationError, parse_decimal


class PurchaseService:
    """Handles supplier purchases, atomic stock increments, and history."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def generate_reference_number() -> str:
        """Generate a unique purchase reference number."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        suffix = uuid.uuid4().hex[:4].upper()
        return f"PO-{stamp}-{suffix}"

    def create_purchase(
        self,
        supplier_id: int,
        user_id: int | None,
        items: list[dict],
        notes: str = "",
    ) -> Purchase:
        """
        Record a supplier purchase atomically and increase product stock.

        Each entry in `items` must contain:
            {"product_id": int, "quantity": int, "unit_cost": Decimal}
        """
        if not items:
            raise ValidationError("Cannot record a purchase with no products.")

        ref_number = self.generate_reference_number()
        clean_notes = (notes or "").strip()[:255]

        with self._db.transaction() as cur:
            total_amount = Decimal("0.00")
            resolved_items: list[PurchaseItem] = []

            for entry in items:
                pid = int(entry["product_id"])
                qty = int(entry["quantity"])
                if qty <= 0:
                    raise ValidationError("Purchase quantity must be greater than zero.")
                unit_cost = parse_decimal(entry["unit_cost"], "Unit Cost", allow_zero=True)

                cur.execute(
                    "SELECT id, sku, name FROM products WHERE id = %s FOR UPDATE",
                    (pid,),
                )
                product = cur.fetchone()
                if not product:
                    raise ValidationError(f"Product ID {pid} no longer exists.")

                p_item = PurchaseItem(
                    product_id=pid,
                    quantity=qty,
                    unit_cost=unit_cost,
                    product_sku=product["sku"],
                    product_name=product["name"],
                )
                total_amount += p_item.line_total
                resolved_items.append(p_item)

            total_amount = total_amount.quantize(Decimal("0.01"))

            cur.execute(
                """
                INSERT INTO purchases (reference_number, supplier_id, user_id, total_amount, notes)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (ref_number, supplier_id, user_id, total_amount, clean_notes or None),
            )
            purchase_id = cur.lastrowid

            for item in resolved_items:
                cur.execute(
                    """
                    INSERT INTO purchase_items (purchase_id, product_id, quantity, unit_cost, line_total)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (purchase_id, item.product_id, item.quantity, item.unit_cost, item.line_total),
                )
                cur.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity + %s,
                        purchase_price = %s
                    WHERE id = %s
                    """,
                    (item.quantity, item.unit_cost, item.product_id),
                )

        purchase = self.get_purchase_by_id(purchase_id)
        assert purchase is not None
        return purchase

    def get_all(self, search: str = "") -> list[Purchase]:
        """Return all purchases, optionally filtered by reference number or supplier."""
        if search.strip():
            term = f"%{search.strip()}%"
            rows = self._db.fetch_all(
                """
                SELECT p.*, s.company_name AS supplier_name, u.full_name AS user_name
                FROM purchases p
                INNER JOIN suppliers s ON p.supplier_id = s.id
                LEFT JOIN users u ON p.user_id = u.id
                WHERE p.reference_number LIKE %s OR s.company_name LIKE %s
                ORDER BY p.purchase_date DESC
                """,
                (term, term),
            )
        else:
            rows = self._db.fetch_all(
                """
                SELECT p.*, s.company_name AS supplier_name, u.full_name AS user_name
                FROM purchases p
                INNER JOIN suppliers s ON p.supplier_id = s.id
                LEFT JOIN users u ON p.user_id = u.id
                ORDER BY p.purchase_date DESC
                """
            )
        return [Purchase.from_row(r) for r in rows]

    def get_purchase_by_id(self, purchase_id: int) -> Purchase | None:
        """Fetch a complete Purchase with its PurchaseItems."""
        header = self._db.fetch_one(
            """
            SELECT p.*, s.company_name AS supplier_name, u.full_name AS user_name
            FROM purchases p
            INNER JOIN suppliers s ON p.supplier_id = s.id
            LEFT JOIN users u ON p.user_id = u.id
            WHERE p.id = %s
            """,
            (purchase_id,),
        )
        if not header:
            return None

        purchase = Purchase.from_row(header)
        item_rows = self._db.fetch_all(
            """
            SELECT pi.*, p.sku AS product_sku, p.name AS product_name
            FROM purchase_items pi
            INNER JOIN products p ON pi.product_id = p.id
            WHERE pi.purchase_id = %s
            ORDER BY pi.id ASC
            """,
            (purchase_id,),
        )
        purchase.items = [PurchaseItem.from_row(r) for r in item_rows]
        return purchase
