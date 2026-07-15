"""Profitability analysis and unsupervised customer segmentation (K-Means)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from finance_analytics.config.settings import BusinessConfig
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

CLUSTER_FEATURES = ["mrr", "clv", "usage_score", "nps_score", "lifetime_months", "transaction_count"]


def segment_profitability(customers: pd.DataFrame, config: BusinessConfig | None = None) -> pd.DataFrame:
    """
    Estimate gross profit by customer segment using segment-level gross
    margin assumptions (see BusinessConfig.gross_margin_by_segment).
    """
    config = config or BusinessConfig()
    grouped = customers.groupby("segment").agg(
        Customers=("customer_id", "count"),
        Total_Revenue=("total_revenue", "sum"),
        Avg_Revenue_Per_Customer=("total_revenue", "mean"),
    ).round(2)

    grouped["Gross_Margin_Pct"] = grouped.index.map(config.gross_margin_by_segment).fillna(0.65)
    grouped["Gross_Profit"] = (grouped["Total_Revenue"] * grouped["Gross_Margin_Pct"]).round(2)
    return grouped.sort_values("Gross_Profit", ascending=False)


def geographic_analysis(customers: pd.DataFrame) -> pd.DataFrame:
    """Revenue and customer counts by country."""
    return (
        customers.groupby("country")
        .agg(Customers=("customer_id", "count"), Total_Revenue=("total_revenue", "sum"))
        .round(2)
        .sort_values("Total_Revenue", ascending=False)
    )


def find_optimal_k(X_scaled: np.ndarray, k_range: range = range(2, 8)) -> int:
    """Pick the k with the best silhouette score over a small candidate range."""
    best_k, best_score = k_range.start, -1.0
    for k in k_range:
        labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(X_scaled)
        score = silhouette_score(X_scaled, labels)
        if score > best_score:
            best_k, best_score = k, score
    logger.info("Optimal K-Means cluster count: %d (silhouette=%.3f)", best_k, best_score)
    return best_k


def cluster_customers(customers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """
    Run K-Means on behavioral/value features to discover natural customer
    groups. Returns (customers_with_cluster_label, cluster_summary, optimal_k).
    """
    df = customers.copy()
    X = df[CLUSTER_FEATURES].fillna(df[CLUSTER_FEATURES].median())
    X_scaled = StandardScaler().fit_transform(X)

    optimal_k = find_optimal_k(X_scaled)
    kmeans = KMeans(n_clusters=optimal_k, random_state=42, n_init=10)
    df["cluster"] = kmeans.fit_predict(X_scaled)

    summary = df.groupby("cluster").agg(
        Customers=("customer_id", "count"),
        Total_MRR=("mrr", "sum"),
        Avg_CLV=("clv", "mean"),
        Avg_Usage=("usage_score", "mean"),
        Churn_Rate=("is_churned", "mean"),
    ).round(2)
    summary["Churn_Rate"] = (summary["Churn_Rate"] * 100).round(1)

    return df, summary, optimal_k
