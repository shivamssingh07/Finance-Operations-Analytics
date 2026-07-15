"""Profitability Analysis — gross margin & profit by segment and geography."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, section_divider  # noqa: E402

st.set_page_config(page_title="Profitability Analysis", page_icon="🧮", layout="wide")
inject_custom_css()
st.title("🧮 Profitability Analysis")

result = get_pipeline_result()
profitability = result.profitability
geography = result.geography

st.markdown(
    "**Business problem:** Revenue isn't the same as profit — which segments and regions actually "
    "generate margin, and where should sales/marketing spend concentrate?"
)

st.subheader("Revenue vs. Gross Profit by Segment")
fig = go.Figure()
fig.add_trace(go.Bar(name="Revenue", x=profitability.index, y=profitability["Total_Revenue"], marker_color="#3B82F6"))
fig.add_trace(go.Bar(name="Gross Profit", x=profitability.index, y=profitability["Gross_Profit"], marker_color="#10B981"))
fig.update_layout(barmode="group", height=400, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    profitability.style.format({
        "Total_Revenue": "${:,.0f}", "Avg_Revenue_Per_Customer": "${:,.0f}",
        "Gross_Margin_Pct": "{:.0%}", "Gross_Profit": "${:,.0f}",
    }),
    use_container_width=True,
)

section_divider()

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Revenue by Geography")
    fig2 = px.pie(geography.reset_index(), names="country", values="Total_Revenue", hole=0.5,
                   color_discrete_sequence=px.colors.qualitative.Set3)
    fig2.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig2, use_container_width=True)

with col_b:
    st.subheader("Gross Margin % by Segment")
    fig3 = px.bar(profitability.reset_index(), x="segment", y="Gross_Margin_Pct",
                   color="segment", color_discrete_sequence=px.colors.qualitative.Pastel)
    fig3.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), showlegend=False, yaxis_tickformat=".0%")
    st.plotly_chart(fig3, use_container_width=True)

section_divider()

best_segment = profitability["Gross_Profit"].idxmax()
best_margin_segment = profitability["Gross_Margin_Pct"].idxmax()

insight_box(
    f"'{best_segment}' generates the highest absolute gross profit, while '{best_margin_segment}' has "
    f"the highest margin ({profitability.loc[best_margin_segment, 'Gross_Margin_Pct']:.0%}) — these aren't "
    "always the same segment, which matters for where incremental acquisition spend goes furthest."
)
recommendation_box(
    "Weight new customer acquisition budget toward the highest-margin segment rather than pure "
    "revenue volume, and revisit discounting policy for segments with margin materially below the portfolio average."
)

st.caption(
    "Gross margin assumptions are configured per segment in `finance_analytics/config/settings.py` "
    "(BusinessConfig.gross_margin_by_segment) — adjust these to match actual COGS data when available."
)
