"""Executive Dashboard — single-page KPI summary for leadership."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="Executive Dashboard", page_icon="📊", layout="wide")
inject_custom_css()
st.title("📊 Executive Dashboard")

result = get_pipeline_result()
kpis = result.kpis

st.markdown(
    "**Business problem:** Leadership needs a single view answering "
    "*'is the business healthy, growing, and where's the risk?'* without digging through separate reports."
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("ARR", f"${kpis.current_arr:,.0f}", f"{kpis.revenue_growth_rate_pct:+.1f}% (6mo avg)")
c2.metric("Active Customers", f"{kpis.active_customers:,}")
c3.metric("Churn Rate", f"{kpis.churn_rate_pct:.1f}%")
c4.metric("Avg CLV", f"${kpis.avg_clv:,.0f}")
c5.metric("At-Risk MRR", f"${kpis.at_risk_mrr:,.0f}")

section_divider()

left, right = st.columns([2, 1])

with left:
    st.subheader("Revenue: History & 12-Month Forecast")
    hist = result.forecast_result.history
    fc = result.forecast_result.forecast
    ci = result.forecast_result.conf_int
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.index, y=hist.values, name="Historical", line=dict(color="#3B82F6", width=3)))
    fig.add_trace(go.Scatter(x=fc.index, y=fc.values, name="Forecast", line=dict(color="#10B981", width=3, dash="dash")))
    fig.add_trace(go.Scatter(
        x=list(fc.index) + list(fc.index[::-1]),
        y=list(ci.iloc[:, 1]) + list(ci.iloc[:, 0][::-1]),
        fill="toself", fillcolor="rgba(16,185,129,0.15)", line=dict(color="rgba(0,0,0,0)"),
        name="95% Confidence Interval", showlegend=True,
    ))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Customer Risk Mix")
    risk_counts = (
        result.churn_result.scored_customers.loc[result.churn_result.scored_customers["is_churned"] == 0, "risk_category"]
        .value_counts().reindex(["Low", "Medium", "High", "Critical"]).fillna(0)
    )
    fig2 = go.Figure(go.Pie(
        labels=risk_counts.index, values=risk_counts.values, hole=0.55,
        marker=dict(colors=["#10B981", "#F59E0B", "#F97316", "#EF4444"]),
    ))
    fig2.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), showlegend=True)
    st.plotly_chart(fig2, use_container_width=True)

section_divider()

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Revenue & Profit by Segment")
    profitability = result.profitability
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(name="Revenue", x=profitability.index, y=profitability["Total_Revenue"], marker_color="#3B82F6"))
    fig3.add_trace(go.Bar(name="Gross Profit", x=profitability.index, y=profitability["Gross_Profit"], marker_color="#10B981"))
    fig3.update_layout(barmode="group", height=340, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig3, use_container_width=True)

with col_b:
    st.subheader("Avg Cohort Retention Curve")
    curve = result.retention_matrix.pipe(lambda m: m[[c for c in m.columns if c < 13]]).mean(axis=0)
    fig4 = go.Figure(go.Scatter(x=curve.index, y=curve.values, fill="tozeroy", line=dict(color="#EF4444", width=3)))
    fig4.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), yaxis_range=[0, 105],
                        xaxis_title="Months since signup", yaxis_title="Retention %")
    st.plotly_chart(fig4, use_container_width=True)

section_divider()

insight_box(
    f"Churn is concentrated in the first year: average retained tenure is "
    f"{kpis.avg_customer_lifetime_months:.0f} months, and {kpis.at_risk_customers:,} active customers "
    f"(${kpis.at_risk_mrr:,.0f} MRR) are currently flagged high/critical risk by the churn model."
)
recommendation_box(
    "Prioritize proactive outreach to the Critical/High risk segments before month 6 of tenure — "
    "this is where the retention curve drops fastest — and route the at-risk customer list "
    "(Churn Prediction page → Download) to Customer Success this week."
)

st.caption(
    f"Forecast MAPE: {kpis.forecast_mape_pct:.2f}% · CLV:CAC {kpis.clv_to_cac_ratio:.1f}x · "
    f"Payback period {kpis.avg_payback_months:.1f} months"
)
