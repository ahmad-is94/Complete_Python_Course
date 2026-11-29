"""Budget domain model with computed utilization metrics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetStatus:
    """Represents a monthly budget (overall or category-specific) and its live usage."""

    id: int
    user_id: int
    category_id: int | None
    category_name: str  # 'Overall Monthly Budget' when category_id is None
    category_color: str
    month: str  # YYYY-MM
    limit_paisa: int
    spent_paisa: int

    @property
    def remaining_paisa(self) -> int:
        return self.limit_paisa - self.spent_paisa

    @property
    def utilization_pct(self) -> float:
        if self.limit_paisa <= 0:
            return 0.0
        return round((self.spent_paisa / self.limit_paisa) * 100.0, 2)

    @property
    def is_exceeded(self) -> bool:
        return self.spent_paisa > self.limit_paisa
