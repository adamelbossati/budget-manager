# Personal Budget Manager — Release 1

A command-line budget manager: add, list, report, import and undo transactions, saved to a CSV file.
Uses only the Python standard library (Python 3.10+).

## Setup
```bash
cd budget-manager
python --version        # 3.10 or newer, nothing to install
```

## Run
```bash
python budget.py --help
python budget.py add expense food 18.50                     # date defaults to today, currency to EUR
python budget.py add income salary 1200 --date 2026-09-01
python budget.py add income freelance 300 --currency USD
python budget.py list                                        # or: list --kind expense --category food
python budget.py summary                                     # totals + balance per currency
python budget.py import data/sample_transactions.csv
python budget.py undo                                        # removes the last transaction from the file
```
Data is stored in `data/transactions.csv` (change it with `--file other.csv`).

## Example
```
$ python budget.py import data/sample_transactions.csv
Imported 6 transaction(s).
Rejected 8 row(s):
  Row 5: amount must be > 0.
  Row 6: unknown category 'gadgets'. Allowed: education, entertainment, food, ...
  Row 7: date must be YYYY-MM-DD, got '09/07/2026'.
  Row 8: has more columns than the header (unquoted comma, e.g. '12,50'? use 12.50).
  ...
$ python budget.py summary
[EUR] income 1200.00 | expense 723.79 | balance 476.21
    rent               650.00
    utilities           45.30
    food                28.49
[USD] income 300.00 | expense 0.00 | balance 300.00
```

## Test
```bash
python -m unittest discover tests -v
```
Covers a normal add + summary, boundary amounts (0, negative, 0.01), unknown categories,
ambiguous input (`12,50`, `09/07/2026`, `2026-02-30`), malformed CSV rows, the save/load
round-trip, and undo after a reload.

## Validation rules
| Field | Rule | Policy |
|---|---|---|
| id | `T` + 3+ digits | assigned automatically on add/import |
| date | ISO `YYYY-MM-DD`, must be a real date | other formats rejected |
| kind | `expense` or `income` | case/spaces cleaned, anything else rejected |
| category | controlled list (see `models.py`) | unknown → rejected with the allowed list, never mapped to `other` |
| amount | number > 0, max 2 decimals | `12,50`, `0`, `-5` rejected |
| currency | `EUR`, `USD`, `GBP` | lowercase accepted, others rejected |

## Known limitations
- No currency conversion: summaries are reported per currency, never mixed.
- Amounts use `float`; fine for display at 2 decimals, but `Decimal` would be safer for accounting.
- Undo removes the last transaction only (single level, no redo).
- Single user; no file locking if two terminals write at the same time.
- Imported rows get new IDs; IDs in the source file are only checked, not kept.
