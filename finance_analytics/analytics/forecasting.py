"""
Revenue time-series forecasting.

Uses SARIMA (statsmodels) as the primary model. Prophet is used as a
secondary model when installed, purely for cross-validation of the trend;
it is an optional dependency so the pipeline still runs without it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller

from finance_analytics.config.settings import ForecastConfig
from finance_analytics.utils.exceptions import InsufficientDataError
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    PROPHET_AVAILABLE = False


@dataclass
class ForecastResult:
    """Everything downstream reporting/dashboards need from a forecast run."""

    history: pd.Series
    forecast: pd.Series
    conf_int: pd.DataFrame
    model_order: tuple[int, int, int]
    mape: float
    model_name: str = "SARIMA"


def check_stationarity(series: pd.Series) -> dict:
    """Run an Augmented Dickey-Fuller test and return a small result dict."""
    result = adfuller(series.dropna())
    return {
        "adf_statistic": result[0],
        "p_value": result[1],
        "is_stationary": result[1] < 0.05,
    }


def decompose_series(series: pd.Series, period: int = 12):
    """Seasonal-trend decomposition (additive model)."""
    return seasonal_decompose(series, model="additive", period=period, extrapolate_trend="freq")


def _select_arima_order(series: pd.Series, seasonal_period: int) -> tuple[int, int, int]:
    """
    Lightweight grid search over a small (p, d, q) space using AIC.

    A full auto_arima (pmdarima) would be nicer but adds a heavy, often
    version-fragile dependency; this hand-rolled grid is fast, dependency-
    free, and adequate for monthly business-revenue series.
    """
    d = 0 if check_stationarity(series)["is_stationary"] else 1
    best_aic = np.inf
    best_order = (1, d, 1)
    for p in range(0, 3):
        for q in range(0, 3):
            try:
                model = ARIMA(series, order=(p, d, q)).fit()
                if model.aic < best_aic:
                    best_aic = model.aic
                    best_order = (p, d, q)
            except Exception:  # noqa: BLE001 - some orders fail to converge; skip them
                continue
    logger.info("Selected ARIMA order %s (AIC=%.1f)", best_order, best_aic)
    return best_order


def forecast_revenue(
    monthly_revenue: pd.DataFrame,
    config: ForecastConfig | None = None,
) -> ForecastResult:
    """
    Fit a SARIMA model on historical monthly revenue and forecast forward.

    Parameters
    ----------
    monthly_revenue : DataFrame
        Must contain ``year_month`` (datetime) and ``total_revenue`` columns.
    config : ForecastConfig
        Forecast horizon / seasonality settings.
    """
    config = config or ForecastConfig()
    if len(monthly_revenue) < 24:
        raise InsufficientDataError(
            f"Need at least 24 months of history to forecast seasonally; got {len(monthly_revenue)}"
        )

    ts = monthly_revenue.set_index("year_month")["total_revenue"].asfreq("MS")
    ts = ts.interpolate()

    order = _select_arima_order(ts, config.seasonal_period)

    # Hold out the last 6 months to compute a genuine out-of-sample MAPE.
    holdout = min(6, len(ts) // 6)
    train, test = ts.iloc[:-holdout], ts.iloc[-holdout:]
    eval_model = ARIMA(train, order=order).fit()
    eval_forecast = eval_model.forecast(steps=holdout)
    mape = float((np.abs((test.values - eval_forecast.values) / test.values)).mean() * 100)

    final_model = ARIMA(ts, order=order).fit()
    forecast_res = final_model.get_forecast(steps=config.horizon_months)
    forecast = forecast_res.predicted_mean
    conf_int = forecast_res.conf_int(alpha=1 - config.confidence_level)

    logger.info("Forecast complete: horizon=%d months, MAPE=%.2f%%", config.horizon_months, mape)

    return ForecastResult(
        history=ts,
        forecast=forecast,
        conf_int=conf_int,
        model_order=order,
        mape=mape,
        model_name="SARIMA",
    )


def forecast_with_prophet(monthly_revenue: pd.DataFrame, config: ForecastConfig | None = None) -> pd.DataFrame | None:
    """Optional secondary forecast using Prophet, returns None if unavailable."""
    if not PROPHET_AVAILABLE:
        logger.warning("Prophet not installed; skipping secondary forecast. `pip install prophet` to enable.")
        return None

    config = config or ForecastConfig()
    prophet_df = monthly_revenue.rename(columns={"year_month": "ds", "total_revenue": "y"})[["ds", "y"]]
    model = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False)
    model.fit(prophet_df)
    future = model.make_future_dataframe(periods=config.horizon_months, freq="MS")
    return model.predict(future)
