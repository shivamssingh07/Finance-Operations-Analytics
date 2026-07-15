"""
Finance Analytics — Streamlit Application (Home)

Run with:  streamlit run streamlit_app/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, section_divider  # noqa: E402

st.set_page_config(
    page_title="Finance Analytics | Executive Portfolio",
    page_icon="💹",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_custom_css()

st.title("💹 Finance Operations Analytics")
st.caption("End-to-end SaaS financial analytics: forecasting, churn, RFM, CLV, cohort retention, and profitability.")

with st.spinner("Loading analytics pipeline..."):
    result = get_pipeline_result()

kpis = result.kpis

col1, col2, col3, col4 = st.columns(4)
col1.metric("Annual Recurring Revenue", f"${kpis.current_arr:,.0f}")
col2.metric("Active Customers", f"{kpis.active_customers:,}", delta=f"-{kpis.churned_customers:,} churned")
col3.metric("Churn Rate", f"{kpis.churn_rate_pct:.1f}%")
col4.metric("CLV : CAC Ratio", f"{kpis.clv_to_cac_ratio:.1f}x")

section_divider()

st.subheader("Navigate this app")
st.markdown(
    """
Use the sidebar to explore each analysis area. Every page follows the same
structure: **Business Problem → Analysis → Key Insight → Recommendation →
Expected Impact**, so it reads like an analyst's deliverable, not just a
chart gallery.

| Page | What it covers |
|---|---|
| 📊 Executive Dashboard | Company-wide KPI summary, single-page view for leadership |
| 💵 Revenue Analytics | Monthly revenue trend, growth rate, seasonality |
| 📈 Revenue Forecasting | 12-month SARIMA forecast with confidence intervals |
| 🧮 Profitability Analysis | Gross margin & profit by segment and geography |
| 👥 Customer Analytics | Segment, plan, and geographic composition |
| 🎯 RFM Segmentation | Recency/Frequency/Monetary customer segments |
| 💎 Customer Lifetime Value | CLV distribution, CLV:CAC, payback period |
| ⚠️ Churn Prediction | Model comparison, ROC curves, at-risk customer list |
| 📌 KPI Dashboard | Full KPI table, filterable and exportable |
| ⬇️ Download Reports | Export any table/report as CSV |
"""
)

section_divider()
st.caption(
    f"Best churn model: **{result.churn_result.best_model_name}** "
    f"(ROC AUC {result.churn_result.evaluations[result.churn_result.best_model_name].roc_auc:.3f}) · "
    f"Forecast MAPE: **{result.forecast_result.mape:.2f}%** · "
    f"Optimal K-Means clusters: **{result.optimal_k}**"
)
