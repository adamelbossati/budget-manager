# Personal Budget Manager — Release 2

A command-line budget manager. Release 1 stores transactions (add, list, summary, import, undo).
Release 2 adds a pandas analysis of any transactions CSV: a data quality report, an overview,
a monthly summary, an expense ranking with percentages, filters and CSV exports.

**Assessed commit:** `<paste the output of: git rev-parse --short HEAD>`

## Setup
```
uv sync
```
Installs pandas into the project's `.venv`. Requires uv.

## Commands

### Release 2: analysis (the input file is only read, never changed)
```
# Analyse a supplied file: quality report, overview, monthly summary, ranking
uv run python -m budget_manager.cli analyse data/sample_valid.csv

# Analyse a file that contains invalid rows
uv run python -m budget_manager.cli analyse data/sample_invalid.csv

# Filter transactions by year-month and/or category
uv run python -m budget_manager.cli filter data/sample_valid.csv --month 2026-10 --category food
uv run python -m budget_manager.cli analyse data/sample_valid.csv --month 2026-11

# Export the monthly summary and the category ranking
uv run python -m budget_manager.cli export data/sample_valid.csv --out-dir reports
```

### Release 1: the transaction store (`data/transactions.csv`)
```
uv run python -m budget_manager.cli add expense food 18.50
uv run python -m budget_manager.cli list --kind expense
uv run python -m budget_manager.cli summary
uv run python -m budget_manager.cli import data/sample_transactions.csv
uv run python -m budget_manager.cli undo
```
`analyse data/transactions.csv` works on the store too, because it uses the same CSV schema.

## Examples

```
$ uv run python -m budget_manager.cli filter data/sample_valid.csv --month 2026-10 --category food
data/sample_valid.csv: 24 row(s) read, 24 valid, 0 invalid (the file itself is not changed).
Filter: month=2026-10, category=food

== Matching transactions ==
  id       date    kind category  amount currency
T010 2026-10-05 expense     food   52.25      EUR
T013 2026-10-22 expense     food   38.75      EUR

== Totals (per currency) ==
currency  transactions  income  expenses  balance
     EUR             2     0.0      91.0    -91.0
```

```
$ uv run python -m budget_manager.cli analyse data/sample_invalid.csv
data/sample_invalid.csv: 14 row(s) read, 2 valid, 12 invalid (the file itself is not changed).

== Invalid rows (excluded from the analysis) ==
Row 3 (T102): duplicate id T102: every copy is rejected, fix the source file.
Row 4 (T103): date must be YYYY-MM-DD, got '2026-02-30'.
Row 6 (T105): amount must be > 0.
Row 8 (T107): amount must be a finite number, got 'inf'.
Row 12 (T111): missing value in: category.
...
```

Exported files (in `reports/`):
- `monthly_summary.csv`: currency, month, transactions, income, expenses, balance
- `category_ranking.csv`: currency, category, expenses, transactions, denominator, share_pct

## Data quality rules
| Check | Rule | What happens |
|---|---|---|
| File | must exist and have a header | clear error, exit code 1 |
| Columns | id, date, kind, category, amount, currency | missing columns are named, exit code 1 |
| Rows | at least one row, and at least one valid row | clear error, exit code 1 |
| Missing value | no empty cells | row rejected, column named |
| id | `T` + digits | row rejected |
| date | real date in `YYYY-MM-DD` | row rejected (e.g. `2026-02-30`, `09/07/2026`) |
| kind | `expense` or `income` | row rejected |
| category | fixed list in `validation.py` | row rejected, never mapped to `other` |
| amount | finite number > 0 | row rejected (`0`, `-12`, `inf`, `12,50`) |
| currency | `EUR`, `USD`, `GBP` | row rejected |
| Duplicate id | an id may appear once | **every copy** rejected |

Invalid rows are reported with their spreadsheet row number (header = row 1) and are left out
of the analysis. The input file is never edited.

Percentages: `share_pct` = category expenses ÷ total expenses **in the same currency** × 100
(the `denominator` column shows that total). If the total is 0, `share_pct` is `N/A`.

## Tests
```
uv run python tests/test_analysis.py   # Release 2: 7 tests
uv run python tests/test_budget.py     # Release 1: 6 tests
```
Release 2 tests: a normal overview and monthly summary, the category ranking and percentages, a
filter, boundary cases (`N/A` for a zero denominator, no matches, an impossible month), invalid
data from `sample_invalid.csv`, missing and header-only files, and an export/read-back check.

## Findings (from `data/sample_valid.csv`)
- Rent is the largest expense: EUR 1,950.00 of EUR 2,771.50, that is **70.4%** of all EUR
  expenses over the three months.
- November had the lowest EUR balance, **EUR 505.00** compared with EUR 609.50 in September and
  EUR 614.00 in October, mainly because of a one-off EUR 120.00 education expense.
- Limitation: the sample is small, made up and only covers September to November 2026. USD
  freelance income (USD 950.00) cannot be compared with EUR spending, because the program does
  not use exchange rates.

## Known limitations
- No currency conversion: every total and percentage is per currency.
- Amounts are `float`, so totals are rounded to 2 decimals; `Decimal` would be exact.
- Duplicate ids are rejected entirely; the user must fix the source file.
- Files must be comma-separated UTF-8. A row with an unquoted comma (e.g. `12,50`) stops the
  whole file from loading, because the columns no longer line up.
- Undo (Release 1) removes only the last transaction.