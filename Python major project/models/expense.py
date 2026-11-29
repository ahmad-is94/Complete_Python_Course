"""Expense domain model."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from config.helpers import from_paisa


@dataclass(frozen=True)
class Expense:
    """Represents a single expense transaction."""

    id: int
    user_id: int
    category_id: int
    category_name: str
    amount_paisa: int
    payment_method: str
    date: str
    description: str
    created_at: str = ""

    @property
    def amount_decimal(self) -> Decimal:
        return from_paisa(self.amount_paisa)
