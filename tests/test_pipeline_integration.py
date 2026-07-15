"""End-to-end integration test for the full pipeline (small dataset, fast settings)."""

from __future__ import annotations

from finance_analytics.config.settings import AppConfig, ChurnModelConfig, DataGenConfig, PathsConfig
from finance_analytics.pipeline import run_full_pipeline

FAST_CHURN_CONFIG = ChurnModelConfig(
    cv_folds=2,
    rf_param_grid={"n_estimators": [50], "max_depth": [5], "min_samples_leaf": [3]},
    gb_param_grid={"n_estimators": [50], "learning_rate": [0.1], "max_depth": [2]},
)


def test_full_pipeline_runs_end_to_end(tmp_path):
    paths = PathsConfig(
        root=tmp_path,
        raw_dir=tmp_path / "data" / "raw",
        processed_dir=tmp_path / "data" / "processed",
        outputs_dir=tmp_path / "data" / "outputs",
        figures_dir=tmp_path / "data" / "outputs" / "figures",
        models_dir=tmp_path / "data" / "outputs" / "models",
        reports_dir=tmp_path / "data" / "outputs" / "reports",
        logs_dir=tmp_path / "logs",
    )
    config = AppConfig(
        paths=paths,
        data_gen=DataGenConfig(n_customers=200, start_date="2022-01-01", end_date="2024-12-31", random_seed=99),
        churn=FAST_CHURN_CONFIG,
    )

    result = run_full_pipeline(config=config, force_regenerate=True, save_artifacts=True, generate_figures=False)

    assert len(result.customers) == 200
    assert result.forecast_result.forecast.sum() > 0
    assert result.churn_result.best_model_name in {"Logistic Regression", "Random Forest", "Gradient Boosting"}
    assert (paths.reports_dir / "kpi_summary.txt").exists()
    assert (paths.models_dir / "churn_model.joblib").exists()
