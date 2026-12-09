"""Load and save transactions as CSV. File contract: UTF-8, columns in FIELDS."""
import pandas as pd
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




# ---------------------------------------------------------------------------
# Release 2: pandas input and output
# ---------------------------------------------------------------------------

def read_frame(path: Path) -> pd.DataFrame:
    """Read a transactions CSV into a DataFrame of text values, without changing it.

    Every value is read as text (dtype=str) so nothing is converted or "fixed"
    before validation. Empty cells become missing values (NaN). A "row" column is
    added with the spreadsheet row number (the header is row 1).

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is empty, cannot be parsed, misses a column
            or has a header but no rows.
    """
    if not path.exists():
        raise FileNotFoundError(f"file not found: {path}")
    try:
        frame = pd.read_csv(path, sep=",", encoding="utf-8", dtype=str)
    except pd.errors.EmptyDataError:
        raise ValueError(f"{path} is empty: it has no header and no rows.")
    except pd.errors.ParserError:
        raise ValueError(f"{path} could not be read as CSV. A row may have extra "
                         "columns, e.g. an unquoted comma in 12,50 (use 12.50).")

  
  
    if list(frame.index) != list(range(frame.shape[0])):
        raise ValueError(f"{path} has more values per row than header columns, "
                         "e.g. an unquoted comma in 12,50 (use 12.50).")

    missing = [name for name in FIELDS if name not in frame.columns]
    if missing:
        raise ValueError(f"{path.name}: missing column(s): {', '.join(missing)}.")
    if frame.shape[0] == 0:
        raise ValueError(f"{path.name} has a header but no transactions.")

    frame["row"] = range(2, frame.shape[0] + 2)
    return frame


EXPORT_NAMES = ["monthly_summary.csv", "category_ranking.csv"]


def export_frame(frame: pd.DataFrame, path: Path, source: Path) -> None:
    """Write a report DataFrame to CSV without the index.

    Raises:
        ValueError: If the target would overwrite the source transaction file.
    """
    if path.name == source.name and path.parent == source.parent:
        raise ValueError(f"refusing to overwrite the source file {source}.")
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")