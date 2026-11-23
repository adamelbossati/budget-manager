# Personal Budget Manager — Release 1

A command-line budget manager: add, list, report, import and undo transactions, saved to a CSV file.
Standard library only. Managed with uv.

## Setup
```
uv sync
```

## Run
```
uv run python -m budget_manager.cli --help
uv run python -m budget_manager.cli add expense food 18.50              # date = today, currency = EUR
uv run python -m budget_manager.cli add income salary 1200 --date 2026-09-01
uv run python -m budget_manager.cli add income freelance 300 --currency USD
uv run python -m budget_manager.cli list --kind expense --category food
uv run python -m budget_manager.cli summary
uv run python -m budget_manager.cli import data/sample_transactions.csv
uv run python -m budget_manager.cli undo
```
Data is stored in `data/transactions.csv` (change it with `--file`).

## Example
```
$ uv run python -m budget_manager.cli import data/sample_transactions.csv
Imported 6 transaction(s).
Rejected 9 row(s):
  Row 5: amount must be > 0.
  Row 6: unknown category 'gadgets'. Allowed: education, entertainment, ...
  Row 7: date must be YYYY-MM-DD, got '09/07/2026'.
  Row 8: has more columns than the header (unquoted comma, e.g. '12,50'? use 12.50).
  ...
  Row 16: duplicate id T003.
```

## Test
```
uv run python tests/test_budget.py
```
6 tests: a normal add + summary, amount boundaries (0, -5, 0.01), rejected inputs
(unknown category, wrong date format, impossible date, `12,50`), a malformed CSV with row
numbers, a save/load round trip, and undo after a reload.

## Validation rules
| Field | Rule | Policy |
|---|---|---|
| id | `T` + digits | given automatically; duplicates rejected on import |
| date | ISO `YYYY-MM-DD`, real date | other formats rejected |
| kind | `expense` or `income` | case and spaces cleaned, anything else rejected |
| category | fixed list in `validation.py` | unknown → rejected, never mapped to `other` |
| amount | number > 0 | `0`, `-5`, `12,50` rejected |
| currency | `EUR`, `USD`, `GBP` | lowercase accepted, others rejected |

## Known limitations
- No currency conversion: totals are shown per currency.
- Amounts are `float`; `Decimal` would be safer for money.
- Undo removes only the last transaction (no redo).
- Imported rows get new ids; ids in the source file are only checked for duplicates.