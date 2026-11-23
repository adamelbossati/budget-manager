"""Budget logic: add, undo, import, filter, summarise.

The service takes a file path, but every read/write goes through storage.py,
and nothing here prints or prompts. That keeps it testable without a terminal.
"""

from collections import defaultdict
from datetime import date
from pathlib import Path

from . import storage
from .models import Transaction
from .validation import ValidationError, make_transaction


class BudgetService:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.transactions, errors = storage.read_rows(self.path)
        if errors:
            # The store is written only by us, so a bad row means corruption or a
            # manual edit. Refuse to continue instead of silently dropping data.
            raise ValidationError(
                f"Data file {self.path} has invalid rows:\n  " + "\n  ".join(errors))

    def _next_id(self) -> str:
        numbers = [int(t.id[1:]) for t in self.transactions]
        return f"T{max(numbers, default=0) + 1:03d}"

    def add(self, kind, category, amount, currency="EUR", date_text=None) -> Transaction:
        """Validate, append and save. Returns the new transaction."""
        date_text = date_text or date.today().isoformat()
        t = make_transaction(self._next_id(), date_text, kind, category, amount, currency)
        self.transactions.append(t)
        storage.save(self.path, self.transactions)
        return t

    def undo_last(self) -> Transaction:
        """Remove the most recently added transaction and save immediately.

        Because state is always reloaded from disk, undo works the same after a
        restart or crash: it removes the last row in the file, never a ghost.
        """
        if not self.transactions:
            raise ValidationError("nothing to undo: there are no transactions.")
        removed = self.transactions.pop()
        storage.save(self.path, self.transactions)
        return removed

    def import_csv(self, source: Path) -> tuple[list[Transaction], list[str]]:
        """Import rows from another CSV. Valid rows get new IDs; invalid rows are reported.

        Policy: a partial import is allowed, but every rejected row is listed
        with its row number so nothing disappears silently.
        """
        if not Path(source).exists():
            raise ValidationError(f"file not found: {source}")
        rows, errors = storage.read_rows(Path(source))
        added = []
        for row in rows:
            t = make_transaction(self._next_id(), row.date, row.kind, row.category,
                                 row.amount, row.currency)
            self.transactions.append(t)
            added.append(t)
        if added:
            storage.save(self.path, self.transactions)
        return added, errors

    def filter(self, kind=None, category=None) -> list[Transaction]:
        result = self.transactions
        if kind:
            result = [t for t in result if t.kind == kind.lower()]
        if category:
            result = [t for t in result if t.category == category.lower()]
        return result

    def summary(self) -> dict:
        """Totals per currency. Currencies are never mixed (no exchange rates in R1)."""
        report = defaultdict(lambda: {"income": 0.0, "expense": 0.0,
                                      "by_category": defaultdict(float)})
        for t in self.transactions:
            cur = report[t.currency]
            cur[t.kind] += t.amount
            if t.kind == "expense":
                cur["by_category"][t.category] += t.amount
        result = {}
        for currency, data in sorted(report.items()):
            result[currency] = {
                "income": round(data["income"], 2),
                "expense": round(data["expense"], 2),
                "balance": round(data["income"] - data["expense"], 2),
                "by_category": {k: round(v, 2) for k, v in
                                sorted(data["by_category"].items(), key=lambda kv: -kv[1])},
            }
        return result
