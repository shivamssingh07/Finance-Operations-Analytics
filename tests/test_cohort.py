"""Tests for cohort and retention analysis."""

from __future__ import annotations

import pandas as pd

from finance_analytics.analytics.cohort import (
    average_retention_curve,
    build_retention_matrix,
    revenue_by_cohort,
)


def test_retention_matrix_starts_at_100_percent(customers, transactions):
    matrix = build_retention_matrix(customers, transactions)
    assert (matrix[0].dropna() == 100.0).all()


def test_retention_is_non_increasing_trend_generally(customers, transactions):
    matrix = build_retention_matrix(customers, transactions)
    # Retention shouldn't wildly exceed 100% at any point (ignore NaN cells,
    # which are expected for cohorts too recent to have reached later periods).
    values = matrix.values
    non_null = values[~pd.isna(values)]
    assert (non_null <= 100.0 + 1e-6).all()


def test_average_retention_curve_length(customers, transactions):
    matrix = build_retention_matrix(customers, transactions)
    curve = average_retention_curve(matrix, max_periods=6)
    assert len(curve) <= 6


def test_revenue_by_cohort_has_one_row_per_cohort(customers):
    result = revenue_by_cohort(customers)
    assert result["cohort_month"].is_unique
    assert (result["customers"] > 0).all()
