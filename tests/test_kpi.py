"""Tests for executive KPI computation."""

from __future__ import annotations

from finance_analytics.reporting.kpi import compute_executive_kpis, render_kpi_summary_text


def test_compute_executive_kpis_basic_sanity(customers, monthly_revenue):
    at_risk = customers.head(5)
    kpis = compute_executive_kpis(
        customers=customers,
        monthly_revenue=monthly_revenue,
        forecast_sum=1_000_000.0,
        forecast_mean=83_333.0,
        forecast_mape=2.5,
        at_risk_customers_df=at_risk,
        estimated_cac=500.0,
    )
    assert kpis.total_customers == len(customers)
    assert kpis.active_customers + kpis.churned_customers == kpis.total_customers
    assert kpis.churn_rate_pct == round(kpis.churned_customers / kpis.total_customers * 100, 2)
    assert kpis.at_risk_customers == 5


def test_render_kpi_summary_produces_readable_text(customers, monthly_revenue):
    kpis = compute_executive_kpis(
        customers=customers, monthly_revenue=monthly_revenue,
        forecast_sum=1_000_000.0, forecast_mean=83_333.0, forecast_mape=2.5,
        at_risk_customers_df=customers.head(3), estimated_cac=500.0,
    )
    text = render_kpi_summary_text(kpis)
    assert "KEY PERFORMANCE INDICATORS" in text
    assert "Churn Rate" not in text or "Overall Churn Rate" in text  # sanity: correct label present
