"""
Loads raw CSVs from disk into typed, parsed DataFrames.

Kept deliberately thin: parsing/typing only. Business-rule validation lives
in `finance_analytics.processing.cleaning` so this module has one job.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from finance_analytics.utils.exceptions import DataNotFoundError
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

DATE_COLUMNS = {
    "customers": ["signup_date", "churn_date", "last_transaction_date"],
    "transactions": ["transaction_date"],
    "monthly_revenue": ["year_month"],
}


def _read_csv(path: Path, date_columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        raise DataNotFoundError(f"Expected data file not found: {path}")
    logger.info("Loading %s", path)
    df = pd.read_csv(path)
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    logger.info("Loaded %s: %d rows x %d cols", path.name, *df.shape)
    return df


def load_customers(raw_dir: Path) -> pd.DataFrame:
    return _read_csv(Path(raw_dir) / "financial_customers.csv", DATE_COLUMNS["customers"])


def load_transactions(raw_dir: Path) -> pd.DataFrame:
    return _read_csv(Path(raw_dir) / "financial_transactions.csv", DATE_COLUMNS["transactions"])


def load_monthly_revenue(raw_dir: Path) -> pd.DataFrame:
    return _read_csv(Path(raw_dir) / "monthly_revenue.csv", DATE_COLUMNS["monthly_revenue"])


def load_all(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Load the three core tables in one call."""
    return {
        "customers": load_customers(raw_dir),
        "transactions": load_transactions(raw_dir),
        "monthly_revenue": load_monthly_revenue(raw_dir),
    }
