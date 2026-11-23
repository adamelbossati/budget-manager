"""Domain model: one Transaction. An invalid Transaction can never be created."""

from budget_manager import validation

# Column order used for CSV files. Every field is always present.
FIELDS = ["id", "date", "kind", "category", "amount", "currency"]


class Transaction:
    """One budget record. __init__ validates every field or raises ValueError."""

    def __init__(self, id: str, date: str, kind: str, category: str,
                 amount: str, currency: str = "EUR") -> None:
        # Validate everything first, then assign, so no half-built object escapes.
        clean_id = validation.check_id(id)
        clean_date = validation.check_date(date)
        clean_kind = validation.check_kind(kind)
        clean_category = validation.check_category(category)
        clean_amount = validation.check_amount(amount)
        clean_currency = validation.check_currency(currency)

        self.id = clean_id
        self.date = clean_date
        self.kind = clean_kind
        self.category = clean_category
        self.amount = clean_amount
        self.currency = clean_currency

    @classmethod
    def from_dict(cls, row: dict) -> "Transaction":
        """Build a Transaction from a CSV row (all values are strings)."""
        return cls(row["id"], row["date"], row["kind"], row["category"],
                   row["amount"], row["currency"])

    def to_dict(self) -> dict:
        """Return the record as a dict, ready for csv.DictWriter."""
        return {
            "id": self.id,
            "date": self.date,
            "kind": self.kind,
            "category": self.category,
            "amount": f"{self.amount:.2f}",
            "currency": self.currency,
        }

    @property
    def signed_amount(self) -> float:
        """Income counts as positive, expenses as negative."""
        if self.kind == "income":
            return self.amount
        return -self.amount