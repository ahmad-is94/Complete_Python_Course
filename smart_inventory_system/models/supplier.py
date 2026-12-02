"""Supplier domain model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Supplier:
    """Represents a product supplier."""

    id: int | None
    company_name: str
    contact_person: str
    phone: str
    email: str | None = None
    address: str = ""
    created_at: datetime | None = None

    @classmethod
    def from_row(cls, row: dict) -> "Supplier":
        """Build a Supplier instance from a database dictionary row."""
        return cls(
            id=row["id"],
            company_name=row["company_name"],
            contact_person=row["contact_person"],
            phone=row["phone"],
            email=row.get("email"),
            address=row.get("address") or "",
            created_at=row.get("created_at"),
        )
