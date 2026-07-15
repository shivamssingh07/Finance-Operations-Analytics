# Technical Documentation

## Architecture overview

```
Data Layer (generate/load) → Processing (clean/validate/engineer features)
    → Analytics (forecast, churn, cohort, RFM/CLV, profitability, clustering)
    → Reporting (KPIs, visualizations) → Pipeline orchestrator
    → Consumers: CLI (main.py) | Streamlit app | SQL layer (parallel, same source data)
```

Every stage is a pure function or small class operating on pandas
DataFrames in, DataFrames/dataclasses out — no stage reaches into another
stage's internals, which is what makes the pipeline independently testable
(see `tests/`, 47 tests) and safe to reorder or swap (e.g. plugging in a
real database instead of CSVs only touches `data_layer/loader.py`).

## Module reference

### `finance_analytics.config`
`AppConfig` is a frozen dataclass tree (`PathsConfig`, `DataGenConfig`,
`ChurnModelConfig`, `ForecastConfig`, `RFMConfig`, `BusinessConfig`).
`load_config()` merges defaults ← `config.yaml` ← environment variables, in
that precedence order, and creates any missing output directories.

### `finance_analytics.data_layer`
- `generator.SyntheticFinanceDataGenerator`: deterministic (seeded) synthetic
  data generator producing `customers`, `transactions`, `monthly_revenue`.
  Class-based to keep the multi-step generation (customers → transactions →
  derived metrics → monthly rollup) organized as named private methods
  rather than one long procedural block.
- `loader.load_all()`: reads the three CSVs with correct dtypes/date parsing;
  raises `DataNotFoundError` (not a bare `FileNotFoundError`) if missing, so
  callers can catch it specifically and fall back to generation.

### `finance_analytics.processing`
- `cleaning.clean_customers()` / `clean_transactions()`: schema validation
  (`DataValidationError` on missing columns), duplicate removal, invalid-row
  filtering, and null imputation — each returns a `CleaningReport` so the
  caller knows exactly what was changed, not just a silently mutated frame.
- `features.build_churn_feature_matrix()`: the single source of truth for
  churn model inputs, used identically at training and (future) inference
  time. Deliberately excludes `recency_days`, `transaction_count`, and
  `avg_transaction_value` — see the leakage note in the module docstring.
- `features.compute_rfm_scores()`: quantile-based R/F/M scoring + rule-based
  segment labeling (`Champions`, `At Risk (High Value)`, etc.).

### `finance_analytics.analytics`
- `forecasting.forecast_revenue()`: ADF stationarity test → small AIC-grid
  ARIMA order search → SARIMA fit → forecast with confidence intervals.
  MAPE is computed on a genuine held-out 6-month window, not in-sample.
- `churn.train_and_evaluate_models()`: trains Logistic Regression (baseline),
  and grid-searches Random Forest and Gradient Boosting (`GridSearchCV`,
  configurable folds/scoring). Selects the winner by test-set ROC AUC, then
  picks a decision threshold by maximizing F1 on the test set (not a naive
  0.5 cutoff) and applies class-balanced sample weights to the GB fit to
  correct for the ~13% churn base rate.
- `cohort.build_retention_matrix()`: cohort × months-since-signup retention
  percentages, used for both the heatmap visual and the average retention
  curve.
- `rfm_clv.py`: segment-level RFM/CLV aggregation and CLV:CAC estimation.
- `profitability.py`: segment-level gross-profit estimation and K-Means
  customer clustering (silhouette-optimized `k`).

### `finance_analytics.reporting`
- `kpi.compute_executive_kpis()`: the single function producing every number
  quoted in the README/executive summary/Streamlit KPI page — one source of
  truth, not recomputed differently in three places.
- `visualizations.py`: matplotlib/seaborn chart builders, one function per
  chart, each returning the saved file path.

### `finance_analytics.pipeline`
`run_full_pipeline()` is the single entry point that wires every module
together in order and returns a `PipelineResult` dataclass holding every
intermediate and final artifact in memory — this is what both `main.py` and
the Streamlit app's cached data layer call.

## Design decisions worth knowing for an interview

**Why dataclasses instead of dicts for results?** Type-checked attribute
access (`result.churn_result.best_model_name`) catches typos at
development time instead of failing silently or raising `KeyError` deep in
a notebook cell.

**Why a custom exception hierarchy?** `DataValidationError`,
`DataNotFoundError`, `InsufficientDataError`, `ModelTrainingError` let
calling code (the CLI, the Streamlit app) catch and handle specific failure
modes instead of a bare `except Exception`.

**Why is the churn feature set smaller than "everything available"?**
See `processing/features.py` — recency/transaction-count fields are
*consequences* of churn, not predictors of it, in this data model. Using
them produced a suspicious 1.00 ROC AUC in an earlier iteration.

**Why SARIMA over Prophet/LSTM for forecasting?** A single, fairly regular
monthly series with ~5 years of history doesn't need — and would likely
overfit under — a deep learning approach. SARIMA is transparent, fast to
retrain, and its order is selected via a defensible statistical test (ADF)
rather than guessed. Prophet is wired in as an optional secondary
cross-check (`forecast_with_prophet()`) when installed.

## Testing

```bash
pytest                    # 47 tests, ~15s
pytest --cov=finance_analytics --cov-report=html   # HTML coverage report
```

Test files mirror the package structure 1:1 (`test_generator.py`,
`test_cleaning.py`, `test_features.py`, `test_forecasting.py`,
`test_churn.py`, `test_cohort.py`, `test_rfm_clv_profitability.py`,
`test_kpi.py`) plus one end-to-end `test_pipeline_integration.py` that runs
the entire pipeline against a small synthetic dataset with a fast churn
config, verifying real files land on disk.

## Known limitations & future improvements

- CLV is historical/realized, not a forward-looking probabilistic model
  (e.g. BG/NBD + Gamma-Gamma) — noted explicitly in the Streamlit CLV page.
- Gross margin assumptions are business-config constants, not actual COGS
  data (no COGS table exists in this synthetic dataset).
- The churn model doesn't yet have a monitoring/drift-detection story for
  production use — a natural v2 addition (e.g. population stability index
  tracking on the scored probabilities over time).
- Forecast is univariate (revenue only); a v2 could add exogenous regressors
  (marketing spend, seasonality dummies beyond Q4) via SARIMAX.
