"""Tests for revenue forecasting."""

from __future__ import annotations

import pandas as pd
import pytest

from finance_analytics.analytics.forecasting import check_stationarity, forecast_revenue
from finance_analytics.config.settings import ForecastConfig
from finance_analytics.utils.exceptions import InsufficientDataError


def test_forecast_returns_requested_horizon(monthly_revenue):
    result = forecast_revenue(monthly_revenue, ForecastConfig(horizon_months=6))
    assert len(result.forecast) == 6


def test_forecast_confidence_interval_brackets_forecast(monthly_revenue):
    result = forecast_revenue(monthly_revenue, ForecastConfig(horizon_months=6))
    lower, upper = result.conf_int.iloc[:, 0], result.conf_int.iloc[:, 1]
    assert (lower <= result.forecast.values).all()
    assert (upper >= result.forecast.values).all()


def test_forecast_mape_is_a_reasonable_percentage(monthly_revenue):
    result = forecast_revenue(monthly_revenue, ForecastConfig(horizon_months=6))
    assert 0 <= result.mape < 100


def test_forecast_raises_on_insufficient_history():
    short_series = pd.DataFrame({
        "year_month": pd.date_range("2024-01-01", periods=5, freq="MS"),
        "total_revenue": [100, 110, 120, 115, 130],
    })
    with pytest.raises(InsufficientDataError):
        forecast_revenue(short_series)


def test_stationarity_check_returns_expected_keys(monthly_revenue):
    result = check_stationarity(monthly_revenue["total_revenue"])
    assert {"adf_statistic", "p_value", "is_stationary"} <= result.keys()
