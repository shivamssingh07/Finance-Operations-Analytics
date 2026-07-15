"""Cohort retention and revenue-cohort analysis."""

from __future__ import annotations

import pandas as pd

from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)


def build_retention_matrix(customers: pd.DataFrame, transactions: pd.DataFrame) -> pd.DataFrame:
    """
    Build a cohort x months-since-signup retention matrix (% of cohort still
    transacting in each subsequent month).
    """
    txns = transactions.merge(
        customers[["customer_id", "cohort_month"]], on="customer_id", how="left", suffixes=("", "_cust")
    )
    if "cohort_month" not in txns.columns:
        raise KeyError("transactions merge did not produce a cohort_month column")

    txns["transaction_month"] = txns["transaction_date"].dt.to_period("M")
    txns["cohort_period"] = pd.PeriodIndex(txns["cohort_month"].astype(str), freq="M")

    txns["period_number"] = (
        (txns["transaction_month"].dt.year - txns["cohort_period"].dt.year) * 12
        + (txns["transaction_month"].dt.month - txns["cohort_period"].dt.month)
    )

    cohort_data = txns.groupby(["cohort_period", "period_number"])["customer_id"].nunique().reset_index()
    cohort_pivot = cohort_data.pivot(index="cohort_period", columns="period_number", values="customer_id")

    cohort_sizes = cohort_pivot.iloc[:, 0]
    retention = cohort_pivot.divide(cohort_sizes, axis=0) * 100
    return retention.round(1)


def average_retention_curve(retention_matrix: pd.DataFrame, max_periods: int = 13) -> pd.Series:
    """Average retention % across all cohorts for each period-since-signup."""
    cols = [c for c in retention_matrix.columns if c < max_periods]
    return retention_matrix[cols].mean(axis=0)


def revenue_by_cohort(customers: pd.DataFrame) -> pd.DataFrame:
    """Total and average revenue generated per signup cohort."""
    grouped = customers.groupby("cohort_month").agg(
        customers=("customer_id", "count"),
        total_revenue=("total_revenue", "sum"),
        avg_clv=("clv", "mean"),
        churn_rate=("is_churned", "mean"),
    ).reset_index()
    grouped["churn_rate"] = (grouped["churn_rate"] * 100).round(1)
    return grouped.sort_values("cohort_month")
