"""Revenue Forecasting — SARIMA 12-month forecast with confidence intervals."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.data_loader import get_pipeline_result  # noqa: E402
from utils.styling import inject_custom_css, insight_box, recommendation_box, risk_box, section_divider  # noqa: E402

st.set_page_config(page_title="Revenue Forecasting", page_icon="📈", layout="wide")
inject_custom_css()
st.title("📈 Revenue Forecasting")

result = get_pipeline_result()
fr = result.forecast_result

st.markdown(
    "**Business problem:** Finance and sales need a defensible revenue forecast for planning — "
    "not a guess, but a model validated against real held-out history."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Model", f"SARIMA{fr.model_order}")
c2.metric("Out-of-Sample MAPE", f"{fr.mape:.2f}%")
c3.metric("12-Month Forecast Total", f"${fr.forecast.sum():,.0f}")
c4.metric("Avg Monthly Forecast", f"${fr.forecast.mean():,.0f}")

section_divider()

st.subheader("Historical Revenue & Forecast")
fig = go.Figure()
fig.add_trace(go.Scatter(x=fr.history.index, y=fr.history.values, name="Historical",
                          line=dict(color="#3B82F6", width=3)))
fig.add_trace(go.Scatter(x=fr.forecast.index, y=fr.forecast.values, name="Forecast",
                          line=dict(color="#10B981", width=3, dash="dash")))
fig.add_trace(go.Scatter(
    x=list(fr.forecast.index) + list(fr.forecast.index[::-1]),
    y=list(fr.conf_int.iloc[:, 1]) + list(fr.conf_int.iloc[:, 0][::-1]),
    fill="toself", fillcolor="rgba(16,185,129,0.15)", line=dict(color="rgba(0,0,0,0)"),
    name="95% Confidence Interval",
))
fig.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Revenue ($)")
st.plotly_chart(fig, use_container_width=True)

section_divider()

horizon = st.slider("Forecast months to show in table", 1, len(fr.forecast), min(6, len(fr.forecast)))
table = fr.forecast.rename("forecast").to_frame()
table["lower_95"] = fr.conf_int.iloc[:, 0].values
table["upper_95"] = fr.conf_int.iloc[:, 1].values
st.dataframe(table.head(horizon).style.format("${:,.0f}"), use_container_width=True)

section_divider()

insight_box(
    f"The SARIMA{fr.model_order} model achieves {fr.mape:.2f}% MAPE on a genuine 6-month held-out "
    "test window (not fit on the full series and evaluated in-sample), which is a realistic accuracy "
    "estimate for planning purposes."
)
recommendation_box(
    "Use the forecast midpoint for the base-case budget, and the lower bound of the 95% interval "
    "as the conservative/downside planning scenario for cash-flow decisions."
)
if fr.mape > 15:
    risk_box("MAPE above 15% suggests meaningful forecast uncertainty — pair this model with rolling re-forecasts rather than a single annual number.")

with st.expander("Why SARIMA and not Prophet/LSTM?"):
    st.markdown(
        """
        SARIMA was selected via a lightweight AIC grid search over (p,d,q) orders after confirming
        stationarity with an Augmented Dickey-Fuller test. For a single, fairly regular monthly
        revenue series with ~5 years of history, SARIMA is transparent, fast to retrain, and doesn't
        require the volume of data that deep learning approaches (LSTM) need to avoid overfitting.
        Prophet is supported as an optional secondary cross-check (see `analytics/forecasting.py`)
        when installed, but isn't required for the primary forecast.
        """
    )
