"""Load and save transactions as CSV. File contract: UTF-8, columns in FIELDS."""

import csv
from pathlib import Path

from budget_manager.models import FIELDS, Transaction


def load(path: Path) -> tuple[list[Transaction], list[str]]:
    """Read a CSV file.

    Returns:
        (valid transactions, error messages). Row numbers count the header as row 1.
        A missing file gives two empty lists.
    """
    if not path.exists():
        return [], []

    valid = []
    errors = []
    seen_ids = set()
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        # 1. Required columns
        missing = [name for name in FIELDS if name not in (reader.fieldnames or [])]
        if missing:
            return [], [f"{path.name}: missing column(s): {', '.join(missing)}."]

        for row_number, row in enumerate(reader, start=2):
            # 2. Extra values: an unquoted comma such as 12,50 splits one value in two
            if None in row:
                errors.append(f"Row {row_number}: has more columns than the header "
                              "(unquoted comma, e.g. '12,50'? use 12.50).")
                continue
            # 3. Types, ranges and allowed values (checked inside Transaction)
            try:
                transaction = Transaction.from_dict(row)
            except ValueError as error:
                errors.append(f"Row {row_number}: {error}")
                continue
            # 4. Duplicate ids
            if transaction.id in seen_ids:
                errors.append(f"Row {row_number}: duplicate id {transaction.id}.")
                continue
            seen_ids.add(transaction.id)
            valid.append(transaction)
    return valid, errors


def save(path: Path, transactions: list[Transaction]) -> None:
    """Write all transactions safely: write a temporary file, then replace the real one.

    If the program stops mid-write, the old file is still complete.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.parent / (path.name + ".tmp")
    with temp_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for transaction in transactions:
            writer.writerow(transaction.to_dict())
    temp_path.replace(path)