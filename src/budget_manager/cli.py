"""Command-line interface: parses arguments, calls the other layers, prints results.

Examples (from the project folder):
    uv run python -m budget_manager.cli add expense food 18.50
    uv run python -m budget_manager.cli list --kind expense
    uv run python -m budget_manager.cli summary
    uv run python -m budget_manager.cli import data/sample_transactions.csv
    uv run python -m budget_manager.cli undo

Release 2 (pandas analysis of any transactions CSV; the file is only read):
    uv run python -m budget_manager.cli analyse data/sample_valid.csv
    uv run python -m budget_manager.cli filter data/sample_valid.csv --month 2026-10 --category food
    uv run python -m budget_manager.cli export data/sample_valid.csv --out-dir reports
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from budget_manager import analysis, quality, storage
from budget_manager.services import Budget

DATA_FILE = Path("data") / "transactions.csv"


def build_parser() -> argparse.ArgumentParser:
    """Define the commands and their arguments."""
    parser = argparse.ArgumentParser(description="Personal budget manager (Release 2)")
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

    # Release 2: pandas analysis
    analyse_cmd = commands.add_parser("analyse", help="data quality report and summaries")
    analyse_cmd.add_argument("source", type=Path, help="transactions CSV to analyse")
    analyse_cmd.add_argument("--month", help="only this year-month, e.g. 2026-09")
    analyse_cmd.add_argument("--category", help="only this category, e.g. food")

    filter_cmd = commands.add_parser("filter", help="show transactions for a month and/or category")
    filter_cmd.add_argument("source", type=Path)
    filter_cmd.add_argument("--month", help="year-month, e.g. 2026-09")
    filter_cmd.add_argument("--category", help="e.g. food")

    export_cmd = commands.add_parser("export", help="write monthly summary and category ranking CSVs")
    export_cmd.add_argument("source", type=Path)
    export_cmd.add_argument("--out-dir", type=Path, default=Path("reports"),
                            help="folder for the reports (default: reports)")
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


def print_frame(title: str, frame: pd.DataFrame) -> None:
    """Print a titled DataFrame without its index."""
    print(f"\n== {title} ==")
    if frame.shape[0] == 0:
        print("(no rows)")
    else:
        print(frame.to_string(index=False))


def load_valid(source: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read a CSV, split valid/invalid rows and add derived columns to the valid ones.

    Raises:
        ValueError: If there are no valid transactions to analyse.
    """
    raw = storage.read_frame(source)
    valid, invalid = quality.split_valid(raw)
    print(f"{source}: {raw.shape[0]} row(s) read, {valid.shape[0]} valid, "
          f"{invalid.shape[0]} invalid (the file itself is not changed).")
    if invalid.shape[0] > 0:
        print("\n== Invalid rows (excluded from the analysis) ==")
        for position in range(invalid.shape[0]):
            problem = invalid.iloc[position]
            print(f"Row {problem['row']} ({problem['id']}): {problem['reason']}")
    if valid.shape[0] == 0:
        raise ValueError("no valid transactions to analyse.")
    return analysis.add_columns(valid), invalid


def run_analysis(args: argparse.Namespace) -> None:
    """Handle the Release 2 commands: analyse, filter and export."""
    df, invalid = load_valid(args.source)

    if args.command == "analyse":
        df = analysis.filter_transactions(df, args.month, args.category)
        if args.month or args.category:
            print(f"Filter: month={args.month or 'all'}, category={args.category or 'all'}")
        if df.shape[0] == 0:
            print("No transactions match the filter.")
            return
        print_frame("Overview (per currency)", analysis.overview(df))
        print_frame("Monthly summary", analysis.monthly_summary(df))
        print_frame("Expense ranking (share_pct = % of total expenses in that currency)",
                    analysis.category_ranking(df))

    elif args.command == "filter":
        selected = analysis.filter_transactions(df, args.month, args.category)
        print(f"Filter: month={args.month or 'all'}, category={args.category or 'all'}")
        if selected.shape[0] == 0:
            print("No transactions match the filter.")
            return
        columns = ["id", "date", "kind", "category", "amount", "currency"]
        print_frame("Matching transactions", selected[columns])
        print_frame("Totals (per currency)", analysis.overview(selected))

    elif args.command == "export":
        reports = {
            storage.EXPORT_NAMES[0]: analysis.monthly_summary(df),
            storage.EXPORT_NAMES[1]: analysis.category_ranking(df),
        }
        for name, frame in reports.items():
            target = args.out_dir / name
            storage.export_frame(frame, target, args.source)
            print(f"Wrote {target} ({frame.shape[0]} rows)")


def main() -> int:
    """Run one command. Returns 0 on success, 1 on error."""
    args = build_parser().parse_args()
    try:
        if args.command in ("analyse", "filter", "export"):
            run_analysis(args)
            return 0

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

    except (ValueError, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())