"""Command-line interface: parses arguments, calls the other layers, prints results.

Examples (from the project folder):
    uv run python -m budget_manager.cli add expense food 18.50
    uv run python -m budget_manager.cli list --kind expense
    uv run python -m budget_manager.cli summary
    uv run python -m budget_manager.cli import data/sample_transactions.csv
    uv run python -m budget_manager.cli undo
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from budget_manager import storage
from budget_manager.services import Budget

DATA_FILE = Path("data") / "transactions.csv"


def build_parser() -> argparse.ArgumentParser:
    """Define the commands and their arguments."""
    parser = argparse.ArgumentParser(description="Personal budget manager (Release 1)")
    parser.add_argument("--file", type=Path, default=DATA_FILE,
                        help="data file to use (default: data/transactions.csv)")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a transaction")
    add.add_argument("kind", help="expense or income")
    add.add_argument("category", help="e.g. food, rent, salary")
    add.add_argument("amount", help="positive number, e.g. 18.50")
    add.add_argument("--currency", default="EUR", help="EUR, USD or GBP")
    add.add_argument("--date", default=date.today().isoformat(), help="YYYY-MM-DD")

    list_cmd = commands.add_parser("list", help="list transactions")
    list_cmd.add_argument("--kind")
    list_cmd.add_argument("--category")

    commands.add_parser("summary", help="totals and balance per currency")
    commands.add_parser("undo", help="remove the last transaction")

    import_cmd = commands.add_parser("import", help="import transactions from a CSV")
    import_cmd.add_argument("source", type=Path)
    return parser


def print_table(transactions: list) -> None:
    """Print transactions as aligned columns."""
    if not transactions:
        print("No transactions.")
        return
    print(f"{'ID':<6}{'DATE':<12}{'KIND':<9}{'CATEGORY':<15}{'AMOUNT':>10} CUR")
    for t in transactions:
        print(f"{t.id:<6}{t.date:<12}{t.kind:<9}{t.category:<15}{t.amount:>10.2f} {t.currency}")


def print_summary(report: dict) -> None:
    """Print totals per currency and expenses by category."""
    if not report:
        print("No transactions.")
    for currency, data in report.items():
        print(f"[{currency}] income {data['income']:.2f} | "
              f"expense {data['expense']:.2f} | balance {data['balance']:.2f}")
        for category, total in data["by_category"].items():
            print(f"    {category:<15}{total:>10.2f}")


def main() -> int:
    """Run one command. Returns 0 on success, 1 on error."""
    args = build_parser().parse_args()
    try:
        transactions, errors = storage.load(args.file)
        if errors:
            # Our own data file should never contain bad rows: stop instead of losing data.
            raise ValueError(f"{args.file} has invalid rows:\n  " + "\n  ".join(errors))
        budget = Budget(transactions)

        if args.command == "add":
            t = budget.add(args.date, args.kind, args.category, args.amount, args.currency)
            storage.save(args.file, budget.all())
            print(f"Added {t.id}: {t.kind} {t.amount:.2f} {t.currency} ({t.category}) on {t.date}")

        elif args.command == "list":
            print_table(budget.filter(args.kind, args.category))

        elif args.command == "summary":
            print_summary(budget.summary())

        elif args.command == "undo":
            t = budget.undo_last()
            storage.save(args.file, budget.all())  # the file always matches the true state
            print(f"Removed {t.id}: {t.kind} {t.amount:.2f} {t.currency} ({t.category})")

        elif args.command == "import":
            if not args.source.exists():
                raise ValueError(f"file not found: {args.source}")
            rows, rejected = storage.load(args.source)
            for row in rows:  # each row gets a new id in our budget
                budget.add(row.date, row.kind, row.category, row.amount, row.currency)
            storage.save(args.file, budget.all())
            print(f"Imported {len(rows)} transaction(s).")
            if rejected:
                print(f"Rejected {len(rejected)} row(s):")
                for message in rejected:
                    print(f"  {message}")

    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())