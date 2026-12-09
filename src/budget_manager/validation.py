"""Boundary checks. Each function cleans one raw value or raises ValueError."""
from datetime import date


# Controlled vocabularies. Anything outside these sets is rejected, never guessed.
KINDS = {"expense", "income"}
CATEGORIES = {"food", "rent", "transport", "utilities", "entertainment",
              "health", "education", "salary", "freelance", "other"}
CURRENCIES = {"EUR", "USD", "GBP"}


def check_id(raw: str) -> str:
    """Return a clean id like "T001".

    Raises:
        ValueError: If the id is not "T" followed by digits.
    """
    text = raw.strip()
    if not (text.startswith("T") and text[1:].isdigit()):
        raise ValueError(f"id must look like T001, got '{text}'.")
    return text


def check_date(raw: str) -> str:
    """Return the date as ISO text (YYYY-MM-DD).

    Raises:
        ValueError: If the text is not a real ISO date.
    """
    text = raw.strip()
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise ValueError(f"date must be YYYY-MM-DD, got '{text}'.")


def check_kind(raw: str) -> str:
    """Return "expense" or "income".

    Raises:
        ValueError: If the kind is not allowed.
    """
    text = raw.strip().lower()
    if text not in KINDS:
        raise ValueError(f"kind must be expense or income, got '{text}'.")
    return text


def check_category(raw: str) -> str:
    """Return a category from the allowed list.

    Raises:
        ValueError: If the category is unknown. Unknown values are never mapped to "other".
    """
    text = raw.strip().lower()
    if text not in CATEGORIES:
        allowed = ", ".join(sorted(CATEGORIES))
        raise ValueError(f"unknown category '{text}'. Allowed: {allowed}.")
    return text


def check_amount(raw: str) -> float:
    """Return the amount as a positive, finite float.

    Raises:
        ValueError: If the text is not a number, is not finite (nan, inf)
            or is not greater than 0.
    """
    text = str(raw).strip()
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"amount must be a number like 18.50, got '{text}'.")
    if value != value or value == float("inf") or value == float("-inf"):
        raise ValueError(f"amount must be a finite number, got '{text}'.")
    if value <= 0:
        raise ValueError("amount must be > 0.")
    return value


def check_currency(raw: str) -> str:
    """Return an upper-case currency code from the list.

    Raises:
        ValueError: If the currency is not allowed.
    """
    text = raw.strip().upper()
    if text not in CURRENCIES:
        allowed = ", ".join(sorted(CURRENCIES))
        raise ValueError(f"currency must be one of {allowed}, got '{text}'.")
    return text