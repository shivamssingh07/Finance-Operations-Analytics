"""
Data validation and cleaning.

Every function returns a report dict alongside the cleaned DataFrame so
pipeline callers (and the Streamlit app) can surface exactly what was found
and fixed, rather than silently mutating data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from finance_analytics.utils.exceptions import DataValidationError
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

REQUIRED_CUSTOMER_COLUMNS = {
    "customer_id", "signup_date", "segment", "plan", "mrr", "is_churned",
}
REQUIRED_TRANSACTION_COLUMNS = {
    "transaction_id", "customer_id", "transaction_date", "amount", "status",
}


@dataclass
class CleaningReport:
    """Summary of what the cleaning step found and changed."""

    table_name: str
    rows_in: int
    rows_out: int
    duplicates_removed: int = 0
    nulls_filled: dict[str, int] = field(default_factory=dict)
    invalid_rows_removed: int = 0
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "table_name": self.table_name,
            "rows_in": self.rows_in,
            "rows_out": self.rows_out,
            "duplicates_removed": self.duplicates_removed,
            "nulls_filled": self.nulls_filled,
            "invalid_rows_removed": self.invalid_rows_removed,
            "notes": self.notes,
        }


def validate_schema(df: pd.DataFrame, required_columns: set[str], table_name: str) -> None:
    """Raise DataValidationError if required columns are missing."""
    missing = required_columns - set(df.columns)
    if missing:
        raise DataValidationError(
            f"'{table_name}' is missing required columns: {sorted(missing)}"
        )


def clean_customers(customers: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """
    Validate and clean the customer master table.

    Rules applied:
    - Schema check for required columns.
    - Drop exact-duplicate customer_id rows (keep first).
    - Drop rows with negative or null MRR (cannot be a valid subscription).
    - Fill missing usage/NPS/support-ticket signals with column median
      (these are behavioral signals, not identifiers, so median imputation
      is defensible and documented rather than silently dropping rows).
    - Coerce is_churned to a clean 0/1 integer flag.
    """
    validate_schema(customers, REQUIRED_CUSTOMER_COLUMNS, "customers")
    report = CleaningReport(table_name="customers", rows_in=len(customers), rows_out=0)
    df = customers.copy()

    before = len(df)
    df = df.drop_duplicates(subset="customer_id", keep="first")
    report.duplicates_removed = before - len(df)

    before = len(df)
    df = df[df["mrr"].notna() & (df["mrr"] >= 0)]
    report.invalid_rows_removed += before - len(df)

    for col in ["usage_score", "nps_score", "support_tickets"]:
        if col in df.columns:
            n_missing = int(df[col].isna().sum())
            if n_missing:
                df[col] = df[col].fillna(df[col].median())
                report.nulls_filled[col] = n_missing

    if "is_churned" in df.columns:
        df["is_churned"] = df["is_churned"].fillna(0).astype(int)

    if "total_revenue" in df.columns:
        neg_revenue = int((df["total_revenue"] < 0).sum())
        if neg_revenue:
            report.notes.append(f"{neg_revenue} customers had negative total_revenue; clipped to 0")
            df["total_revenue"] = df["total_revenue"].clip(lower=0)

    report.rows_out = len(df)
    logger.info("Cleaned customers: %s", report.as_dict())
    return df.reset_index(drop=True), report


def clean_transactions(transactions: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """
    Validate and clean the transactions table.

    Rules applied:
    - Schema check for required columns.
    - Drop exact-duplicate transaction_id rows.
    - Drop transactions with non-positive amounts or missing dates
      (a $0 or negative "payment" is not a real revenue event here).
    - Keep only status == 'Completed' for revenue calculations; flag others.
    """
    validate_schema(transactions, REQUIRED_TRANSACTION_COLUMNS, "transactions")
    report = CleaningReport(table_name="transactions", rows_in=len(transactions), rows_out=0)
    df = transactions.copy()

    before = len(df)
    df = df.drop_duplicates(subset="transaction_id", keep="first")
    report.duplicates_removed = before - len(df)

    before = len(df)
    df = df[df["transaction_date"].notna()]
    report.invalid_rows_removed += before - len(df)

    before = len(df)
    invalid_amount = df["amount"].isna() | (df["amount"] <= 0)
    if invalid_amount.any():
        report.notes.append(f"{int(invalid_amount.sum())} transactions had null/non-positive amount and were removed")
        df = df[~invalid_amount]
    report.invalid_rows_removed += before - len(df)

    non_completed = int((df["status"] != "Completed").sum()) if "status" in df.columns else 0
    if non_completed:
        report.notes.append(f"{non_completed} non-'Completed' transactions retained but flagged for exclusion from revenue KPIs")

    report.rows_out = len(df)
    logger.info("Cleaned transactions: %s", report.as_dict())
    return df.reset_index(drop=True), report


def detect_outliers_iqr(series: pd.Series, k: float = 1.5) -> pd.Series:
    """Return a boolean mask flagging IQR-based outliers in a numeric series."""
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - k * iqr, q3 + k * iqr
    return (series < lower) | (series > upper)
