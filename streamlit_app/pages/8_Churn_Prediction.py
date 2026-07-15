"""Churn Prediction — model comparison, ROC curves, at-risk customer list."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, risk_box, section_divider  # noqa: E402

st.set_page_config(page_title="Churn Prediction", page_icon="⚠️", layout="wide")
inject_custom_css()
st.title("⚠️ Churn Prediction")

result = get_pipeline_result()
cr = result.churn_result
best_eval = cr.evaluations[cr.best_model_name]

st.markdown(
    "**Business problem:** Which active customers are likely to churn, so Customer Success can "
    "intervene before revenue is lost — not after?"
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Best Model", cr.best_model_name)
c2.metric("ROC AUC", f"{best_eval.roc_auc:.3f}")
c3.metric("Recall (at optimal threshold)", f"{best_eval.recall:.0%}")
c4.metric("Decision Threshold", f"{cr.optimal_threshold:.2f}")

section_divider()

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Model Comparison")
    comp_df = pd.DataFrame([ev.as_dict() for ev in cr.evaluations.values()])
    fig = go.Figure()
    for metric in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
        fig.add_trace(go.Bar(name=metric.upper(), x=comp_df["name"], y=comp_df[metric]))
    fig.update_layout(barmode="group", height=380, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    st.subheader("ROC Curves")
    fig2 = go.Figure()
    for name, ev in cr.evaluations.items():
        fig2.add_trace(go.Scatter(x=ev.fpr, y=ev.tpr, name=f"{name} (AUC={ev.roc_auc:.3f})", mode="lines"))
    fig2.add_trace(go.Scatter(x=[0, 1], y=[0, 1], line=dict(dash="dash", color="gray"), name="Random", showlegend=True))
    fig2.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="FPR", yaxis_title="TPR")
    st.plotly_chart(fig2, use_container_width=True)

section_divider()

st.subheader(f"Top Churn Predictors ({cr.best_model_name})")
top_features = cr.feature_importance.head(10).iloc[::-1]
fig3 = px.bar(top_features, x="importance", y="feature", orientation="h", color_discrete_sequence=["coral"])
fig3.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig3, use_container_width=True)

section_divider()

st.subheader("At-Risk Customer List")
at_risk = cr.scored_customers[cr.scored_customers["is_at_risk"]].sort_values("churn_probability", ascending=False)
min_prob = st.slider("Minimum churn probability", 0.0, 1.0, float(cr.optimal_threshold), 0.05)
filtered_risk = cr.scored_customers[
    (cr.scored_customers["churn_probability"] >= min_prob) & (cr.scored_customers["is_churned"] == 0)
].sort_values("churn_probability", ascending=False)
st.dataframe(filtered_risk, use_container_width=True, height=350)

section_divider()

insight_box(
    f"{cr.best_model_name} was selected by ROC AUC ({best_eval.roc_auc:.3f}) and uses class-balanced "
    f"sample weighting plus an F1-optimized threshold ({cr.optimal_threshold:.2f}, not a naive 0.5) — "
    "this recovers real recall on the imbalanced ~13% churn base rate instead of silently predicting 'no churn' for everyone."
)
recommendation_box(
    f"{len(at_risk):,} active customers (${at_risk['mrr'].sum():,.0f} MRR) are flagged at/above the "
    "model's threshold. Export this list below and route it to Customer Success, prioritized by churn_probability."
)
if best_eval.precision < 0.4:
    risk_box(
        f"Precision is {best_eval.precision:.0%} at this threshold — expect a meaningful false-positive rate "
        "in the at-risk list. Pair model output with human judgment for the highest-stakes accounts rather than fully automating outreach."
    )

st.download_button(
    "⬇️ Download at-risk customer list (CSV)",
    data=filtered_risk.to_csv(index=False).encode("utf-8"),
    file_name="at_risk_customers.csv",
    mime="text/csv",
)
