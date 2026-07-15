"""
Feature engineering shared across the churn, RFM, and profitability modules.

Kept separate from the modeling code so the same engineered features are
guaranteed identical whether they're consumed by the churn classifier, the
Streamlit filters, or an ad-hoc notebook.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

# NOTE ON LEAKAGE: recency_days, transaction_count, and avg_transaction_value
# are all *derived from the customer's full transaction history*, which by
# construction stops the moment a customer churns. Feeding those into the
# classifier lets it trivially learn "large recency_days == churned", which
# is really just re-deriving the label rather than predicting it ahead of
# time. They are deliberately excluded from CHURN_FEATURE_COLUMNS below; only
# features that are observable *before* a churn decision (plan attributes,
# usage/satisfaction signals, account firmographics) are used, which is what
# makes the resulting probabilities usable for proactive retention outreach.
CHURN_FEATURE_COLUMNS = [
    "mrr", "contract_length", "number_of_users", "support_tickets",
    "usage_score", "nps_score", "tenure_months", "tickets_per_month",
]


def add_tenure_features(customers: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """Add tenure-based features: months since signup, tickets per month."""
    df = customers.copy()
    df["tenure_months"] = ((as_of - df["signup_date"]).dt.days / 30).clip(lower=0.1)
    df["tickets_per_month"] = (df["support_tickets"] / df["tenure_months"]).round(3)
    return df


def build_churn_feature_matrix(customers: pd.DataFrame, as_of: pd.Timestamp) -> tuple[pd.DataFrame, pd.Series]:
    """
    Build the (X, y) feature matrix used by the churn classifiers.

    Only pre-outcome, leading-indicator features are included (see the
    leakage note above CHURN_FEATURE_COLUMNS). Categorical columns (segment,
    plan) are one-hot encoded inline so the same function can be reused at
    both training and inference time, guaranteeing identical preprocessing.
    """
    df = add_tenure_features(customers, as_of)
    base = df[CHURN_FEATURE_COLUMNS].copy()

    categorical = pd.get_dummies(df[["segment", "plan"]], prefix=["segment", "plan"], drop_first=True)
    X = pd.concat([base, categorical], axis=1)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median(numeric_only=True))

    y = df["is_churned"].astype(int)
    logger.info("Built churn feature matrix: X=%s, churn_rate=%.2f%%", X.shape, y.mean() * 100)
    return X, y


def compute_rfm_scores(customers: pd.DataFrame, n_bins: int = 5) -> pd.DataFrame:
    """
    Compute Recency, Frequency, Monetary scores (1-5, 5=best) and combine
    them into a labeled customer_segment.
    """
    df = customers.copy()
    rfm = df[["customer_id", "segment", "plan", "recency_days", "transaction_count", "clv"]].rename(
        columns={"recency_days": "recency", "transaction_count": "frequency", "clv": "monetary"}
    )

    # Recency: lower is better -> reverse-ranked quantiles.
    rfm["r_score"] = pd.qcut(rfm["recency"].rank(method="first"), n_bins, labels=range(n_bins, 0, -1)).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), n_bins, labels=range(1, n_bins + 1)).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), n_bins, labels=range(1, n_bins + 1)).astype(int)

    rfm["customer_segment"] = rfm.apply(_label_rfm_segment, axis=1)
    return rfm


def _label_rfm_segment(row: pd.Series) -> str:
    """Map an (r, f, m) score triple to a human-readable business segment."""
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3 and m >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New Customers"
    if r >= 3 and f >= 3:
        return "Promising"
    if r <= 2 and f >= 4 and m >= 4:
        return "At Risk (High Value)"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2 and f <= 2 and m <= 2:
        return "Hibernating"
    return "Needs Attention"
