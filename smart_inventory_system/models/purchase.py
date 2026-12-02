"""Purchase and PurchaseItem domain models."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from utils.formatters import to_decimal


@dataclass
class PurchaseItem:
    """Represents a single line item on a supplier purchase order."""

    product_id: int
    quantity: int
    unit_cost: Decimal
    product_sku: str = ""
    product_name: str = ""
    id: int | None = None
    purchase_id: int | None = None

    @property
    def line_total(self) -> Decimal:
        """Compute line total using exact Decimal arithmetic."""
        return (self.unit_cost * self.quantity).quantize(Decimal("0.01"))

    @classmethod
    def from_row(cls, row: dict) -> "PurchaseItem":
        """Build a PurchaseItem instance from a database dictionary row."""
        return cls(
            id=row.get("id"),
            purchase_id=row.get("purchase_id"),
            product_id=row["product_id"],
            quantity=int(row["quantity"]),
            unit_cost=to_decimal(row["unit_cost"]),
            product_sku=row.get("product_sku") or "",
            product_name=row.get("product_name") or "",
        )


@dataclass
class Purchase:
    """Represents a supplier purchase header with line items."""

    id: int | None
    reference_number: str
    supplier_id: int
    user_id: int | None
    purchase_date: datetime | None
    total_amount: Decimal
    notes: str = ""
    supplier_name: str = ""
    user_name: str = ""
    items: list[PurchaseItem] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: dict) -> "Purchase":
        """Build a Purchase instance from a database dictionary row."""
        return cls(
            id=row["id"],
            reference_number=row["reference_number"],
            supplier_id=row["supplier_id"],
            user_id=row.get("user_id"),
            purchase_date=row.get("purchase_date"),
            total_amount=to_decimal(row["total_amount"]),
            notes=row.get("notes") or "",
            supplier_name=row.get("supplier_name") or "",
            user_name=row.get("user_name") or "",
        )
