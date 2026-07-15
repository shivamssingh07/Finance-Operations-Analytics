"""
Cached data access layer for the Streamlit app.

The full pipeline (grid-searched churn models, forecasting, cohort/RFM/CLV/
profitability, clustering) is expensive to recompute on every widget
interaction, so it runs once per server process via `st.cache_resource` and
every page reads from the same in-memory `PipelineResult`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Make the sibling `finance_analytics` package importable when Streamlit
# runs this app from the project root or from within streamlit_app/.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from finance_analytics.config.settings import ChurnModelConfig, load_config  # noqa: E402
from finance_analytics.pipeline import PipelineResult, run_full_pipeline  # noqa: E402

# A lighter churn-tuning grid keeps the *first* Streamlit load to well under a
# minute while still doing genuine cross-validated hyperparameter search.
# The full grid (used by `python main.py` / the notebook-equivalent CLI run)
# is more exhaustive; this is a deliberate interactive-demo trade-off, not a
# quality shortcut in the underlying methodology.
APP_CHURN_CONFIG = ChurnModelConfig(
    cv_folds=3,
    rf_param_grid={"n_estimators": [200], "max_depth": [6, 10], "min_samples_leaf": [3]},
    gb_param_grid={"n_estimators": [150], "learning_rate": [0.05, 0.1], "max_depth": [3]},
)


@st.cache_resource(show_spinner="Running the full analytics pipeline (first load only)...")
def get_pipeline_result() -> PipelineResult:
    """Run (or reuse) the full analytics pipeline for this server session."""
    config = load_config()
    config = type(config)(
        paths=config.paths,
        data_gen=config.data_gen,
        churn=APP_CHURN_CONFIG,
        forecast=config.forecast,
        rfm=config.rfm,
        business=config.business,
        log_level=config.log_level,
    )
    return run_full_pipeline(config=config, force_regenerate=False, save_artifacts=True, generate_figures=False)


def apply_customer_filters(
    customers: pd.DataFrame,
    segments: list[str] | None = None,
    plans: list[str] | None = None,
    countries: list[str] | None = None,
) -> pd.DataFrame:
    """Apply the sidebar's segment/plan/country filters to a customer-level frame."""
    df = customers
    if segments:
        df = df[df["segment"].isin(segments)]
    if plans:
        df = df[df["plan"].isin(plans)]
    if countries:
        df = df[df["country"].isin(countries)]
    return df


def render_sidebar_filters(customers: pd.DataFrame) -> dict:
    """Render the shared sidebar filter widgets and return the selected values."""
    st.sidebar.header("Filters")
    segments = st.sidebar.multiselect(
        "Segment", sorted(customers["segment"].unique()), default=None, key="filter_segment"
    )
    plans = st.sidebar.multiselect("Plan", sorted(customers["plan"].unique()), default=None, key="filter_plan")
    countries = st.sidebar.multiselect(
        "Country", sorted(customers["country"].unique()), default=None, key="filter_country"
    )
    st.sidebar.caption(f"{len(customers):,} customers loaded in total")
    return {"segments": segments, "plans": plans, "countries": countries}
