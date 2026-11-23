"""Budget logic. Works on objects in memory: no files, no input(), no print()."""

from budget_manager.models import Transaction


class Budget:
    """A Budget has a list of Transactions (composition)."""

    def __init__(self, transactions: list[Transaction]) -> None:
        self._transactions = list(transactions)

    def all(self) -> list[Transaction]:
        """Return a copy, so callers cannot change the internal list."""
        return list(self._transactions)

    def next_id(self) -> str:
        """Return the next free id, e.g. "T004" when the highest is T003."""
        if not self._transactions:
            return "T001"
        highest = max(int(t.id[1:]) for t in self._transactions)
        return f"T{highest + 1:03d}"

    def add(self, date: str, kind: str, category: str,
            amount: str, currency: str = "EUR") -> Transaction:
        """Create a validated Transaction with a new id and add it.

        Raises:
            ValueError: If any field is invalid (nothing is added).
        """
        transaction = Transaction(self.next_id(), date, kind, category, amount, currency)
        self._transactions.append(transaction)
        return transaction

    def undo_last(self) -> Transaction:
        """Remove and return the most recent transaction.

        Raises:
            ValueError: If there is nothing to undo.
        """
        if not self._transactions:
            raise ValueError("nothing to undo: there are no transactions.")
        return self._transactions.pop()

    def filter(self, kind: str | None = None, category: str | None = None) -> list[Transaction]:
        """Return transactions matching the given kind and/or category."""
        result = self._transactions
        if kind:
            result = [t for t in result if t.kind == kind.lower()]
        if category:
            result = [t for t in result if t.category == category.lower()]
        return result

    def summary(self) -> dict:
        """Return income, expense, balance and expenses by category, per currency.

        Currencies are never added together (no exchange rates in Release 1).
        """
        currencies = sorted({t.currency for t in self._transactions})
        report = {}
        for currency in currencies:
            items = [t for t in self._transactions if t.currency == currency]
            income = sum(t.amount for t in items if t.kind == "income")
            expense = sum(t.amount for t in items if t.kind == "expense")
            balance = sum(t.signed_amount for t in items)

            by_category = {}
            for t in items:
                if t.kind == "expense":
                    by_category[t.category] = by_category.get(t.category, 0) + t.amount
            ranked = sorted(by_category.items(), key=lambda pair: pair[1], reverse=True)

            report[currency] = {
                "income": round(income, 2),
                "expense": round(expense, 2),
                "balance": round(balance, 2),
                "by_category": {name: round(total, 2) for name, total in ranked},
            }
        return report