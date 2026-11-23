"""Load and save transactions as CSV. No business rules and no printing here."""

import csv
import os
from pathlib import Path

from .models import FIELDS, Transaction
from .validation import ValidationError, transaction_from_row


def read_rows(path: Path) -> tuple[list[Transaction], list[str]]:
    """Read a CSV and return (valid transactions, error messages).

    Row numbers count the header as row 1, matching what a spreadsheet shows.
    A missing file counts as an empty list.
    """
    path = Path(path)
    if not path.exists():
        return [], []
    valid, errors = [], []
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = [f for f in FIELDS if f not in (reader.fieldnames or [])]
        if missing:
            return [], [f"{path.name}: missing column(s): {', '.join(missing)}."]
        for row_number, row in enumerate(reader, start=2):
            if None in row:  # DictReader stores surplus values under the key None
                errors.append(f"Row {row_number}: has more columns than the header "
                              "(unquoted comma, e.g. '12,50'? use 12.50).")
                continue
            try:
                valid.append(transaction_from_row(row, row_number))
            except ValidationError as error:
                errors.append(str(error))
    return valid, errors


def save(path: Path, transactions: list[Transaction]) -> None:
    """Write all transactions atomically.

    We write to a temporary file and then swap it in with os.replace, so a crash
    mid-write leaves the old file intact. The file always holds a complete state.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for t in transactions:
            writer.writerow(t.to_row())
    os.replace(temp, path)
