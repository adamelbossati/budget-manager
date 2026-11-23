"""Boundary checks. All rules live here so every entry point applies the same ones."""

import re
from datetime import date

from .models import KINDS, CATEGORIES, CURRENCIES, Transaction


class ValidationError(ValueError):
    """Raised with a message the user can act on."""


ID_PATTERN = re.compile(r"^T\d{3,}$")


def _clean(value) -> str:
    """Strip surrounding spaces. Missing values become an empty string."""
    return "" if value is None else str(value).strip()


def make_transaction(id, date_text, kind, category, amount, currency) -> Transaction:
    """Validate raw inputs and return a Transaction, or raise ValidationError.

    Only harmless cleaning happens: trimming spaces and normalising case.
    Ambiguous data (e.g. "12,50" or "-5") is rejected, not silently fixed.
    """
    id = _clean(id)
    if not ID_PATTERN.match(id):
        raise ValidationError(f"id must look like T001, got '{id}'.")

    date_text = _clean(date_text)
    try:
        parsed = date.fromisoformat(date_text)
    except ValueError:
        raise ValidationError(f"date must be YYYY-MM-DD, got '{date_text}'.")
    if len(date_text) != 10:  # Reject other formats Python may accept, e.g. 20260904
        raise ValidationError(f"date must be YYYY-MM-DD, got '{date_text}'.")

    kind = _clean(kind).lower()
    if kind not in KINDS:
        raise ValidationError(f"kind must be one of {sorted(KINDS)}, got '{kind}'.")

    category = _clean(category).lower()
    if category not in CATEGORIES:
        raise ValidationError(
            f"unknown category '{category}'. Allowed: {', '.join(sorted(CATEGORIES))}.")

    amount_text = _clean(amount)
    try:
        value = float(amount_text)
    except ValueError:
        raise ValidationError(f"amount must be a number like 18.50, got '{amount_text}'.")
    if value != value or value in (float("inf"), float("-inf")):  # NaN / infinity
        raise ValidationError(f"amount must be a finite number, got '{amount_text}'.")
    if value <= 0:
        raise ValidationError("amount must be > 0.")
    if round(value, 2) != value:
        raise ValidationError(f"amount can have at most 2 decimals, got '{amount_text}'.")

    currency = _clean(currency).upper()
    if currency not in CURRENCIES:
        raise ValidationError(
            f"currency must be one of {', '.join(sorted(CURRENCIES))}, got '{currency}'.")

    return Transaction(id, parsed.isoformat(), kind, category, value, currency)


def transaction_from_row(row: dict, row_number: int) -> Transaction:
    """Validate one CSV row. Errors are prefixed with the row number."""
    try:
        return make_transaction(row.get("id"), row.get("date"), row.get("kind"),
                                row.get("category"), row.get("amount"), row.get("currency"))
    except ValidationError as error:
        raise ValidationError(f"Row {row_number}: {error}") from None
