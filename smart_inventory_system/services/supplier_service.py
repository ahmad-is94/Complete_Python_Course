"""Supplier CRUD and purchase history service."""

from database import DatabaseManager
from models.supplier import Supplier
from utils.validators import require_non_empty, validate_optional_email, validate_phone


class SupplierService:
    """Manages suppliers and their purchase history."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_all(self, search: str = "") -> list[Supplier]:
        """Return all suppliers, optionally filtered by company, contact, or phone."""
        if search.strip():
            term = f"%{search.strip()}%"
            rows = self._db.fetch_all(
                """
                SELECT * FROM suppliers
                WHERE company_name LIKE %s OR contact_person LIKE %s OR phone LIKE %s
                ORDER BY company_name ASC
                """,
                (term, term, term),
            )
        else:
            rows = self._db.fetch_all("SELECT * FROM suppliers ORDER BY company_name ASC")
        return [Supplier.from_row(r) for r in rows]

    def create(
        self,
        company_name: str,
        contact_person: str,
        phone: str,
        email: str = "",
        address: str = "",
    ) -> int:
        """Create a new supplier."""
        clean_company = require_non_empty(company_name, "Company Name", max_length=150)
        clean_contact = require_non_empty(contact_person, "Contact Person", max_length=120)
        clean_phone = validate_phone(phone, "Phone")
        clean_email = validate_optional_email(email, "Email")
        clean_addr = (address or "").strip()[:255]

        return self._db.execute(
            """
            INSERT INTO suppliers (company_name, contact_person, phone, email, address)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (clean_company, clean_contact, clean_phone, clean_email, clean_addr or None),
        )

    def update(
        self,
        supplier_id: int,
        company_name: str,
        contact_person: str,
        phone: str,
        email: str = "",
        address: str = "",
    ) -> None:
        """Update an existing supplier."""
        clean_company = require_non_empty(company_name, "Company Name", max_length=150)
        clean_contact = require_non_empty(contact_person, "Contact Person", max_length=120)
        clean_phone = validate_phone(phone, "Phone")
        clean_email = validate_optional_email(email, "Email")
        clean_addr = (address or "").strip()[:255]

        self._db.execute(
            """
            UPDATE suppliers
            SET company_name = %s, contact_person = %s, phone = %s, email = %s, address = %s
            WHERE id = %s
            """,
            (clean_company, clean_contact, clean_phone, clean_email, clean_addr or None, supplier_id),
        )

    def delete(self, supplier_id: int) -> None:
        """Delete a supplier by ID."""
        self._db.execute("DELETE FROM suppliers WHERE id = %s", (supplier_id,))

    def get_purchase_history(self, supplier_id: int) -> list[dict]:
        """Return all purchase orders from a given supplier."""
        return self._db.fetch_all(
            """
            SELECT p.id, p.reference_number, p.purchase_date, p.total_amount,
                   COUNT(pi.id) AS item_count
            FROM purchases p
            LEFT JOIN purchase_items pi ON p.id = pi.purchase_id
            WHERE p.supplier_id = %s
            GROUP BY p.id, p.reference_number, p.purchase_date, p.total_amount
            ORDER BY p.purchase_date DESC
            """,
            (supplier_id,),
        )
