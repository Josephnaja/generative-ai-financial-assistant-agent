"""Assign predefined categories to transactions via keyword matching."""

from dataclasses import replace

from transaction_parser import Transaction

CATEGORIES = ["Food", "Transport", "Entertainment", "Utilities", "Shopping", "Health", "Other"]

KEYWORD_MAP: dict[str, list[str]] = {
    "Food": ["grocery", "restaurant", "cafe", "coffee", "food", "pizza", "burger", "lunch", "dinner", "breakfast"],
    "Transport": ["uber", "lyft", "gas", "fuel", "parking", "transit", "bus", "train", "taxi", "airline", "flight"],
    "Entertainment": ["movie", "netflix", "spotify", "game", "concert", "theater", "museum", "subscription"],
    "Utilities": ["electric", "water", "internet", "phone", "utility", "power", "gas bill", "cable"],
    "Shopping": ["amazon", "store", "mall", "clothing", "shoes", "electronics", "purchase"],
    "Health": ["pharmacy", "doctor", "hospital", "gym", "fitness", "medical", "dental", "health"],
}

# Precompute a lowercase lookup set for fast category validation
_CATEGORIES_LOWER = {c.lower() for c in CATEGORIES}


class ExpenseCategorizer:
    """Assigns predefined categories to transactions via keyword matching."""

    @staticmethod
    def categorize(transactions: list[Transaction]) -> list[Transaction]:
        """
        Assign a category to each transaction.

        - If category matches a predefined category (case-insensitive), retain it (title case).
        - If category is empty/missing, assign based on keyword matching on description.
        - If category doesn't match any predefined category, assign "Other".

        Args:
            transactions: List of Transaction records.

        Returns:
            New list of Transaction records with categories assigned.
        """
        return [ExpenseCategorizer.categorize_one(t) for t in transactions]

    @staticmethod
    def categorize_one(transaction: Transaction) -> Transaction:
        """Categorize a single transaction. Returns a new Transaction with the assigned category."""
        category = transaction.category.strip()

        # If category matches a predefined one (case-insensitive), retain it in title case
        if category and category.lower() in _CATEGORIES_LOWER:
            return replace(transaction, category=category.title())

        # If category is empty/missing, try keyword matching on description
        if not category:
            matched = _match_keyword(transaction.description)
            return replace(transaction, category=matched)

        # Non-empty category that doesn't match any predefined one → "Other"
        return replace(transaction, category="Other")


def _match_keyword(description: str) -> str:
    """Match a description against KEYWORD_MAP and return the category, or 'Other'."""
    desc_lower = description.lower()
    for cat, keywords in KEYWORD_MAP.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return cat
    return "Other"
