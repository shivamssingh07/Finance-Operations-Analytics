#!/usr/bin/env python3
"""
CLI entry point for the finance_analytics pipeline.

Usage
-----
    python main.py                      # run with existing/generated data
    python main.py --regenerate-data    # force fresh synthetic data
    python main.py --no-figures         # skip PNG generation (faster)
    python main.py --config config.yaml # use a custom config file
"""

from __future__ import annotations

import argparse
import sys

from finance_analytics.config.settings import load_config
from finance_analytics.pipeline import run_full_pipeline
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the finance_analytics pipeline end to end.")
    parser.add_argument("--config", type=str, default=None, help="Path to a config.yaml override file")
    parser.add_argument("--regenerate-data", action="store_true", help="Force regeneration of synthetic data")
    parser.add_argument("--no-figures", action="store_true", help="Skip figure generation for a faster run")
    parser.add_argument("--no-save", action="store_true", help="Do not persist model/report artifacts to disk")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(args.config)
        result = run_full_pipeline(
            config=config,
            force_regenerate=args.regenerate_data,
            save_artifacts=not args.no_save,
            generate_figures=not args.no_figures,
        )
        print("\nPipeline finished successfully.")
        print(f"Best churn model : {result.churn_result.best_model_name}")
        print(f"Churn ROC AUC    : {result.churn_result.evaluations[result.churn_result.best_model_name].roc_auc:.4f}")
        print(f"Forecast MAPE    : {result.forecast_result.mape:.2f}%")
        print(f"12mo forecast    : ${result.forecast_result.forecast.sum():,.0f}")
        print(f"Reports saved to : {config.paths.reports_dir}")
        print(f"Figures saved to : {config.paths.figures_dir}")
        return 0
    except Exception:  # noqa: BLE001 - top-level CLI boundary; log full traceback then exit non-zero
        logger.exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
