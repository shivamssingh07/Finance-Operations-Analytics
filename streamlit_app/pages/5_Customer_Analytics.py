"""Customer Analytics — segment, plan, and geographic composition, with interactive filters."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import apply_customer_filters, get_pipeline_result, render_sidebar_filters  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="Customer Analytics", page_icon="👥", layout="wide")
inject_custom_css()
st.title("👥 Customer Analytics")

result = get_pipeline_result()
customers = result.customers

filters = render_sidebar_filters(customers)
filtered = apply_customer_filters(customers, **filters)

st.markdown(
    "**Business problem:** Who are our customers, and how does the mix of segment/plan/geography "
    "shape revenue concentration and risk?"
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers (filtered)", f"{len(filtered):,}")
c2.metric("Total MRR (filtered)", f"${filtered['mrr'].sum():,.0f}")
c3.metric("Avg Usage Score", f"{filtered['usage_score'].mean():.0f}/100")
c4.metric("Churn Rate (filtered)", f"{filtered['is_churned'].mean() * 100:.1f}%")

section_divider()

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Customers by Segment")
    seg_counts = filtered["segment"].value_counts().reset_index()
    seg_counts.columns = ["segment", "count"]
    fig = px.bar(seg_counts, x="segment", y="count", color="segment", color_discrete_sequence=px.colors.qualitative.Set2)
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    st.subheader("Customers by Plan")
    plan_counts = filtered["plan"].value_counts().reset_index()
    plan_counts.columns = ["plan", "count"]
    fig2 = px.pie(plan_counts, names="plan", values="count", hole=0.5, color_discrete_sequence=px.colors.qualitative.Pastel)
    fig2.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig2, use_container_width=True)

col_c, col_d = st.columns(2)
with col_c:
    st.subheader("Customers by Industry")
    ind_counts = filtered["industry"].value_counts().reset_index()
    ind_counts.columns = ["industry", "count"]
    fig3 = px.bar(ind_counts, x="count", y="industry", orientation="h", color="industry",
                   color_discrete_sequence=px.colors.qualitative.Prism)
    fig3.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig3, use_container_width=True)

with col_d:
    st.subheader("Usage Score Distribution")
    fig4 = px.histogram(filtered, x="usage_score", nbins=40, color_discrete_sequence=["#3B82F6"])
    fig4.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig4, use_container_width=True)

section_divider()

top_segment = filtered["segment"].value_counts().idxmax()
mrr_concentration = filtered.groupby("segment")["mrr"].sum().sort_values(ascending=False)
top_mrr_share = mrr_concentration.iloc[0] / mrr_concentration.sum() * 100 if len(mrr_concentration) else 0

insight_box(
    f"'{top_segment}' is the largest segment by customer count, but revenue concentration "
    f"({mrr_concentration.index[0] if len(mrr_concentration) else 'N/A'} = {top_mrr_share:.0f}% of filtered MRR) "
    "doesn't always follow customer count — a small number of Enterprise accounts often carry outsized MRR share."
)
recommendation_box(
    "Track MRR concentration by segment quarterly — if a small number of accounts dominate revenue, "
    "prioritize dedicated account management and churn-risk monitoring for that group specifically."
)

with st.expander("View filtered customer table"):
    st.dataframe(
        filtered[["customer_id", "segment", "plan", "industry", "country", "mrr", "usage_score", "nps_score", "is_churned"]],
        use_container_width=True, height=400,
    )
