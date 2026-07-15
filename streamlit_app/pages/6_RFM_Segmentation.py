"""RFM Segmentation — Recency/Frequency/Monetary customer segments."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="RFM Segmentation", page_icon="🎯", layout="wide")
inject_custom_css()
st.title("🎯 RFM Segmentation")

result = get_pipeline_result()
rfm_table = result.rfm_table
rfm_summary = result.rfm_summary

st.markdown(
    "**Business problem:** A single churn-risk score doesn't tell marketing *how* to treat a customer — "
    "RFM buckets customers by recent activity, purchase frequency, and spend into segments each with a distinct playbook."
)

c1, c2, c3 = st.columns(3)
c1.metric("Segments Identified", f"{len(rfm_summary)}")
c2.metric("Champions", f"{int(rfm_summary.loc['Champions', 'Count']) if 'Champions' in rfm_summary.index else 0:,}")
c3.metric("At Risk (High Value)", f"{int(rfm_summary.loc['At Risk (High Value)', 'Count']) if 'At Risk (High Value)' in rfm_summary.index else 0:,}")

section_divider()

col_a, col_b = st.columns([1, 1])
with col_a:
    st.subheader("Segment Sizes")
    fig = px.bar(
        rfm_summary.reset_index().sort_values("Count"), x="Count", y="customer_segment", orientation="h",
        color="customer_segment", color_discrete_sequence=px.colors.qualitative.Bold,
    )
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    st.subheader("Segment Value (Total Monetary)")
    fig2 = px.treemap(
        rfm_summary.reset_index(), path=["customer_segment"], values="Total_Value",
        color="Avg_Monetary", color_continuous_scale="Blues",
    )
    fig2.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig2, use_container_width=True)

section_divider()

st.subheader("Segment Summary")
st.dataframe(
    rfm_summary.style.format({"Avg_Recency": "{:.0f}d", "Avg_Frequency": "{:.1f}", "Avg_Monetary": "${:,.0f}", "Total_Value": "${:,.0f}"}),
    use_container_width=True,
)

section_divider()

SEGMENT_PLAYBOOK = {
    "Champions": "Reward loyalty (early access, referral incentives) — protect, don't discount.",
    "Loyal Customers": "Upsell higher-tier plans; they already trust the product.",
    "New Customers": "Focus on onboarding completion and time-to-first-value.",
    "Promising": "Nurture with education content to build habitual usage.",
    "At Risk (High Value)": "Immediate, personal outreach — highest revenue-at-stake segment.",
    "At Risk": "Automated win-back campaign with a usage nudge or discount.",
    "Hibernating": "Low-cost reactivation email; deprioritize vs. other segments.",
    "Needs Attention": "Investigate usage friction; candidate for a customer success check-in.",
}
top_segment = rfm_summary["Count"].idxmax()
insight_box(
    f"'{top_segment}' is the largest RFM segment ({int(rfm_summary.loc[top_segment, 'Count']):,} customers). "
    f"{SEGMENT_PLAYBOOK.get(top_segment, '')}"
)
if "At Risk (High Value)" in rfm_summary.index:
    at_risk_value = rfm_summary.loc["At Risk (High Value)", "Total_Value"]
    recommendation_box(
        f"The 'At Risk (High Value)' segment represents ${at_risk_value:,.0f} in historical spend — "
        "route this list directly to account managers this week, before broader win-back campaigns."
    )

with st.expander("View per-customer RFM scores"):
    st.dataframe(rfm_table, use_container_width=True, height=400)
