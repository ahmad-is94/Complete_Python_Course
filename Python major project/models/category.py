"""Category domain model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    """Represents an income or expense category owned by a user."""

    id: int
    user_id: int
    name: str
    type: str  # 'income' or 'expense'
    color: str
    icon: str
    is_default: bool
