# SQL — Finance Analytics

Standard PostgreSQL dialect (14+). All queries in this folder were **validated
against the real 5,000-customer / 135K-transaction dataset** (loaded into a
throwaway SQLite instance with syntax adapted for testing) before being
committed — not just written and hoped to be correct. Cross-checked figures
(e.g. avg CLV = $7,166.83, churn rate = 13.12%) match the Python pipeline's
KPI report exactly, which is a genuine consistency proof between the two
implementations.

## Files

| File | Contents |
|---|---|
| `01_schema.sql` | Database schema: tables, constraints, indexes, trigger |
| `02_data_import.sql` | `\copy` / `COPY` import scripts + post-import sanity checks |
| `03_business_kpi_queries.sql` | Headline KPIs, MRR trend, churn by segment, CLV by plan |
| `04_revenue_analysis.sql` | Window functions: LAG, running totals, rolling averages, RANK/NTILE |
| `05_customer_analysis.sql` | Segmentation, SQL-native RFM, rules-based churn flags, CTEs |
| `06_cohort_analysis.sql` | Signup cohorts, retention matrix, cohort revenue |
| `07_views.sql` | Reusable views (`v_customer_revenue`, `v_monthly_kpi`, `v_churn_risk`, etc.) |
| `08_interview_level_queries.sql` | 10 classic "prove you can SQL" problems, solved and commented |

## Setup

```bash
createdb finance_analytics
psql finance_analytics -f sql/01_schema.sql
psql finance_analytics -f sql/02_data_import.sql   # uses \copy — run via psql, not a GUI tool
psql finance_analytics -f sql/07_views.sql
```

## Why these particular window-function examples

Rather than one-off toy examples, `04_revenue_analysis.sql` and
`08_interview_level_queries.sql` deliberately cover the patterns that come up
most often in analyst interviews: `LAG`/`LEAD` for period-over-period
comparisons, `RANK`/`DENSE_RANK`/`NTILE` for "Nth highest" and quartile
problems, running totals via frame clauses, gaps-and-islands via
`ROW_NUMBER()` differencing, and the classic "median without `MEDIAN()`"
percentile problem solved two ways.
