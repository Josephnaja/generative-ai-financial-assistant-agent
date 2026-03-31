"""Compute spending totals, category breakdowns, and monthly groupings."""

import datetime
from collections import defaultdict
from dataclasses import dataclass

from transaction_parser import Transaction


@dataclass
class SpendingSummary:
    """Aggregated spending summary."""

    total: float
    by_category: dict[str, float]
    by_month: dict[str, float]  # key format: "YYYY-MM"


class BudgetCalculator:
    """Computes spending totals, category breakdowns, and monthly groupings."""

    @staticmethod
    def total(transactions: list[Transaction]) -> float:
        """Compute total spending across all transactions."""
        return sum((t.amount for t in transactions), 0.0)

    @staticmethod
    def by_category(transactions: list[Transaction]) -> dict[str, float]:
        """Compute spending totals grouped by category."""
        totals: dict[str, float] = defaultdict(float)
        for t in transactions:
            totals[t.category] += t.amount
        return dict(totals)

    @staticmethod
    def by_month(transactions: list[Transaction]) -> dict[str, float]:
        """Compute spending totals grouped by calendar month (YYYY-MM)."""
        totals: dict[str, float] = defaultdict(float)
        for t in transactions:
            key = t.date.strftime("%Y-%m")
            totals[key] += t.amount
        return dict(totals)

    @staticmethod
    def filter_by_date(
        transactions: list[Transaction],
        start: datetime.date,
        end: datetime.date,
    ) -> list[Transaction]:
        """Filter transactions to those within the date range (inclusive)."""
        return [t for t in transactions if start <= t.date <= end]

    @staticmethod
    def summarize(transactions: list[Transaction]) -> SpendingSummary:
        """Compute a full spending summary."""
        return SpendingSummary(
            total=BudgetCalculator.total(transactions),
            by_category=BudgetCalculator.by_category(transactions),
            by_month=BudgetCalculator.by_month(transactions),
        )
