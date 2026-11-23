"""Transaction schema: the contract every other layer depends on."""

from dataclasses import dataclass, asdict

# Controlled vocabularies. Anything outside these sets is rejected, never guessed.
KINDS = {"expense", "income"}
CATEGORIES = {"food", "rent", "transport", "utilities", "entertainment",
              "health", "education", "salary", "freelance", "other"}
CURRENCIES = {"EUR", "USD", "GBP"}

# Column order used for CSV files. Every field is always present.
FIELDS = ["id", "date", "kind", "category", "amount", "currency"]


@dataclass(frozen=True)
class Transaction:
    """One validated budget record. Build it through validation.make_transaction."""
    id: str          # e.g. "T001"
    date: str        # ISO date, e.g. "2026-09-04"
    kind: str        # "expense" or "income"
    category: str    # one of CATEGORIES
    amount: float    # always > 0; kind decides the sign in reports
    currency: str    # one of CURRENCIES

    def to_row(self) -> dict:
        """Convert to a dict of strings for writing to CSV."""
        row = asdict(self)
        row["amount"] = f"{self.amount:.2f}"
        return row
