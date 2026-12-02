"""Category domain model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Category:
    """Represents a product category."""

    id: int | None
    name: str
    description: str = ""
    created_at: datetime | None = None

    @classmethod
    def from_row(cls, row: dict) -> "Category":
        """Build a Category instance from a database dictionary row."""
        return cls(
            id=row["id"],
            name=row["name"],
            description=row.get("description") or "",
            created_at=row.get("created_at"),
        )
