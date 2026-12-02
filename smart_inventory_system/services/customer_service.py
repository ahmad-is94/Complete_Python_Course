"""Customer CRUD and purchase history service."""

from database import DatabaseManager
from models.customer import Customer
from utils.validators import require_non_empty, validate_optional_email, validate_phone


class CustomerService:
    """Manages customers and their sales history."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_all(self, search: str = "") -> list[Customer]:
        """Return all customers, optionally filtered by name, phone, or email."""
        if search.strip():
            term = f"%{search.strip()}%"
            rows = self._db.fetch_all(
                """
                SELECT * FROM customers
                WHERE full_name LIKE %s OR phone LIKE %s OR email LIKE %s
                ORDER BY full_name ASC
                """,
                (term, term, term),
            )
        else:
            rows = self._db.fetch_all("SELECT * FROM customers ORDER BY full_name ASC")
        return [Customer.from_row(r) for r in rows]

    def create(
        self,
        full_name: str,
        phone: str,
        email: str = "",
        address: str = "",
    ) -> int:
        """Create a new customer."""
        clean_name = require_non_empty(full_name, "Full Name", max_length=150)
        clean_phone = validate_phone(phone, "Phone")
        clean_email = validate_optional_email(email, "Email")
        clean_addr = (address or "").strip()[:255]

        return self._db.execute(
            """
            INSERT INTO customers (full_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            """,
            (clean_name, clean_phone, clean_email, clean_addr or None),
        )

    def update(
        self,
        customer_id: int,
        full_name: str,
        phone: str,
        email: str = "",
        address: str = "",
    ) -> None:
        """Update an existing customer."""
        clean_name = require_non_empty(full_name, "Full Name", max_length=150)
        clean_phone = validate_phone(phone, "Phone")
        clean_email = validate_optional_email(email, "Email")
        clean_addr = (address or "").strip()[:255]

        self._db.execute(
            """
            UPDATE customers
            SET full_name = %s, phone = %s, email = %s, address = %s
            WHERE id = %s
            """,
            (clean_name, clean_phone, clean_email, clean_addr or None, customer_id),
        )

    def delete(self, customer_id: int) -> None:
        """Delete a customer by ID."""
        self._db.execute("DELETE FROM customers WHERE id = %s", (customer_id,))

    def get_purchase_history(self, customer_id: int) -> list[dict]:
        """Return all sales invoices for a given customer."""
        return self._db.fetch_all(
            """
            SELECT s.id, s.invoice_number, s.sale_date, s.subtotal, s.discount, s.grand_total,
                   COUNT(si.id) AS item_count
            FROM sales s
            LEFT JOIN sale_items si ON s.id = si.sale_id
            WHERE s.customer_id = %s
            GROUP BY s.id, s.invoice_number, s.sale_date, s.subtotal, s.discount, s.grand_total
            ORDER BY s.sale_date DESC
            """,
            (customer_id,),
        )
