"""
End-to-end pipeline orchestrator.

Wires together data loading/generation -> cleaning -> feature engineering ->
every analytics module -> KPI computation -> visualization -> persisted
artifacts. This is the single entry point used by both `main.py` (CLI) and
the Streamlit app (imported directly, no subprocess).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from finance_analytics.analytics.churn import save_model_artifacts, train_and_evaluate_models
from finance_analytics.analytics.cohort import (
    average_retention_curve,
    build_retention_matrix,
    revenue_by_cohort,
)
from finance_analytics.analytics.forecasting import forecast_revenue
from finance_analytics.analytics.profitability import (
    cluster_customers,
    geographic_analysis,
    segment_profitability,
)
from finance_analytics.analytics.rfm_clv import (
    clv_by_plan,
    clv_by_segment,
    estimate_clv_to_cac,
    run_rfm_segmentation,
)
from finance_analytics.config.settings import AppConfig, load_config
from finance_analytics.data_layer.generator import SyntheticFinanceDataGenerator
from finance_analytics.data_layer.loader import load_all
from finance_analytics.processing.cleaning import clean_customers, clean_transactions
from finance_analytics.reporting import visualizations as viz
from finance_analytics.reporting.kpi import compute_executive_kpis, render_kpi_summary_text, save_kpi_summary
from finance_analytics.utils.exceptions import DataNotFoundError
from finance_analytics.utils.logger import configure_logging, get_logger

logger = get_logger(__name__)


@dataclass
class PipelineResult:
    """All artifacts produced by a full pipeline run, kept in memory for reuse
    (e.g. by the Streamlit app) without re-reading from disk."""

    customers: pd.DataFrame
    transactions: pd.DataFrame
    monthly_revenue: pd.DataFrame
    forecast_result: object
    churn_result: object
    retention_matrix: pd.DataFrame
    revenue_cohorts: pd.DataFrame
    rfm_table: pd.DataFrame
    rfm_summary: pd.DataFrame
    clv_segment: pd.DataFrame
    clv_plan: pd.DataFrame
    clv_cac: dict
    profitability: pd.DataFrame
    geography: pd.DataFrame
    clustered_customers: pd.DataFrame
    cluster_summary: pd.DataFrame
    optimal_k: int
    kpis: object


def load_or_generate_data(config: AppConfig, force_regenerate: bool = False) -> dict[str, pd.DataFrame]:
    """Load existing CSVs from data/raw, or generate synthetic data if absent."""
    if not force_regenerate:
        try:
            return load_all(config.paths.raw_dir)
        except DataNotFoundError:
            logger.warning("Raw data not found in %s; generating synthetic dataset instead", config.paths.raw_dir)

    generator = SyntheticFinanceDataGenerator(config.data_gen)
    dataset = generator.generate()
    config.paths.raw_dir.mkdir(parents=True, exist_ok=True)
    dataset.customers.to_csv(config.paths.raw_dir / "financial_customers.csv", index=False)
    dataset.transactions.to_csv(config.paths.raw_dir / "financial_transactions.csv", index=False)
    dataset.monthly_revenue.to_csv(config.paths.raw_dir / "monthly_revenue.csv", index=False)
    return {
        "customers": dataset.customers,
        "transactions": dataset.transactions,
        "monthly_revenue": dataset.monthly_revenue,
    }


def run_full_pipeline(
    config: AppConfig | None = None,
    force_regenerate: bool = False,
    save_artifacts: bool = True,
    generate_figures: bool = True,
) -> PipelineResult:
    """Run the complete analytics pipeline end to end and return every result."""
    config = config or load_config()
    config.paths.ensure_exist()
    configure_logging(config.log_level, config.paths.logs_dir)
    logger.info("=" * 70)
    logger.info("STARTING FINANCE ANALYTICS PIPELINE")
    logger.info("=" * 70)

    raw = load_or_generate_data(config, force_regenerate=force_regenerate)
    customers, txn_report = clean_customers(raw["customers"])
    transactions, cust_report = clean_transactions(raw["transactions"])
    monthly_revenue = raw["monthly_revenue"]

    as_of = transactions["transaction_date"].max()

    # --- Forecasting ---------------------------------------------------
    logger.info("Step: revenue forecasting")
    forecast_result = forecast_revenue(monthly_revenue, config.forecast)

    # --- Churn modeling --------------------------------------------------
    logger.info("Step: churn modeling")
    churn_result = train_and_evaluate_models(customers, as_of, config.churn)
    if save_artifacts:
        save_model_artifacts(churn_result, config.paths.models_dir)

    at_risk = churn_result.scored_customers[churn_result.scored_customers["is_at_risk"]]

    # --- Cohort / retention ------------------------------------------------
    logger.info("Step: cohort & retention analysis")
    retention_matrix = build_retention_matrix(customers, transactions)
    retention_curve = average_retention_curve(retention_matrix)
    revenue_cohorts = revenue_by_cohort(customers)

    # --- RFM / CLV -----------------------------------------------------
    logger.info("Step: RFM segmentation & CLV analysis")
    rfm_table, rfm_summary = run_rfm_segmentation(customers, config.rfm)
    clv_segment = clv_by_segment(customers)
    clv_plan = clv_by_plan(customers)
    clv_cac = estimate_clv_to_cac(customers, config.business.estimated_cac)

    # --- Profitability & clustering -------------------------------------
    logger.info("Step: profitability analysis & customer clustering")
    profitability = segment_profitability(customers, config.business)
    geography = geographic_analysis(customers)
    clustered_customers, cluster_summary, optimal_k = cluster_customers(customers)

    # --- KPIs -------------------------------------------------------------
    logger.info("Step: computing executive KPIs")
    kpis = compute_executive_kpis(
        customers=customers,
        monthly_revenue=monthly_revenue,
        forecast_sum=float(forecast_result.forecast.sum()),
        forecast_mean=float(forecast_result.forecast.mean()),
        forecast_mape=forecast_result.mape,
        at_risk_customers_df=at_risk,
        estimated_cac=config.business.estimated_cac,
    )
    if save_artifacts:
        save_kpi_summary(kpis, config.paths.reports_dir / "kpi_summary.txt")
        at_risk.to_csv(config.paths.reports_dir / "at_risk_customers.csv", index=False)
        rfm_table.to_csv(config.paths.reports_dir / "rfm_segmentation.csv", index=False)

    # --- Figures ------------------------------------------------------
    if generate_figures:
        logger.info("Step: generating figures")
        fig_dir = config.paths.figures_dir
        viz.plot_revenue_forecast(forecast_result.history, forecast_result.forecast, forecast_result.conf_int, fig_dir / "01_revenue_forecast.png")
        viz.plot_churn_model_comparison(churn_result.evaluations, fig_dir / "02_churn_model_comparison.png")
        viz.plot_roc_curves(churn_result.evaluations, fig_dir / "03_roc_curves.png")
        viz.plot_feature_importance(churn_result.feature_importance, fig_dir / "04_churn_feature_importance.png")
        best_eval = churn_result.evaluations[churn_result.best_model_name]
        viz.plot_confusion_matrix(best_eval.confusion, churn_result.best_model_name, fig_dir / "05_confusion_matrix.png")
        viz.plot_cohort_retention_heatmap(retention_matrix, fig_dir / "06_cohort_retention_heatmap.png")
        viz.plot_rfm_segments(rfm_summary, fig_dir / "07_rfm_segments.png")
        viz.plot_clv_distribution(customers, fig_dir / "08_clv_distribution.png")
        viz.plot_profitability_dashboard(profitability, fig_dir / "09_profitability_dashboard.png")

        risk_dist = churn_result.scored_customers.loc[
            churn_result.scored_customers["is_churned"] == 0, "risk_category"
        ].value_counts()
        kpi_text = render_kpi_summary_text(kpis)
        viz.plot_executive_dashboard(
            ts_history=forecast_result.history, forecast=forecast_result.forecast, conf_int=forecast_result.conf_int,
            kpi_text=kpi_text, risk_dist=risk_dist, retention_curve=retention_curve,
            profitability=profitability, rfm_counts=rfm_summary["Count"], plan_clv=clv_plan,
            churn_probs=churn_result.scored_customers.loc[churn_result.scored_customers["is_churned"] == 0, "churn_probability"],
            geo_top=geography.nlargest(5, "Total_Revenue"), cluster_summary=cluster_summary,
            feature_importance=churn_result.feature_importance,
            out_path=fig_dir / "10_executive_dashboard.png",
        )

    logger.info("=" * 70)
    logger.info("PIPELINE COMPLETE")
    logger.info("=" * 70)

    return PipelineResult(
        customers=customers, transactions=transactions, monthly_revenue=monthly_revenue,
        forecast_result=forecast_result, churn_result=churn_result,
        retention_matrix=retention_matrix, revenue_cohorts=revenue_cohorts,
        rfm_table=rfm_table, rfm_summary=rfm_summary,
        clv_segment=clv_segment, clv_plan=clv_plan, clv_cac=clv_cac,
        profitability=profitability, geography=geography,
        clustered_customers=clustered_customers, cluster_summary=cluster_summary, optimal_k=optimal_k,
        kpis=kpis,
    )
