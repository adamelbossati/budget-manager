# Design Rationale

The key decision was to make the file on disk the only source of truth. `BudgetService` loads the
CSV when it starts and saves after every change (add, import, undo). Each save writes a temporary
file and swaps it in with `os.replace`, so a crash mid-write leaves the previous complete version.
This is what makes undo safe: undo means "remove the last row and save". It behaves the same way
in a running session and after a crash and reload, and an in-memory undo history can never fall
out of step with the file. The layers follow the brief. `cli.py` only parses arguments and prints.
`services.py` holds the budget rules and never prints. `storage.py` only reads and writes CSV. All
checks live in `validation.py`, so typing a transaction and importing a CSV apply the same rules.
One business interpretation: an unknown category is rejected, not mapped to `other`. Silently
re-labelling spending would make the category report look correct while being wrong.
