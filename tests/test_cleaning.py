"""Tests for data validation and cleaning."""

from __future__ import annotations

import pandas as pd
import pytest

from finance_analytics.processing.cleaning import (
    clean_customers,
    clean_transactions,
    detect_outliers_iqr,
    validate_schema,
)
from finance_analytics.utils.exceptions import DataValidationError


def test_clean_customers_removes_duplicates(customers):
    dupped = pd.concat([customers, customers.iloc[[0]]], ignore_index=True)
    cleaned, report = clean_customers(dupped)
    assert report.duplicates_removed == 1
    assert cleaned["customer_id"].is_unique


def test_clean_customers_removes_negative_mrr(customers):
    tainted = customers.copy()
    tainted.loc[0, "mrr"] = -50
    cleaned, report = clean_customers(tainted)
    assert (cleaned["mrr"] >= 0).all()
    assert report.invalid_rows_removed >= 1


def test_clean_customers_raises_on_missing_columns(customers):
    broken = customers.drop(columns=["mrr"])
    with pytest.raises(DataValidationError):
        clean_customers(broken)


def test_clean_transactions_removes_nonpositive_amounts(transactions):
    tainted = transactions.copy()
    tainted.loc[0, "amount"] = -10
    tainted.loc[1, "amount"] = 0
    cleaned, report = clean_transactions(tainted)
    assert (cleaned["amount"] > 0).all()


def test_clean_transactions_removes_duplicate_ids(transactions):
    dupped = pd.concat([transactions, transactions.iloc[[0]]], ignore_index=True)
    cleaned, report = clean_transactions(dupped)
    assert report.duplicates_removed == 1
    assert cleaned["transaction_id"].is_unique


def test_validate_schema_passes_with_all_columns(customers):
    validate_schema(customers, {"customer_id", "mrr"}, "customers")  # should not raise


def test_detect_outliers_iqr_flags_extreme_values():
    series = pd.Series([1, 2, 3, 4, 5, 1000])
    outliers = detect_outliers_iqr(series)
    assert outliers.iloc[-1] == True  # noqa: E712
    assert not outliers.iloc[:-1].any()
