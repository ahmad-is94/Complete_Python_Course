"""Sale and SaleItem domain models."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from utils.formatters import to_decimal


@dataclass
class SaleItem:
    """Represents a single line item on a sales invoice."""

    product_id: int
    quantity: int
    unit_price: Decimal
    unit_cost: Decimal = Decimal("0.00")
    product_sku: str = ""
    product_name: str = ""
    id: int | None = None
    sale_id: int | None = None

    @property
    def line_total(self) -> Decimal:
        """Compute line total using exact Decimal arithmetic."""
        return (self.unit_price * self.quantity).quantize(Decimal("0.01"))

    @classmethod
    def from_row(cls, row: dict) -> "SaleItem":
        """Build a SaleItem instance from a database dictionary row."""
        return cls(
            id=row.get("id"),
            sale_id=row.get("sale_id"),
            product_id=row["product_id"],
            quantity=int(row["quantity"]),
            unit_price=to_decimal(row["unit_price"]),
            unit_cost=to_decimal(row.get("unit_cost")),
            product_sku=row.get("product_sku") or "",
            product_name=row.get("product_name") or "",
        )


@dataclass
class Sale:
    """Represents a sales invoice header with line items."""

    id: int | None
    invoice_number: str
    customer_id: int
    user_id: int | None
    sale_date: datetime | None
    subtotal: Decimal
    discount: Decimal
    grand_total: Decimal
    notes: str = ""
    customer_name: str = ""
    user_name: str = ""
    items: list[SaleItem] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: dict) -> "Sale":
        """Build a Sale instance from a database dictionary row."""
        return cls(
            id=row["id"],
            invoice_number=row["invoice_number"],
            customer_id=row["customer_id"],
            user_id=row.get("user_id"),
            sale_date=row.get("sale_date"),
            subtotal=to_decimal(row["subtotal"]),
            discount=to_decimal(row.get("discount")),
            grand_total=to_decimal(row["grand_total"]),
            notes=row.get("notes") or "",
            customer_name=row.get("customer_name") or "",
            user_name=row.get("user_name") or "",
        )
