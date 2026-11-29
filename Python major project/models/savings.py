"""Savings goal and contribution domain models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SavingsGoal:
    """Represents a user's savings goal and its cumulative progress."""

    id: int
    user_id: int
    title: str
    target_paisa: int
    saved_paisa: int
    target_date: str
    status: str  # 'active' or 'completed'
    created_at: str = ""

    @property
    def remaining_paisa(self) -> int:
        return max(0, self.target_paisa - self.saved_paisa)

    @property
    def progress_pct(self) -> float:
        if self.target_paisa <= 0:
            return 0.0
        return min(100.0, round((self.saved_paisa / self.target_paisa) * 100.0, 2))


@dataclass(frozen=True)
class SavingsContribution:
    """Represents a single deposit/contribution toward a savings goal."""

    id: int
    goal_id: int
    user_id: int
    amount_paisa: int
    date: str
    note: str
    created_at: str = ""
