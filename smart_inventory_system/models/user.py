"""User domain model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class User:
    """Represents an authenticated application user."""

    id: int | None
    username: str
    full_name: str
    role: str = "staff"
    is_active: bool = True
    created_at: datetime | None = None

    @classmethod
    def from_row(cls, row: dict) -> "User":
        """Build a User instance from a database dictionary row."""
        return cls(
            id=row["id"],
            username=row["username"],
            full_name=row["full_name"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            created_at=row.get("created_at"),
        )
