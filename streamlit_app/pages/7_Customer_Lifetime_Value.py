"""Customer Lifetime Value — CLV distribution, CLV:CAC, payback period."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="Customer Lifetime Value", page_icon="💎", layout="wide")
inject_custom_css()
st.title("💎 Customer Lifetime Value")

result = get_pipeline_result()
customers = result.customers
clv_cac = result.clv_cac

st.markdown(
    "**Business problem:** Is it economically sound to keep acquiring customers at the current cost, "
    "and which plans/segments deliver the best long-run return?"
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Average CLV", f"${clv_cac['avg_clv']:,.0f}")
c2.metric("Estimated CAC", f"${clv_cac['estimated_cac']:,.0f}")
c3.metric("CLV : CAC Ratio", f"{clv_cac['clv_to_cac_ratio']:.2f}x")
c4.metric("Payback Period", f"{clv_cac['payback_period_months']:.1f} mo")

section_divider()

st.subheader("CLV Distribution")
fig = go.Figure()
fig.add_trace(go.Histogram(x=customers["clv"], nbinsx=50, marker_color="#9B59B6"))
fig.add_vline(x=customers["clv"].mean(), line_dash="dash", line_color="red",
              annotation_text=f"Mean ${customers['clv'].mean():,.0f}")
fig.add_vline(x=customers["clv"].median(), line_dash="dash", line_color="green",
              annotation_text=f"Median ${customers['clv'].median():,.0f}")
fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="CLV ($)")
st.plotly_chart(fig, use_container_width=True)

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Avg CLV by Segment")
    seg = result.clv_segment.reset_index()
    fig2 = px.bar(seg, x="segment", y="avg_clv", color="segment", color_discrete_sequence=px.colors.qualitative.Set2)
    fig2.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

with col_b:
    st.subheader("Avg CLV by Plan")
    plan = result.clv_plan.reset_index()
    fig3 = px.bar(plan, x="plan", y="Avg_CLV", color="plan", color_discrete_sequence=px.colors.qualitative.Pastel)
    fig3.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig3, use_container_width=True)

section_divider()

ratio = clv_cac["clv_to_cac_ratio"]
if ratio >= 3:
    verdict = "healthy (industry rule of thumb is 3x+)"
elif ratio >= 1:
    verdict = "marginal — approaching the break-even line"
else:
    verdict = "unsustainable — CAC exceeds lifetime value"

insight_box(
    f"CLV:CAC of {ratio:.2f}x is {verdict}. Payback period is {clv_cac['payback_period_months']:.1f} months, "
    f"meaning it takes roughly that long for a new customer's MRR to cover acquisition cost."
)
recommendation_box(
    "Segment acquisition spend by the plan/segment breakdown above rather than a blended CAC — "
    "channels feeding low-CLV segments should have a materially lower CAC target than those feeding Enterprise."
)

with st.expander("CLV methodology note"):
    st.markdown(
        "CLV here is computed as **historical realized revenue per customer** (sum of all transactions), "
        "not a forward-looking predictive CLV model. This is a conservative, defensible baseline; a natural "
        "extension is a probabilistic CLV model (e.g. BG/NBD + Gamma-Gamma) for forward-looking estimates — "
        "noted in the README's Future Improvements section."
    )
