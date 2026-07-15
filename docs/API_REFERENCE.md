# API / Module Reference

Auto-extracted from live docstrings and signatures (see
`docs/generate_api_reference.py` for the extraction script — re-run it any
time the code changes so this file never silently drifts out of date).

## `finance_analytics.config`

| | Signature | Description |
|---|---|---|
| class | `AppConfig(paths, data_gen, churn, forecast, rfm, business, log_level='INFO')` | Top-level configuration bundle |
| function | `load_config(config_path=None) -> AppConfig` | Build an AppConfig from defaults ← YAML ← env vars |

## `finance_analytics.data_layer`

| | Signature | Description |
|---|---|---|
| class | `SyntheticFinanceDataGenerator(config=None)` | Deterministic synthetic SaaS dataset generator |
| class | `GeneratedDataset(customers, transactions, monthly_revenue)` | Container for the three generated tables |
| function | `load_all(raw_dir) -> dict[str, DataFrame]` | Load customers/transactions/monthly_revenue in one call |
| function | `load_customers(raw_dir) -> DataFrame` | Load and type the customer CSV |
| function | `load_transactions(raw_dir) -> DataFrame` | Load and type the transactions CSV |
| function | `load_monthly_revenue(raw_dir) -> DataFrame` | Load and type the monthly revenue CSV |

## `finance_analytics.processing`

| | Signature | Description |
|---|---|---|
| function | `clean_customers(customers) -> (DataFrame, CleaningReport)` | Validate + clean the customer table |
| function | `clean_transactions(transactions) -> (DataFrame, CleaningReport)` | Validate + clean the transactions table |
| class | `CleaningReport(table_name, rows_in, rows_out, ...)` | What a cleaning pass found and changed |
| function | `build_churn_feature_matrix(customers, as_of) -> (DataFrame, Series)` | Leakage-free churn model feature matrix |
| function | `compute_rfm_scores(customers, n_bins=5) -> DataFrame` | R/F/M quantile scores + segment label |
| function | `add_tenure_features(customers, as_of) -> DataFrame` | Tenure months + tickets-per-month features |

## `finance_analytics.analytics`

| | Signature | Description |
|---|---|---|
| function | `forecast_revenue(monthly_revenue, config=None) -> ForecastResult` | SARIMA forecast with real holdout MAPE |
| class | `ForecastResult(history, forecast, conf_int, model_order, mape, model_name)` | Forecast output bundle |
| function | `check_stationarity(series) -> dict` | ADF stationarity test |
| function | `decompose_series(series, period=12)` | Additive seasonal-trend decomposition |
| function | `train_and_evaluate_models(customers, as_of, config=None) -> ChurnModelingResult` | Train + tune + compare 3 churn classifiers |
| class | `ChurnModelingResult(best_model_name, best_estimator, ..., optimal_threshold)` | Full churn modeling output |
| function | `save_model_artifacts(result, models_dir)` | Persist model/scaler/metrics to disk |
| function | `load_model_artifacts(models_dir) -> (model, scaler, feature_names)` | Reload a saved churn model |
| function | `build_retention_matrix(customers, transactions) -> DataFrame` | Cohort × months-since-signup retention % |
| function | `average_retention_curve(retention_matrix, max_periods=13) -> Series` | Averaged retention curve across cohorts |
| function | `revenue_by_cohort(customers) -> DataFrame` | Revenue and churn rate per signup cohort |
| function | `run_rfm_segmentation(customers, config=None) -> (DataFrame, DataFrame)` | Per-customer + segment-level RFM |
| function | `clv_by_segment(customers) -> DataFrame` | CLV stats grouped by segment |
| function | `clv_by_plan(customers) -> DataFrame` | CLV stats grouped by plan |
| function | `estimate_clv_to_cac(customers, estimated_cac) -> dict` | Overall CLV:CAC ratio + payback period |
| function | `segment_profitability(customers, config=None) -> DataFrame` | Estimated gross profit by segment |
| function | `geographic_analysis(customers) -> DataFrame` | Revenue/customers by country |
| function | `cluster_customers(customers) -> (DataFrame, DataFrame, int)` | Silhouette-optimized K-Means clustering |

## `finance_analytics.reporting`

| | Signature | Description |
|---|---|---|
| class | `ExecutiveKPIs(...)` | Every headline KPI, one dataclass |
| function | `compute_executive_kpis(...) -> ExecutiveKPIs` | The single source of truth for all KPI numbers |
| function | `render_kpi_summary_text(kpis) -> str` | Fixed-width text KPI report |
| function | `save_kpi_summary(kpis, output_path)` | Write the KPI report to disk |
| module | `visualizations` | One function per chart (10 chart builders + the executive dashboard) |

## `finance_analytics.pipeline`

| | Signature | Description |
|---|---|---|
| function | `run_full_pipeline(config=None, force_regenerate=False, save_artifacts=True, generate_figures=True) -> PipelineResult` | Runs every stage in order; the single entry point used by the CLI and the Streamlit app |
| class | `PipelineResult` | Every intermediate + final artifact from a full run, held in memory |

## Full docstrings

Every function/class above has a complete docstring in the source —
`help(finance_analytics.analytics.forecast_revenue)` from a Python shell
(or your IDE's hover/quick-doc) shows the full parameter and return
documentation. This reference is a map, not a replacement for the
docstrings themselves.
