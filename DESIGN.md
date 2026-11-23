# Design Rationale

The key decision was to keep the budget logic separate from files. `Budget` (services.py)
only works on Transaction objects in memory. It never reads, writes or prints, so the tests
run without a terminal and mostly without files. The CLI does the file work for every
command: load the CSV, change the Budget, save it straight away. Saving writes a temporary
file and then replaces the real one, so a crash mid-write leaves the old file complete. That
is why undo is safe: undo means "remove the last transaction and save". It works the same way
after a crash and reload, because the state always comes from the file. Each Transaction
validates itself in `__init__`, using the checks in validation.py, so an invalid record can
never exist. One business interpretation: an unknown category is rejected, not mapped to
"other". Silently relabelling spending would make the category report look right while being
wrong.