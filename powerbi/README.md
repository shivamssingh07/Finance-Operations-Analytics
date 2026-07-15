# Power BI Dashboard — Build Guide

I can't generate a binary `.pbix` file directly, so this folder is everything
needed to build the dashboard in Power BI Desktop in under an hour: the star
schema, every relationship, all DAX measures (copy-paste ready), and a
page-by-page design spec with the exact color theme and layout.

## Files in this folder

| File | Contents |
|---|---|
| `README.md` (this file) | Star schema, data model, relationships, setup steps |
| `dax_measures.dax` | Every DAX measure, grouped by category, copy-paste ready |
| `dashboard_design.md` | Page-by-page layout, color theme, KPI cards, drill-through, tooltips, slicers |

## Star schema

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_TRANSACTIONS : "customer_id"
    DIM_DATE     ||--o{ FACT_TRANSACTIONS : "transaction_date"
    DIM_CUSTOMER ||--|| FACT_CHURN_SCORE : "customer_id"
    DIM_CUSTOMER ||--|| FACT_RFM : "customer_id"
    DIM_PLAN     ||--o{ DIM_CUSTOMER : "plan"

    DIM_CUSTOMER {
        string customer_id PK
        date signup_date
        string segment
        string industry
        string country
        string plan FK
        decimal mrr
        int contract_length
        int number_of_users
        int support_tickets
        int usage_score
        int nps_score
        date churn_date
        bool is_churned
    }

    DIM_DATE {
        date date PK
        int year
        int quarter
        int month
        string month_name
        bool is_q4
    }

    DIM_PLAN {
        string plan PK
        decimal list_price
        int tier_order
    }

    FACT_TRANSACTIONS {
        string transaction_id PK
        string customer_id FK
        date transaction_date FK
        decimal amount
        string transaction_type
        string status
        string payment_method
    }

    FACT_CHURN_SCORE {
        string customer_id FK
        decimal churn_probability
        string risk_category
        bool is_at_risk
    }

    FACT_RFM {
        string customer_id FK
        int r_score
        int f_score
        int m_score
        string customer_segment
    }
```

This is a proper star schema, not a flat table: one wide `dim_customer`
dimension, a thin `dim_date` and `dim_plan`, and three fact tables at
different, deliberate grains — transaction-level (`fact_transactions`),
and two 1:1 customer-level model-output facts (`fact_churn_score`,
`fact_rfm`) that come from the Python pipeline's outputs rather than being
recomputed in DAX.

## Data sources (Get Data → Text/CSV, or Get Data → Folder)

| Power BI table | Source file |
|---|---|
| `dim_customer` | `data/raw/financial_customers.csv` (drop the pipeline-added columns: `total_revenue`, `clv`, `recency_days`, `transaction_count`, `avg_transaction_value`, `last_transaction_date`, `cohort_month`, `lifetime_months` — these belong in facts/measures, not the dimension) |
| `fact_transactions` | `data/raw/financial_transactions.csv` |
| `fact_churn_score` | `data/outputs/reports/at_risk_customers.csv` (or re-export `scored_customers` — see note below) |
| `fact_rfm` | `data/outputs/reports/rfm_segmentation.csv` |
| `dim_date` | Generated in Power Query or DAX (see below) — do **not** import as CSV |
| `dim_plan` | Small manual table (4 rows: Basic/Professional/Business/Enterprise + list price) |

> **Note:** `fact_churn_score` as shipped (`at_risk_customers.csv`) only
> contains flagged customers. For a complete fact table with every
> customer's probability (needed for the risk-distribution visual), add one
> line to `pipeline.py` to also export `churn_result.scored_customers` to
> `data/outputs/reports/churn_scores_full.csv`, or run:
> ```python
> from finance_analytics.pipeline import run_full_pipeline
> result = run_full_pipeline()
> result.churn_result.scored_customers.to_csv("data/outputs/reports/churn_scores_full.csv", index=False)
> ```

### dim_date (Power Query M, New Source → Blank Query)

```m
let
    StartDate = #date(2020, 1, 1),
    EndDate = #date(2025, 12, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    Dates = List.Dates(StartDate, DayCount, #duration(1,0,0,0)),
    #"Converted to Table" = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),
    #"Added Year" = Table.AddColumn(#"Converted to Table", "Year", each Date.Year([Date])),
    #"Added Quarter" = Table.AddColumn(#"Added Year", "Quarter", each Date.QuarterOfYear([Date])),
    #"Added Month" = Table.AddColumn(#"Added Quarter", "Month", each Date.Month([Date])),
    #"Added MonthName" = Table.AddColumn(#"Added Month", "MonthName", each Date.ToText([Date], "MMMM")),
    #"Added IsQ4" = Table.AddColumn(#"Added MonthName", "IsQ4", each [Quarter] = 4),
    #"Added YearMonth" = Table.AddColumn(#"Added IsQ4", "YearMonth", each Date.ToText([Date], "yyyy-MM"))
in
    #"Added YearMonth"
```

Mark this table as a **Date Table** (Table tools → Mark as Date Table) so
time-intelligence DAX functions (`TOTALYTD`, `SAMEPERIODLASTYEAR`, etc.)
work correctly.

## Relationships (Model view)

| From | To | Cardinality | Cross-filter |
|---|---|---|---|
| `fact_transactions[customer_id]` | `dim_customer[customer_id]` | Many-to-1 | Single |
| `fact_transactions[transaction_date]` | `dim_date[Date]` | Many-to-1 | Single |
| `fact_churn_score[customer_id]` | `dim_customer[customer_id]` | 1-to-1 | Single |
| `fact_rfm[customer_id]` | `dim_customer[customer_id]` | 1-to-1 | Single |
| `dim_customer[plan]` | `dim_plan[plan]` | Many-to-1 | Single |

All relationships are single-direction (dimension → fact) except intentional
bidirectional filtering isn't needed anywhere in this model — a common
interview question is "when would you use bidirectional cross-filtering?"
and the honest answer here is: not in this model, because every fact is
already reachable from every dimension through single-direction filters,
and bidirectional filtering is a common source of ambiguous/ circular
filter paths when overused.

## Setup steps

1. Power BI Desktop → **Get Data** → Text/CSV for each file in the table above.
2. Build `dim_date` via the Power Query M script above; mark it as a Date Table.
3. In **Model view**, drag to create the five relationships listed above.
4. Go to **Modeling → New Measure** and paste each measure from `dax_measures.dax`.
5. Follow `dashboard_design.md` for page layout, color theme, and visuals.
