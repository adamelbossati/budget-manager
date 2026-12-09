"""pandas analysis of valid transactions. No files, no input(), no print().

Every monetary total is calculated per currency: currencies are never added together.
"""

import pandas as pd

RANKING_COLUMNS = ["currency", "category", "expenses", "transactions",
                   "denominator", "share_pct"]


def add_columns(valid: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with derived columns: month, income and expense.

    income is the amount for income rows and 0 otherwise; expense is the opposite.
    month is a year-month text such as "2026-09", so different years stay separate.
    """
    df = valid.copy()
    dates = pd.to_datetime(df["date"], format="%Y-%m-%d")
    df["month"] = dates.dt.to_period("M").astype(str)
    df["income"] = df["amount"] * (df["kind"] == "income").astype(int)
    df["expense"] = df["amount"] * (df["kind"] == "expense").astype(int)
    return df


def overview(df: pd.DataFrame) -> pd.DataFrame:
    """Number of transactions, total income, total expenses and balance per currency."""
    summary = df.groupby("currency", as_index=False).agg(
        transactions=("id", "size"),
        income=("income", "sum"),
        expenses=("expense", "sum"),
    )
    summary["balance"] = summary["income"] - summary["expenses"]
    return summary.round(2)


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Income, expenses and balance for each currency and year-month."""
    summary = df.groupby(["currency", "month"], as_index=False).agg(
        transactions=("id", "size"),
        income=("income", "sum"),
        expenses=("expense", "sum"),
    )
    summary["balance"] = summary["income"] - summary["expenses"]
    return summary.sort_values(["currency", "month"]).round(2)


def share(part: float, whole: float) -> float | str:
    """Return part as a percentage of whole (1 decimal), or "N/A" if whole is 0."""
    if whole == 0:
        return "N/A"
    return round(100 * part / whole, 1)


def category_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """Expenses by category, highest first, with each category's share.

    Denominator: total expenses in the same currency (after any filter).
    A currency with no expenses gets one row with share "N/A".
    """
    expenses = df.loc[df["kind"] == "expense"]
    parts = []
    for currency in sorted(set(df["currency"])):
        in_currency = expenses.loc[expenses["currency"] == currency]
        whole = in_currency["amount"].sum()

        if whole == 0:
            parts.append(pd.DataFrame([{
                "currency": currency, "category": "(no expenses)", "expenses": 0.0,
                "transactions": 0, "denominator": 0.0, "share_pct": "N/A",
            }]))
            continue

        ranked = in_currency.groupby("category", as_index=False).agg(
            expenses=("amount", "sum"),
            transactions=("id", "size"),
        )
        # Highest first; ties are ordered by category name so the result is stable.
        ranked = ranked.sort_values(["expenses", "category"], ascending=[False, True])
        ranked["currency"] = currency
        ranked["denominator"] = round(whole, 2)
        ranked["share_pct"] = [share(value, whole) for value in ranked["expenses"]]
        ranked["expenses"] = ranked["expenses"].round(2)
        parts.append(ranked)

    if not parts:
        return pd.DataFrame(columns=RANKING_COLUMNS)
    return pd.concat(parts, ignore_index=True)[RANKING_COLUMNS]


def check_month(month: str) -> str:
    """Return month if it looks like YYYY-MM.

    Raises:
        ValueError: If the text is not in YYYY-MM form.
    """
    text = month.strip()
    if not (len(text) == 7 and text[4] == "-" and text[:4].isdigit()
            and text[5:].isdigit() and 1 <= int(text[5:]) <= 12):
        raise ValueError(f"month must be YYYY-MM, e.g. 2026-09, got '{text}'.")
    return text


def filter_transactions(df: pd.DataFrame, month: str | None = None,
                        category: str | None = None) -> pd.DataFrame:
    """Keep rows matching a year-month and/or category (both optional)."""
    mask = df["amount"] > 0  # every valid row; a starting mask to combine with &
    if month:
        mask = mask & (df["month"] == check_month(month))
    if category:
        mask = mask & (df["category"] == category.strip().lower())
    return df.loc[mask]