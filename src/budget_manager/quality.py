"""Data quality: split a raw transactions DataFrame into valid and invalid rows.

The same Release 1 rules (Transaction.__init__ and validation.py) decide whether
a row is valid, so the CLI `add` command and the file analysis never disagree.
Nothing is corrected or deleted: invalid rows are returned with a reason.
"""

import pandas as pd

from budget_manager.models import FIELDS, Transaction

VALID_COLUMNS = ["row"] + FIELDS
INVALID_COLUMNS = ["row", "id", "reason"]


def duplicate_ids(raw: pd.DataFrame) -> set[str]:
    """Return every id that appears more than once."""
    counts = raw.groupby("id").size()
    return set(counts.index[counts.gt(1)])


def row_problem(row: pd.Series, duplicates: set[str]) -> str:
    """Return why one raw row is invalid, or "" if it is valid."""
    missing = [name for name in FIELDS if row.isna()[name]]
    if missing:
        return f"missing value in: {', '.join(missing)}."
    try:
        Transaction.from_dict(row)
    except ValueError as error:
        return str(error)
    if row["id"] in duplicates:
        return f"duplicate id {row['id']}: every copy is rejected, fix the source file."
    return ""


def split_valid(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Check every row of a raw DataFrame (as returned by storage.read_frame).

    Returns:
        (valid, invalid). valid has cleaned values (amount as float, lower-case
        kind/category, upper-case currency). invalid has row, id and reason.
    """
    duplicates = duplicate_ids(raw)
    valid_records = []
    invalid_records = []

    for position in range(raw.shape[0]):
        row = raw.iloc[position]
        problem = row_problem(row, duplicates)
        if problem:
            invalid_records.append({"row": row["row"], "id": row["id"], "reason": problem})
        else:
            t = Transaction.from_dict(row)
            valid_records.append({"row": row["row"], "id": t.id, "date": t.date,
                                  "kind": t.kind, "category": t.category,
                                  "amount": t.amount, "currency": t.currency})

    valid = pd.DataFrame(valid_records, columns=VALID_COLUMNS)
    invalid = pd.DataFrame(invalid_records, columns=INVALID_COLUMNS)
    return valid, invalid