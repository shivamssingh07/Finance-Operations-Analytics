"""Revenue Analytics — monthly trend, growth rate, seasonality."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="Revenue Analytics", page_icon="💵", layout="wide")
inject_custom_css()
st.title("💵 Revenue Analytics")

result = get_pipeline_result()
mr = result.monthly_revenue

st.markdown(
    "**Business problem:** Is revenue growing consistently, or are there seasonal patterns "
    "and volatility that finance should plan around?"
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total All-Time Revenue", f"${result.kpis.total_revenue_all_time:,.0f}")
c2.metric("Current MRR", f"${result.kpis.current_mrr:,.0f}")
c3.metric("6-Month Avg Growth", f"{result.kpis.revenue_growth_rate_pct:+.2f}%")
c4.metric("Avg Revenue / Account", f"${result.kpis.avg_revenue_per_account:,.0f}")

section_divider()

st.subheader("Monthly Revenue Trend")
fig = go.Figure()
fig.add_trace(go.Scatter(x=mr["year_month"], y=mr["total_revenue"], mode="lines+markers",
                          line=dict(color="#3B82F6", width=3), name="Revenue"))
fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Revenue ($)")
st.plotly_chart(fig, use_container_width=True)

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Month-over-Month Growth Rate")
    fig2 = go.Figure(go.Bar(
        x=mr["year_month"], y=mr["revenue_growth"],
        marker_color=["#10B981" if v >= 0 else "#EF4444" for v in mr["revenue_growth"].fillna(0)],
    ))
    fig2.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Growth %")
    st.plotly_chart(fig2, use_container_width=True)

with col_b:
    st.subheader("Revenue by Quarter Position")
    quarterly = mr.groupby("quarter")["total_revenue"].mean().reset_index()
    fig3 = px.bar(quarterly, x="quarter", y="total_revenue", color="quarter",
                   color_discrete_sequence=px.colors.qualitative.Set2)
    fig3.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False, xaxis_title="Quarter")
    st.plotly_chart(fig3, use_container_width=True)

section_divider()

q4_avg = mr.loc[mr["is_q4"] == 1, "total_revenue"].mean()
other_avg = mr.loc[mr["is_q4"] == 0, "total_revenue"].mean()
q4_lift = (q4_avg / other_avg - 1) * 100 if other_avg else 0

insight_box(
    f"Q4 months average ${q4_avg:,.0f} in revenue vs. ${other_avg:,.0f} for other quarters "
    f"({q4_lift:+.1f}%), and the 6-month trailing growth rate is {result.kpis.revenue_growth_rate_pct:+.2f}%."
)
recommendation_box(
    "Build Q4 capacity (support staffing, onboarding bandwidth) ahead of the seasonal lift, "
    "and use the trailing growth rate as the baseline assumption for next quarter's revenue target."
)

with st.expander("View raw monthly revenue table"):
    st.dataframe(mr, use_container_width=True)
