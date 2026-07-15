"""Tests for the synthetic data generator."""

from __future__ import annotations

import pandas as pd

from finance_analytics.config.settings import DataGenConfig
from finance_analytics.data_layer.generator import SyntheticFinanceDataGenerator


def test_generates_requested_customer_count(customers):
    assert len(customers) == 300


def test_customer_ids_are_unique(customers):
    assert customers["customer_id"].is_unique


def test_mrr_matches_plan_pricing(customers):
    expected = {"Basic": 49, "Professional": 149, "Business": 399, "Enterprise": 999}
    for plan, mrr in zip(customers["plan"], customers["mrr"], strict=True):
        assert mrr == expected[plan]


def test_transactions_reference_valid_customers(customers, transactions):
    assert set(transactions["customer_id"]).issubset(set(customers["customer_id"]))


def test_transaction_amounts_are_positive(transactions):
    assert (transactions["amount"] > 0).all()


def test_churned_customers_have_churn_date(customers):
    churned = customers[customers["is_churned"] == 1]
    assert churned["churn_date"].notna().all()


def test_active_customers_have_no_churn_date(customers):
    active = customers[customers["is_churned"] == 0]
    assert active["churn_date"].isna().all()


def test_monthly_revenue_is_chronological(monthly_revenue):
    assert monthly_revenue["year_month"].is_monotonic_increasing


def test_generator_is_deterministic_given_same_seed():
    config = DataGenConfig(n_customers=50, random_seed=123)
    ds1 = SyntheticFinanceDataGenerator(config).generate()
    ds2 = SyntheticFinanceDataGenerator(config).generate()
    pd.testing.assert_frame_equal(ds1.customers, ds2.customers)


def test_different_seeds_produce_different_data():
    ds1 = SyntheticFinanceDataGenerator(DataGenConfig(n_customers=50, random_seed=1)).generate()
    ds2 = SyntheticFinanceDataGenerator(DataGenConfig(n_customers=50, random_seed=2)).generate()
    assert not ds1.customers["segment"].equals(ds2.customers["segment"])
