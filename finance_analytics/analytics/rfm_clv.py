"""RFM segmentation summary and Customer Lifetime Value analysis."""

from __future__ import annotations

import pandas as pd

from finance_analytics.config.settings import RFMConfig
from finance_analytics.processing.features import compute_rfm_scores
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)


def run_rfm_segmentation(customers: pd.DataFrame, config: RFMConfig | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Return (per-customer RFM table, segment-level summary table).
    """
    config = config or RFMConfig()
    rfm = compute_rfm_scores(customers, n_bins=config.n_bins)

    summary = (
        rfm.groupby("customer_segment")
        .agg(
            Count=("customer_id", "count"),
            Avg_Recency=("recency", "mean"),
            Avg_Frequency=("frequency", "mean"),
            Avg_Monetary=("monetary", "mean"),
            Total_Value=("monetary", "sum"),
        )
        .round(1)
        .sort_values("Count", ascending=False)
    )
    logger.info("RFM segmentation produced %d segments across %d customers", len(summary), len(rfm))
    return rfm, summary


def clv_by_segment(customers: pd.DataFrame) -> pd.DataFrame:
    """Average / median CLV, and payback period proxy, grouped by segment."""
    grouped = customers.groupby("segment").agg(
        customers=("customer_id", "count"),
        avg_clv=("clv", "mean"),
        median_clv=("clv", "median"),
        avg_mrr=("mrr", "mean"),
        avg_lifetime_months=("lifetime_months", "mean"),
        churn_rate=("is_churned", "mean"),
    ).round(2)
    grouped["churn_rate"] = (grouped["churn_rate"] * 100).round(1)
    return grouped.sort_values("avg_clv", ascending=False)


def clv_by_plan(customers: pd.DataFrame) -> pd.DataFrame:
    """Average CLV grouped by subscription plan."""
    return (
        customers.groupby("plan")
        .agg(Avg_CLV=("clv", "mean"), Customers=("customer_id", "count"), Avg_MRR=("mrr", "mean"))
        .round(2)
        .sort_values("Avg_CLV", ascending=False)
    )


def estimate_clv_to_cac(customers: pd.DataFrame, estimated_cac: float) -> dict:
    """Return an overall CLV:CAC ratio and average payback period in months."""
    avg_clv = customers["clv"].mean()
    avg_mrr = customers["mrr"].mean()
    payback_months = estimated_cac / avg_mrr if avg_mrr else float("nan")
    return {
        "avg_clv": round(avg_clv, 2),
        "estimated_cac": estimated_cac,
        "clv_to_cac_ratio": round(avg_clv / estimated_cac, 2) if estimated_cac else float("nan"),
        "payback_period_months": round(payback_months, 1),
    }
