"""Executive KPI computation and text report generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ExecutiveKPIs:
    """Flat bundle of headline KPIs used across the README, dashboards, and reports."""

    total_revenue_all_time: float
    current_mrr: float
    current_arr: float
    avg_revenue_per_account: float
    revenue_growth_rate_pct: float
    total_customers: int
    active_customers: int
    churned_customers: int
    churn_rate_pct: float
    avg_customer_lifetime_months: float
    avg_clv: float
    median_clv: float
    clv_to_cac_ratio: float
    avg_payback_months: float
    forecast_next_12mo: float
    forecast_monthly_avg: float
    forecast_mape_pct: float
    at_risk_customers: int
    at_risk_mrr: float
    at_risk_annual_revenue: float

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame([self.__dict__])


def compute_executive_kpis(
    customers: pd.DataFrame,
    monthly_revenue: pd.DataFrame,
    forecast_sum: float,
    forecast_mean: float,
    forecast_mape: float,
    at_risk_customers_df: pd.DataFrame,
    estimated_cac: float,
) -> ExecutiveKPIs:
    """Compute the full headline KPI set from clean, feature-enriched inputs."""
    total_revenue = float(customers["total_revenue"].sum())
    active = customers[customers["is_churned"] == 0]
    churned = customers[customers["is_churned"] == 1]
    current_mrr = float(active["mrr"].sum())

    growth = monthly_revenue["revenue_growth"].tail(6).mean()
    at_risk_mrr = float(at_risk_customers_df["mrr"].sum()) if len(at_risk_customers_df) else 0.0

    return ExecutiveKPIs(
        total_revenue_all_time=round(total_revenue, 2),
        current_mrr=round(current_mrr, 2),
        current_arr=round(current_mrr * 12, 2),
        avg_revenue_per_account=round(total_revenue / max(len(customers), 1), 2),
        revenue_growth_rate_pct=round(float(growth) if pd.notna(growth) else 0.0, 2),
        total_customers=len(customers),
        active_customers=len(active),
        churned_customers=len(churned),
        churn_rate_pct=round(len(churned) / max(len(customers), 1) * 100, 2),
        avg_customer_lifetime_months=round(float(customers["lifetime_months"].mean()), 1),
        avg_clv=round(float(customers["clv"].mean()), 2),
        median_clv=round(float(customers["clv"].median()), 2),
        clv_to_cac_ratio=round(float(customers["clv"].mean()) / estimated_cac, 2) if estimated_cac else float("nan"),
        avg_payback_months=round(estimated_cac / max(float(customers["mrr"].mean()), 1), 1),
        forecast_next_12mo=round(forecast_sum, 2),
        forecast_monthly_avg=round(forecast_mean, 2),
        forecast_mape_pct=round(forecast_mape, 2),
        at_risk_customers=len(at_risk_customers_df),
        at_risk_mrr=round(at_risk_mrr, 2),
        at_risk_annual_revenue=round(at_risk_mrr * 12, 2),
    )


def render_kpi_summary_text(kpis: ExecutiveKPIs) -> str:
    """Render the KPI bundle as a fixed-width text report (kpi_summary.txt style)."""
    return f"""
╔══════════════════════════════════════════════════════════════════════════╗
║                     KEY PERFORMANCE INDICATORS                            ║
╚══════════════════════════════════════════════════════════════════════════╝

REVENUE METRICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  • Total All-Time Revenue         : ${kpis.total_revenue_all_time:,.2f}
  • Current Monthly MRR             : ${kpis.current_mrr:,.2f}
  • Annual Recurring Revenue (ARR)  : ${kpis.current_arr:,.2f}
  • Average Revenue per Account     : ${kpis.avg_revenue_per_account:,.2f}
  • Revenue Growth Rate (6mo)       : {kpis.revenue_growth_rate_pct:+.2f}%

CUSTOMER METRICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  • Total Customers                 : {kpis.total_customers:,}
  • Active Customers                : {kpis.active_customers:,}
  • Churned Customers               : {kpis.churned_customers:,}
  • Overall Churn Rate              : {kpis.churn_rate_pct:.2f}%
  • Average Customer Lifetime       : {kpis.avg_customer_lifetime_months:.1f} months

CUSTOMER VALUE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  • Average CLV                     : ${kpis.avg_clv:,.2f}
  • Median CLV                      : ${kpis.median_clv:,.2f}
  • CLV to CAC Ratio                : {kpis.clv_to_cac_ratio:.2f}x
  • Average Payback Period          : {kpis.avg_payback_months:.1f} months

FORECASTING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  • Forecasted Revenue (Next 12mo)  : ${kpis.forecast_next_12mo:,.2f}
  • Expected Monthly Average        : ${kpis.forecast_monthly_avg:,.2f}
  • Model Accuracy (MAPE)           : {kpis.forecast_mape_pct:.2f}%

RISK METRICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  • At-Risk Customers (≥ threshold) : {kpis.at_risk_customers:,}
  • At-Risk MRR                     : ${kpis.at_risk_mrr:,.2f}
  • Potential Annual Revenue Loss   : ${kpis.at_risk_annual_revenue:,.2f}
"""


def save_kpi_summary(kpis: ExecutiveKPIs, output_path: Path) -> None:
    text = render_kpi_summary_text(kpis)
    Path(output_path).write_text(text, encoding="utf-8")
    logger.info("Saved KPI summary to %s", output_path)
