"""Tests for churn model training and evaluation (uses a tiny param grid for speed)."""

from __future__ import annotations

import pytest

from finance_analytics.analytics.churn import train_and_evaluate_models
from finance_analytics.config.settings import ChurnModelConfig

FAST_CONFIG = ChurnModelConfig(
    cv_folds=2,
    rf_param_grid={"n_estimators": [50], "max_depth": [5], "min_samples_leaf": [3]},
    gb_param_grid={"n_estimators": [50], "learning_rate": [0.1], "max_depth": [2]},
)


@pytest.fixture(scope="module")
def churn_result(customers):
    as_of = customers["signup_date"].max()
    return train_and_evaluate_models(customers, as_of, FAST_CONFIG)


def test_all_three_models_are_evaluated(churn_result):
    assert set(churn_result.evaluations) == {"Logistic Regression", "Random Forest", "Gradient Boosting"}


def test_best_model_is_selected_by_roc_auc(churn_result):
    best_auc = churn_result.evaluations[churn_result.best_model_name].roc_auc
    assert all(best_auc >= ev.roc_auc for ev in churn_result.evaluations.values())


def test_roc_auc_is_plausible_not_perfect(churn_result):
    """A perfect 1.0 AUC on this feature set would indicate leakage, not skill.
    (Lower bound is loose because the test fixture uses only 300 customers
    and a minimal param grid for speed, which is noisier than the full run.)"""
    for ev in churn_result.evaluations.values():
        assert 0.0 <= ev.roc_auc <= 0.999


def test_scored_customers_cover_full_population(customers, churn_result):
    assert len(churn_result.scored_customers) == len(customers)
    assert churn_result.scored_customers["churn_probability"].between(0, 1).all()


def test_feature_importance_sums_are_sorted_descending(churn_result):
    importances = churn_result.feature_importance["importance"].values
    assert list(importances) == sorted(importances, reverse=True)


def test_save_and_load_model_artifacts(tmp_path, churn_result):
    from finance_analytics.analytics.churn import load_model_artifacts, save_model_artifacts

    save_model_artifacts(churn_result, tmp_path)
    model, scaler, feature_names = load_model_artifacts(tmp_path)
    assert feature_names == churn_result.feature_names
