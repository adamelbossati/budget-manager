"""Tests: expected behaviour is written before each assertion (Think -> Predict -> Test).

Run from the project folder:  python -m unittest discover tests -v
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from budget_manager.services import BudgetService  # noqa: E402
from budget_manager.validation import ValidationError, make_transaction  # noqa: E402

SAMPLE = Path(__file__).parent.parent / "data" / "sample_transactions.csv"


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "transactions.csv"

    def tearDown(self):
        self.tmp.cleanup()

    # --- Normal case ---
    def test_add_and_summary(self):
        # Expect: income 1200, expense 18.50 -> balance 1181.50 EUR
        s = BudgetService(self.file)
        s.add("income", "salary", "1200", date_text="2026-09-01")
        s.add("expense", "food", "18.50", date_text="2026-09-04")
        report = s.summary()["EUR"]
        self.assertEqual(report["income"], 1200.00)
        self.assertEqual(report["expense"], 18.50)
        self.assertEqual(report["balance"], 1181.50)
        self.assertEqual(report["by_category"], {"food": 18.50})

    # --- Boundary cases ---
    def test_zero_and_negative_amounts_rejected(self):
        # Expect: 0 and -5 rejected with "amount must be > 0."; 0.01 accepted
        for bad in ("0", "-5"):
            with self.assertRaisesRegex(ValidationError, r"amount must be > 0"):
                make_transaction("T001", "2026-09-04", "expense", "food", bad, "EUR")
        t = make_transaction("T001", "2026-09-04", "expense", "food", "0.01", "EUR")
        self.assertEqual(t.amount, 0.01)

    def test_unknown_category_rejected(self):
        # Expect: "gadgets" is not silently mapped to "other"; it is rejected
        with self.assertRaisesRegex(ValidationError, r"unknown category 'gadgets'"):
            make_transaction("T001", "2026-09-04", "expense", "gadgets", "10", "EUR")

    def test_ambiguous_inputs_rejected(self):
        # Expect: comma decimals, non-ISO dates and impossible dates are rejected
        cases = [("12,50", "2026-09-04"), ("10", "09/07/2026"), ("10", "2026-02-30")]
        for amount, day in cases:
            with self.assertRaises(ValidationError):
                make_transaction("T001", day, "expense", "food", amount, "EUR")

    def test_harmless_cleaning(self):
        # Expect: " Expense ", " Food ", "eur" normalise to expense/food/EUR
        t = make_transaction("T001", "2026-09-04", " Expense ", " Food ", "9.99", "eur")
        self.assertEqual((t.kind, t.category, t.currency), ("expense", "food", "EUR"))

    # --- Malformed input file ---
    def test_import_sample_reports_row_numbers(self):
        # Expect: 6 valid rows imported (T001-T003, T010 in USD, T011, T014)
        # and all 8 invalid rows reported with their spreadsheet row number.
        s = BudgetService(self.file)
        added, errors = s.import_csv(SAMPLE)
        self.assertEqual(len(added), 6)
        self.assertEqual(len(errors), 8)
        self.assertIn("Row 5: amount must be > 0.", errors)
        self.assertTrue(any(e.startswith("Row 8: has more columns") for e in errors))
        self.assertTrue(any(e.startswith("Row 6: unknown category 'gadgets'") for e in errors))

    # --- Persistence round-trip ---
    def test_save_load_round_trip(self):
        # Expect: a fresh service on the same file sees identical transactions
        s = BudgetService(self.file)
        s.add("expense", "food", "18.50", date_text="2026-09-04")
        s.add("income", "freelance", "300", currency="USD", date_text="2026-09-11")
        reloaded = BudgetService(self.file)
        self.assertEqual(reloaded.transactions, s.transactions)

    # --- Stretch: undo stays consistent with the file ---
    def test_undo_after_reload(self):
        # Expect: undo after a "restart" removes T002 from disk, and the next add reuses T002
        s = BudgetService(self.file)
        s.add("expense", "food", "10", date_text="2026-09-04")
        s.add("expense", "rent", "650", date_text="2026-09-05")
        restarted = BudgetService(self.file)          # simulates crash + reload
        removed = restarted.undo_last()
        self.assertEqual(removed.id, "T002")
        self.assertEqual([t.id for t in BudgetService(self.file).transactions], ["T001"])

    def test_undo_empty_is_clear_error(self):
        with self.assertRaisesRegex(ValidationError, r"nothing to undo"):
            BudgetService(self.file).undo_last()


if __name__ == "__main__":
    unittest.main()
