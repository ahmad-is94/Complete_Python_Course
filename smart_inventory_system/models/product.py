"""Product domain model."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from utils.formatters import to_decimal


@dataclass
class Product:
    """Represents an inventory product."""

    id: int | None
    sku: str
    name: str
    category_id: int
    purchase_price: Decimal
    selling_price: Decimal
    stock_quantity: int = 0
    min_stock_alert: int = 5
    description: str = ""
    category_name: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def is_low_stock(self) -> bool:
        """Return True when current stock is at or below the alert threshold."""
        return self.stock_quantity <= self.min_stock_alert

    @property
    def unit_margin(self) -> Decimal:
        """Return expected profit per unit."""
        return self.selling_price - self.purchase_price

    @classmethod
    def from_row(cls, row: dict) -> "Product":
        """Build a Product instance from a database dictionary row."""
        return cls(
            id=row["id"],
            sku=row["sku"],
            name=row["name"],
            category_id=row["category_id"],
            purchase_price=to_decimal(row["purchase_price"]),
            selling_price=to_decimal(row["selling_price"]),
            stock_quantity=int(row["stock_quantity"]),
            min_stock_alert=int(row["min_stock_alert"]),
            description=row.get("description") or "",
            category_name=row.get("category_name") or "",
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )
