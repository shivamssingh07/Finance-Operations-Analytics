"""KPI Dashboard — full KPI table, filterable and exportable."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, section_divider  # noqa: E402

st.set_page_config(page_title="KPI Dashboard", page_icon="📌", layout="wide")
inject_custom_css()
st.title("📌 KPI Dashboard")

result = get_pipeline_result()
kpis = result.kpis

st.markdown("Full, exportable KPI table — the same numbers used across every other page, in one place.")

KPI_GROUPS = {
    "Revenue": ["total_revenue_all_time", "current_mrr", "current_arr", "avg_revenue_per_account", "revenue_growth_rate_pct"],
    "Customers": ["total_customers", "active_customers", "churned_customers", "churn_rate_pct", "avg_customer_lifetime_months"],
    "Customer Value": ["avg_clv", "median_clv", "clv_to_cac_ratio", "avg_payback_months"],
    "Forecasting": ["forecast_next_12mo", "forecast_monthly_avg", "forecast_mape_pct"],
    "Risk": ["at_risk_customers", "at_risk_mrr", "at_risk_annual_revenue"],
}

kpi_dict = kpis.__dict__
for group, fields in KPI_GROUPS.items():
    st.subheader(group)
    cols = st.columns(len(fields))
    for col, field in zip(cols, fields, strict=True):
        value = kpi_dict[field]
        label = field.replace("_", " ").title()
        if "pct" in field or "rate" in field:
            col.metric(label, f"{value:.2f}%")
        elif any(k in field for k in ["revenue", "mrr", "arr", "clv", "forecast"]) and "pct" not in field:
            col.metric(label, f"${value:,.0f}")
        elif "months" in field:
            col.metric(label, f"{value:.1f} mo")
        elif "ratio" in field:
            col.metric(label, f"{value:.2f}x")
        else:
            col.metric(label, f"{value:,.0f}" if isinstance(value, (int, float)) else str(value))
    section_divider()

st.subheader("Export")
kpi_table = pd.DataFrame([kpi_dict]).T.reset_index()
kpi_table.columns = ["metric", "value"]
st.dataframe(kpi_table, use_container_width=True, height=500)
st.download_button(
    "⬇️ Download full KPI table (CSV)",
    data=kpi_table.to_csv(index=False).encode("utf-8"),
    file_name="executive_kpis.csv",
    mime="text/csv",
)
