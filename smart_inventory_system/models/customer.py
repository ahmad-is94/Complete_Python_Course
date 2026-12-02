"""Customer domain model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Customer:
    """Represents a business customer."""

    id: int | None
    full_name: str
    phone: str
    email: str | None = None
    address: str = ""
    created_at: datetime | None = None

    @classmethod
    def from_row(cls, row: dict) -> "Customer":
        """Build a Customer instance from a database dictionary row."""
        return cls(
            id=row["id"],
            full_name=row["full_name"],
            phone=row["phone"],
            email=row.get("email"),
            address=row.get("address") or "",
            created_at=row.get("created_at"),
        )
