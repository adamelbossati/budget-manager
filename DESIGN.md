# Design Rationale

## Cleaning decision: reject, never repair
Release 2 never changes a value to make it fit. The CSV is read with `dtype=str`, so pandas does
not convert anything before validation. Each row is then checked against the same rules as
Release 1. A row that breaks a rule is excluded and reported with its row number and reason,
and the original file is left untouched. Duplicate ids are the clearest case. When an id
appears twice there is no reliable way to know which row is correct, so **every copy** is
rejected, not just the second one. Keeping "the first" would be a silent guess that changes the
totals. Rejecting both makes the problem visible, and the user fixes the source file.

## Architectural choice: one set of rules, separate layers
Validation is not rewritten in pandas. `quality.py` passes each raw row to `Transaction`, whose
`__init__` uses the Release 1 checks in `validation.py`. So the CLI `add` command and the file
analysis can never disagree about what a valid transaction is, and a rule changes in one place
only. pandas is used where it is strongest: grouping, aggregating, filtering and exporting the
valid rows in `analysis.py`. The layers stay separate. `storage.py` reads and writes files,
`quality.py` decides valid or invalid, `analysis.py` calculates (no files, no printing), and
`cli.py` only parses commands and prints. Because `analysis.py` takes a DataFrame and returns a
DataFrame, the tests check its results directly without the terminal.