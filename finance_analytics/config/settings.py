"""
Central configuration for the finance_analytics package.

All paths, model hyperparameters, and business constants live here so that
no other module contains a hardcoded "magic" path or number. Values can be
overridden via environment variables (see `from_env`) or by editing
`config.yaml` at the project root, which is loaded automatically if present.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"


@dataclass(frozen=True)
class PathsConfig:
    """Filesystem locations used throughout the pipeline."""

    root: Path = PROJECT_ROOT
    raw_dir: Path = PROJECT_ROOT / "data" / "raw"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"
    outputs_dir: Path = PROJECT_ROOT / "data" / "outputs"
    figures_dir: Path = PROJECT_ROOT / "data" / "outputs" / "figures"
    models_dir: Path = PROJECT_ROOT / "data" / "outputs" / "models"
    reports_dir: Path = PROJECT_ROOT / "data" / "outputs" / "reports"
    logs_dir: Path = PROJECT_ROOT / "logs"

    def ensure_exist(self) -> None:
        """Create every configured directory if it does not already exist."""
        for value in self.__dict__.values():
            Path(value).mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class DataGenConfig:
    """Parameters controlling synthetic data generation."""

    n_customers: int = 5000
    start_date: str = "2020-01-01"
    end_date: str = "2024-12-31"
    random_seed: int = 42


@dataclass(frozen=True)
class ChurnModelConfig:
    """Hyperparameter search space and settings for churn classifiers."""

    test_size: float = 0.2
    random_seed: int = 42
    cv_folds: int = 5
    scoring: str = "roc_auc"
    risk_threshold: float = 0.5
    rf_param_grid: dict = field(
        default_factory=lambda: {
            "n_estimators": [200, 400],
            "max_depth": [6, 10, None],
            "min_samples_leaf": [1, 3, 5],
        }
    )
    gb_param_grid: dict = field(
        default_factory=lambda: {
            "n_estimators": [150, 300],
            "learning_rate": [0.03, 0.1],
            "max_depth": [2, 3, 4],
        }
    )


@dataclass(frozen=True)
class ForecastConfig:
    """Parameters for revenue time-series forecasting."""

    horizon_months: int = 12
    seasonal_period: int = 12
    confidence_level: float = 0.95


@dataclass(frozen=True)
class RFMConfig:
    """Bucketing configuration for RFM segmentation."""

    n_bins: int = 5


@dataclass(frozen=True)
class BusinessConfig:
    """Business assumptions used in derived financial metrics."""

    estimated_cac: float = 500.0
    gross_margin_by_segment: dict = field(
        default_factory=lambda: {
            "Enterprise": 0.78,
            "Mid-Market": 0.72,
            "Small Business": 0.65,
            "Startup": 0.60,
        }
    )


@dataclass(frozen=True)
class AppConfig:
    """Top-level configuration bundle."""

    paths: PathsConfig = field(default_factory=PathsConfig)
    data_gen: DataGenConfig = field(default_factory=DataGenConfig)
    churn: ChurnModelConfig = field(default_factory=ChurnModelConfig)
    forecast: ForecastConfig = field(default_factory=ForecastConfig)
    rfm: RFMConfig = field(default_factory=RFMConfig)
    business: BusinessConfig = field(default_factory=BusinessConfig)
    log_level: str = "INFO"


def _deep_update(base: dict, overrides: dict) -> dict:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = _deep_update(base[key], value)
        else:
            base[key] = value
    return base


def load_config(config_path: str | Path | None = None) -> AppConfig:
    """
    Build an AppConfig, optionally overridden by a YAML file and environment
    variables.

    Precedence (highest wins): environment variables > YAML file > defaults.

    Parameters
    ----------
    config_path : str | Path | None
        Path to a YAML config file. Defaults to ``config.yaml`` at the
        project root if it exists; silently skipped otherwise.
    """
    cfg = AppConfig()
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH

    if path.exists():
        with open(path, encoding="utf-8") as fh:
            overrides: dict[str, Any] = yaml.safe_load(fh) or {}
        if "data_gen" in overrides:
            cfg = AppConfig(
                paths=cfg.paths,
                data_gen=DataGenConfig(**overrides["data_gen"]),
                churn=cfg.churn,
                forecast=cfg.forecast,
                rfm=cfg.rfm,
                business=cfg.business,
                log_level=overrides.get("log_level", cfg.log_level),
            )
        if "forecast" in overrides:
            cfg = AppConfig(
                paths=cfg.paths,
                data_gen=cfg.data_gen,
                churn=cfg.churn,
                forecast=ForecastConfig(**overrides["forecast"]),
                rfm=cfg.rfm,
                business=cfg.business,
                log_level=cfg.log_level,
            )
        if "log_level" in overrides:
            cfg = AppConfig(
                paths=cfg.paths,
                data_gen=cfg.data_gen,
                churn=cfg.churn,
                forecast=cfg.forecast,
                rfm=cfg.rfm,
                business=cfg.business,
                log_level=overrides["log_level"],
            )

    env_log_level = os.getenv("FINANCE_ANALYTICS_LOG_LEVEL")
    if env_log_level:
        cfg = AppConfig(
            paths=cfg.paths,
            data_gen=cfg.data_gen,
            churn=cfg.churn,
            forecast=cfg.forecast,
            rfm=cfg.rfm,
            business=cfg.business,
            log_level=env_log_level,
        )

    cfg.paths.ensure_exist()
    return cfg
