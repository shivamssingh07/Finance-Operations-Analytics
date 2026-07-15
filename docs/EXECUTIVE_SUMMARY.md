# Executive Summary — Finance Operations Analytics

**Prepared for:** Portfolio review / hiring managers
**Scope:** Financial operations analytics for a simulated 5,000-customer SaaS subscription business
**Data window:** January 2020 – December 2024 (5 years, 135,218 transactions)

## The business question

Three questions drive this project, framed the way a Finance/RevOps
stakeholder would actually ask them:

1. **Are we growing, and can we defend a revenue forecast to the board?**
2. **Which customers are about to churn, and is it worth intervening?**
3. **Where is profit actually coming from — and is our unit economics sound?**

## Headline findings

| Metric | Value |
|---|---|
| Annual Recurring Revenue (ARR) | $13,929,672 |
| Total customers / Active | 5,000 / 4,344 |
| Churn rate | 13.12% |
| Average CLV | $7,166.83 (median $2,907.19) |
| CLV : CAC ratio | 14.33x |
| 12-month revenue forecast | $15,717,130 (0.96% MAPE) |
| Customers currently flagged at-risk | 1,492 (34% of active base, $393K MRR) |

## What this means for the business

**1. Revenue growth is real but decelerating.** Trailing 6-month growth is
+1.88%/month — healthy, but the forecast model (SARIMA, validated on a
genuine 6-month holdout, 0.96% MAPE) projects continued but moderating
growth. This is a defensible number for budget planning, not an optimistic
guess.

**2. Churn is concentrated and predictable.** A tuned Gradient Boosting
classifier (ROC AUC 0.729, 76% recall at an F1-optimized threshold) flags
1,492 active customers as at-risk, representing $393K in MRR ($4.7M
annualized) that's realistically exposed. The single strongest predictor is
`usage_score`, followed by tenure — i.e., **disengagement precedes churn**,
which is the actionable signal Customer Success needs.

**3. CLV:CAC of 14.33x is very healthy** by the standard 3x rule of thumb,
with a 1.9-month payback period — but this masks real variance: Enterprise
customers carry far higher CLV than Startup-tier customers (see
`data/outputs/reports/` for the full segment breakdown), so acquisition
spend should be segment-aware, not blended.

## What was delivered

- A production-quality Python package (not a notebook) — modular, tested
  (47 tests, 78% coverage), typed, logged, and config-driven.
- A 10-page interactive Streamlit application for self-service exploration.
- A full SQL layer (schema, KPI queries, cohort analysis, 10 interview-level
  query patterns) — validated against the real dataset, not just written.
- A Power BI build guide (star schema, DAX measures, page-by-page design)
  for teams that standardize on Power BI over Streamlit.
- Two real methodological bugs found and fixed during development (data
  leakage in the original churn features; a silent zero-recall failure mode
  from class imbalance) — documented transparently rather than hidden,
  because that's what a credible analysis looks like under scrutiny.

## Recommendation

Prioritize proactive retention outreach to the 1,492 flagged accounts,
segmented by risk tier (Critical/High first), and route acquisition budget
toward the highest-CLV segments identified in the profitability analysis
rather than a blended per-customer CAC target.
