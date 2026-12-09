"""Release 2 tests (pandas). Expected values were worked out by hand from the sample files.

Run from the project folder:  uv run python tests/test_analysis.py
"""

from pathlib import Path

import pandas as pd

from budget_manager import analysis, quality, storage

VALID_FILE = Path("data") / "sample_valid.csv"
INVALID_FILE = Path("data") / "sample_invalid.csv"
TEST_DIR = Path("reports") / "test_output"


def prepared(path: Path) -> pd.DataFrame:
    """Read, validate and add derived columns, as the CLI does."""
    valid, invalid = quality.split_valid(storage.read_frame(path))
    return analysis.add_columns(valid)



def test_overview_and_monthly() -> None:
    df = prepared(VALID_FILE)
    summary = analysis.overview(df)
    eur = summary.loc[summary["currency"] == "EUR"].iloc[0]
    usd = summary.loc[summary["currency"] == "USD"].iloc[0]
    assert eur["transactions"] == 21, f"Got {eur['transactions']}"
    assert eur["income"] == 4500.00
    assert eur["expenses"] == 2771.50, f"Got {eur['expenses']}"
    assert eur["balance"] == 1728.50
    assert usd["income"] == 950.00 and usd["expenses"] == 0


    monthly = analysis.monthly_summary(df)
    september = monthly.loc[(monthly["currency"] == "EUR") & (monthly["month"] == "2026-09")]
    assert september.shape[0] == 1
    assert september.iloc[0]["expenses"] == 890.50
    assert september.iloc[0]["balance"] == 609.50



def test_category_ranking() -> None:

    ranking = analysis.category_ranking(prepared(VALID_FILE))
    eur = ranking.loc[ranking["currency"] == "EUR"]
    assert list(eur["category"])[:2] == ["rent", "food"], f"Got {list(eur['category'])}"
    assert eur.iloc[0]["expenses"] == 1950.00
    assert eur.iloc[0]["share_pct"] == 70.4
    assert eur.iloc[1]["share_pct"] == 9.6
    assert eur.iloc[0]["denominator"] == 2771.50
    assert round(sum(eur["share_pct"]), 0) == 100


def test_filter_month_and_category() -> None:
    selected = analysis.filter_transactions(prepared(VALID_FILE), month="2026-10", category="Food")
    assert list(selected["id"]) == ["T010", "T013"], f"Got {list(selected['id'])}"
    assert selected["amount"].sum() == 91.00


def test_boundaries() -> None:
    assert analysis.share(10, 0) == "N/A"
    ranking = analysis.category_ranking(prepared(VALID_FILE))
    usd = ranking.loc[ranking["currency"] == "USD"]
    assert usd.shape[0] == 1 and usd.iloc[0]["share_pct"] == "N/A"
    df = prepared(VALID_FILE)
    assert analysis.filter_transactions(df, category="gadgets").shape[0] == 0

    try:
        analysis.filter_transactions(df, month="2026-13")
    except ValueError as error:
        assert "month must be YYYY-MM" in str(error)
    else:
        assert False, "Expected ValueError for month 2026-13"



def test_invalid_rows_are_reported() -> None:

    raw = storage.read_frame(INVALID_FILE)
    valid, invalid = quality.split_valid(raw)
    assert raw.shape[0] == 14
    assert list(valid["id"]) == ["T101", "T113"], f"Got {list(valid['id'])}"
    assert invalid.shape[0] == 12
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert reasons[3].startswith("duplicate id T102") and reasons[14].startswith("duplicate id T102")
    assert reasons[4] == "date must be YYYY-MM-DD, got '2026-02-30'."
    assert reasons[6] == "amount must be > 0."
    assert reasons[8] == "amount must be a finite number, got 'inf'."
    assert reasons[12] == "missing value in: category."
    assert storage.read_frame(INVALID_FILE).shape[0] == 14


def test_missing_and_empty_files() -> None:
    try:
        storage.read_frame(Path("data") / "does_not_exist.csv")
    except FileNotFoundError as error:
        assert "file not found" in str(error)
    else:
        assert False, "Expected FileNotFoundError"

    TEST_DIR.mkdir(parents=True, exist_ok=True)
    header_only = TEST_DIR / "header_only.csv"
    header_only.write_text("id,date,kind,category,amount,currency\n", encoding="utf-8")
    try:
        storage.read_frame(header_only)
    except ValueError as error:
        assert "no transactions" in str(error)
    else:
        assert False, "Expected ValueError for a header-only file"


def test_export_read_back() -> None:

    monthly = analysis.monthly_summary(prepared(VALID_FILE))
    target = TEST_DIR / "monthly_summary.csv"
    storage.export_frame(monthly, target, VALID_FILE)
    reloaded = pd.read_csv(target)
    assert reloaded.shape == (6, 6), f"Got {reloaded.shape}"
    assert list(reloaded.columns) == ["currency", "month", "transactions",
                                      "income", "expenses", "balance"]
    assert reloaded.loc[2, "expenses"] == 995.00  # EUR 2026-11



    try:
        storage.export_frame(monthly, VALID_FILE, VALID_FILE)
    except ValueError as error:
        assert "refusing to overwrite" in str(error)
    else:
        assert False, "Expected ValueError when exporting over the source file"


if __name__ == "__main__":
    test_overview_and_monthly()
    test_category_ranking()
    test_filter_month_and_category()
    test_boundaries()
    test_invalid_rows_are_reported()
    test_missing_and_empty_files()
    test_export_read_back()
    print("All 7 Release 2 tests passed.")