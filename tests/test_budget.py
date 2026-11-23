"""Tests with plain assert. Expected behaviour is written above each check.

Run from the project folder:  uv run python tests/test_budget.py
"""

from pathlib import Path

from budget_manager import storage
from budget_manager.models import Transaction
from budget_manager.services import Budget

SAMPLE_FILE = Path("data") / "sample_transactions.csv"
TEST_FILE = Path("data") / "test_transactions.csv"


def expect_error(message: str, *args) -> None:
    """Check that Transaction(*args) raises ValueError containing message."""
    try:
        Transaction(*args)
    except ValueError as error:
        assert message in str(error), f"Got '{error}'"
        return
    assert False, f"Expected ValueError for {args}"


# Normal case
def test_add_and_summary() -> None:
    # Expect: income 1200, expense 18.50 -> balance 1181.50 EUR
    budget = Budget([])
    budget.add("2026-09-01", "income", "salary", "1200")
    budget.add("2026-09-04", "expense", "food", "18.50")
    report = budget.summary()["EUR"]
    assert report["balance"] == 1181.50, f"Got {report['balance']}"
    assert report["by_category"] == {"food": 18.50}


# Boundary: amount
def test_amount_boundaries() -> None:
    # Expect: 0 and -5 rejected; 0.01 accepted
    expect_error("amount must be > 0.", "T001", "2026-09-04", "expense", "food", "0")
    expect_error("amount must be > 0.", "T001", "2026-09-04", "expense", "food", "-5")
    assert Transaction("T001", "2026-09-04", "expense", "food", "0.01").amount == 0.01


# Boundary: unknown category and ambiguous input
def test_rejected_inputs() -> None:
    # Expect: never guessed or silently fixed
    expect_error("unknown category 'gadgets'", "T001", "2026-09-04", "expense", "gadgets", "10")
    expect_error("date must be YYYY-MM-DD", "T001", "09/07/2026", "expense", "food", "10")
    expect_error("date must be YYYY-MM-DD", "T001", "2026-02-30", "expense", "food", "10")
    expect_error("amount must be a number", "T001", "2026-09-04", "expense", "food", "12,50")


# Malformed file
def test_sample_file_errors() -> None:
    # Expect: 6 valid rows, 9 rejected rows (one is a duplicate id), each with its row number
    valid, errors = storage.load(SAMPLE_FILE)
    assert len(valid) == 6, f"Got {len(valid)}"
    assert len(errors) == 9, f"Got {len(errors)}"
    assert "Row 5: amount must be > 0." in errors
    assert "Row 16: duplicate id T003." in errors


# Persistence round trip
def test_save_and_load() -> None:
    # Expect: what we save is exactly what we load back
    budget = Budget([])
    budget.add("2026-09-04", "expense", "food", "18.50")
    budget.add("2026-09-11", "income", "freelance", "300", "USD")
    storage.save(TEST_FILE, budget.all())
    loaded, errors = storage.load(TEST_FILE)
    assert errors == []
    assert [t.to_dict() for t in loaded] == [t.to_dict() for t in budget.all()]


# Stretch: undo after a restart
def test_undo_after_reload() -> None:
    # Expect: after "restarting" (loading from disk), undo removes T002 from the file
    budget = Budget([])
    budget.add("2026-09-04", "expense", "food", "10")
    budget.add("2026-09-05", "expense", "rent", "650")
    storage.save(TEST_FILE, budget.all())

    restarted = Budget(storage.load(TEST_FILE)[0])
    removed = restarted.undo_last()
    storage.save(TEST_FILE, restarted.all())

    assert removed.id == "T002"
    assert [t.id for t in storage.load(TEST_FILE)[0]] == ["T001"]


if __name__ == "__main__":
    test_add_and_summary()
    test_amount_boundaries()
    test_rejected_inputs()
    test_sample_file_errors()
    test_save_and_load()
    test_undo_after_reload()
    print("All 6 tests passed.")