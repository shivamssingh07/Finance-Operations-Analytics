# Resume Bullet Points

ATS-friendly, quantified, action-verb-led. Pick 3-5 per application based on
the role's emphasis (analyst vs. engineer vs. BI-focused postings).

## Full set (choose the strongest 4-6 for a resume; use all for a portfolio page)

- Engineered an end-to-end financial analytics pipeline for a 5,000-customer
  SaaS dataset (135K+ transactions) in Python, refactoring a monolithic
  notebook into a modular, tested package (47 unit/integration tests, 78%
  coverage) with typed interfaces, structured logging, and YAML-driven
  configuration.

- Built and tuned three churn-prediction classifiers (Logistic Regression,
  Random Forest, Gradient Boosting) via GridSearchCV; identified and
  corrected a data-leakage bug that had inflated ROC AUC to 1.00, replacing
  it with a defensible 0.73 ROC AUC model using leakage-free behavioral
  features.

- Diagnosed and fixed a class-imbalance failure mode in a production churn
  model (0% recall at default threshold on a 13% imbalanced target);
  applied balanced sample weighting and F1-optimal threshold selection to
  recover 76% recall for actionable retention targeting.

- Developed a 12-month SARIMA revenue forecasting model with statistically
  validated stationarity testing (ADF) and AIC-based order selection,
  achieving 0.96% MAPE on a genuine 6-month out-of-sample holdout.

- Designed and implemented RFM customer segmentation, cohort retention
  analysis, and Customer Lifetime Value modeling, surfacing a 14.33x CLV:CAC
  ratio and identifying $393K in at-risk monthly recurring revenue across
  1,492 flagged accounts.

- Built a 10-page interactive Streamlit business intelligence application
  with Plotly visualizations, dynamic filtering, and CSV export, translating
  raw model output into a self-service tool for non-technical stakeholders.

- Authored a full SQL analytics layer (schema design, KPI queries, window
  functions, CTEs, cohort analysis, reusable views) validated against the
  live dataset, plus 10 interview-level query patterns (gaps-and-islands,
  running totals, percentile calculation without native functions).

- Designed a Power BI star-schema data model and 25+ DAX measures (time
  intelligence, dynamic titles, conditional KPI formatting) as a
  build-ready specification for a 9-page executive dashboard.

- Applied unsupervised K-Means clustering with silhouette-score-optimized
  cluster selection to identify natural customer behavioral segments as a
  cross-validation check against rule-based RFM segmentation.

## Shorter variants (for tighter resume space)

- Refactored a monolithic analytics notebook into a tested, production-style
  Python package; found and fixed a data-leakage bug that had produced a
  false 1.00 ROC AUC churn model, replacing it with an honest 0.73 AUC model.
- Built a tuned churn-prediction model (Gradient Boosting, 0.73 ROC AUC, 76%
  recall) and a SARIMA revenue forecast (0.96% MAPE) for a 5,000-customer
  SaaS analytics project, plus a 10-page Streamlit dashboard and full SQL
  analytics layer.
- Delivered RFM segmentation, cohort retention, and CLV analysis for a
  simulated SaaS business, identifying $393K in at-risk MRR and a 14.33x
  CLV:CAC ratio to inform retention and acquisition strategy.
