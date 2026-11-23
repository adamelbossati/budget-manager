"""Command-line interface. Only parses input and prints output; logic lives in services.py.

Examples (run from the project folder):
    python budget.py add expense food 18.50
    python budget.py add income salary 1200 --date 2026-09-01
    python budget.py list --kind expense
    python budget.py summary
    python budget.py import data/sample_transactions.csv
    python budget.py undo
"""

import argparse
import sys
from pathlib import Path

from .models import CATEGORIES, CURRENCIES, KINDS
from .services import BudgetService
from .validation import ValidationError

DEFAULT_FILE = Path("data/transactions.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Personal budget manager (Release 1)")
    parser.add_argument("--file", default=DEFAULT_FILE, type=Path,
                        help=f"data file to use (default: {DEFAULT_FILE})")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a transaction")
    add.add_argument("kind", help=" | ".join(sorted(KINDS)))
    add.add_argument("category", help=", ".join(sorted(CATEGORIES)))
    add.add_argument("amount", help="positive number, e.g. 18.50")
    add.add_argument("--currency", default="EUR", help=", ".join(sorted(CURRENCIES)))
    add.add_argument("--date", help="YYYY-MM-DD (default: today)")

    lst = commands.add_parser("list", help="list transactions")
    lst.add_argument("--kind")
    lst.add_argument("--category")

    commands.add_parser("summary", help="totals and balance per currency")
    commands.add_parser("undo", help="remove the last transaction")

    imp = commands.add_parser("import", help="import transactions from a CSV")
    imp.add_argument("source", type=Path)
    return parser


def print_table(transactions) -> None:
    if not transactions:
        print("No transactions.")
        return
    print(f"{'ID':<6}{'DATE':<12}{'KIND':<9}{'CATEGORY':<15}{'AMOUNT':>10} CUR")
    for t in transactions:
        print(f"{t.id:<6}{t.date:<12}{t.kind:<9}{t.category:<15}{t.amount:>10.2f} {t.currency}")


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        service = BudgetService(args.file)

        if args.command == "add":
            t = service.add(args.kind, args.category, args.amount, args.currency, args.date)
            print(f"Added {t.id}: {t.kind} {t.amount:.2f} {t.currency} ({t.category}) on {t.date}")

        elif args.command == "list":
            print_table(service.filter(args.kind, args.category))

        elif args.command == "summary":
            report = service.summary()
            if not report:
                print("No transactions.")
            for currency, data in report.items():
                print(f"[{currency}] income {data['income']:.2f} | "
                      f"expense {data['expense']:.2f} | balance {data['balance']:.2f}")
                for category, total in data["by_category"].items():
                    print(f"    {category:<15}{total:>10.2f}")

        elif args.command == "undo":
            t = service.undo_last()
            print(f"Removed {t.id}: {t.kind} {t.amount:.2f} {t.currency} ({t.category})")

        elif args.command == "import":
            added, errors = service.import_csv(args.source)
            print(f"Imported {len(added)} transaction(s).")
            if errors:
                print(f"Rejected {len(errors)} row(s):")
                for message in errors:
                    print(f"  {message}")

    except ValidationError as error:
        # Actionable message, no traceback.
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
