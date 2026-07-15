"""Tests for RFM segmentation, CLV, and profitability analysis."""

from __future__ import annotations

from finance_analytics.analytics.profitability import (
    cluster_customers,
    geographic_analysis,
    segment_profitability,
)
from finance_analytics.analytics.rfm_clv import (
    clv_by_plan,
    clv_by_segment,
    estimate_clv_to_cac,
    run_rfm_segmentation,
)
from finance_analytics.config.settings import RFMConfig


def test_rfm_segmentation_covers_all_customers(customers):
    rfm_table, summary = run_rfm_segmentation(customers, RFMConfig(n_bins=5))
    assert len(rfm_table) == len(customers)
    assert summary["Count"].sum() == len(customers)


def test_clv_by_segment_has_expected_columns(customers):
    result = clv_by_segment(customers)
    assert {"avg_clv", "median_clv", "churn_rate"} <= set(result.columns)


def test_clv_by_plan_sorted_descending(customers):
    result = clv_by_plan(customers)
    assert list(result["Avg_CLV"]) == sorted(result["Avg_CLV"], reverse=True)


def test_estimate_clv_to_cac_returns_positive_ratio(customers):
    result = estimate_clv_to_cac(customers, estimated_cac=500)
    assert result["clv_to_cac_ratio"] > 0


def test_segment_profitability_gross_profit_le_revenue(customers):
    result = segment_profitability(customers)
    assert (result["Gross_Profit"] <= result["Total_Revenue"]).all()


def test_geographic_analysis_totals_match_customer_count(customers):
    result = geographic_analysis(customers)
    assert result["Customers"].sum() == len(customers)


def test_cluster_customers_assigns_every_customer(customers):
    clustered, summary, k = cluster_customers(customers)
    assert clustered["cluster"].notna().all()
    assert summary["Customers"].sum() == len(customers)
    assert k >= 2
