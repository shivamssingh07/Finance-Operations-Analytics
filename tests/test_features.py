"""Tests for feature engineering: churn features and RFM scoring."""

from __future__ import annotations

from finance_analytics.processing.features import (
    build_churn_feature_matrix,
    compute_rfm_scores,
)


def test_churn_feature_matrix_excludes_leaky_columns(customers):
    as_of = customers["signup_date"].max()
    X, y = build_churn_feature_matrix(customers, as_of)
    leaky_columns = {"recency_days", "transaction_count", "avg_transaction_value", "churn_date"}
    assert leaky_columns.isdisjoint(set(X.columns))


def test_churn_feature_matrix_shapes_match(customers):
    as_of = customers["signup_date"].max()
    X, y = build_churn_feature_matrix(customers, as_of)
    assert len(X) == len(y) == len(customers)


def test_churn_feature_matrix_has_no_nulls(customers):
    as_of = customers["signup_date"].max()
    X, _ = build_churn_feature_matrix(customers, as_of)
    assert not X.isna().any().any()


def test_rfm_scores_are_within_expected_range(customers):
    rfm = compute_rfm_scores(customers, n_bins=5)
    for col in ["r_score", "f_score", "m_score"]:
        assert rfm[col].between(1, 5).all()


def test_rfm_produces_a_segment_label_for_every_customer(customers):
    rfm = compute_rfm_scores(customers, n_bins=5)
    assert rfm["customer_segment"].notna().all()
    assert len(rfm) == len(customers)
