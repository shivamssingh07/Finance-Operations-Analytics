"""Shared pytest fixtures: a small, fast synthetic dataset for tests."""

from __future__ import annotations

import pytest

from finance_analytics.config.settings import DataGenConfig
from finance_analytics.data_layer.generator import SyntheticFinanceDataGenerator


@pytest.fixture(scope="session")
def small_dataset():
    """A small (300-customer, ~2yr) synthetic dataset, generated once per test session."""
    config = DataGenConfig(n_customers=300, start_date="2022-01-01", end_date="2024-12-31", random_seed=7)
    generator = SyntheticFinanceDataGenerator(config)
    return generator.generate()


@pytest.fixture(scope="session")
def customers(small_dataset):
    return small_dataset.customers


@pytest.fixture(scope="session")
def transactions(small_dataset):
    return small_dataset.transactions


@pytest.fixture(scope="session")
def monthly_revenue(small_dataset):
    return small_dataset.monthly_revenue
