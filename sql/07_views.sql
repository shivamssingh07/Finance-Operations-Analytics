-- =============================================================================
-- VIEWS — reusable building blocks so dashboards/BI tools query one clean
-- object instead of repeating the same CTEs everywhere.
-- =============================================================================

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- v_customer_revenue: total realized revenue per customer (basis for CLV)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_customer_revenue AS
SELECT
    c.customer_id, c.segment, c.plan, c.country, c.is_churned,
    COALESCE(SUM(t.amount), 0)             AS total_revenue,
    COUNT(t.transaction_id)                  AS transaction_count,
    MAX(t.transaction_date)                   AS last_transaction_date,
    (CURRENT_DATE - MAX(t.transaction_date))    AS recency_days
FROM customers c
LEFT JOIN transactions t ON c.customer_id = t.customer_id AND t.status = 'Completed'
GROUP BY c.customer_id, c.segment, c.plan, c.country, c.is_churned;

COMMENT ON VIEW v_customer_revenue IS 'One row per customer: lifetime revenue, transaction count, recency.';

-- -----------------------------------------------------------------------------
-- v_monthly_kpi: the monthly KPI table used by executive reporting
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_monthly_kpi AS
SELECT
    DATE_TRUNC('month', t.transaction_date)::DATE AS month,
    SUM(t.amount)                                     AS revenue,
    COUNT(DISTINCT t.customer_id)                       AS active_customers,
    COUNT(t.transaction_id)                               AS transactions,
    ROUND(SUM(t.amount) / NULLIF(COUNT(DISTINCT t.customer_id), 0), 2) AS revenue_per_customer
FROM transactions t
WHERE t.status = 'Completed'
GROUP BY DATE_TRUNC('month', t.transaction_date);

-- -----------------------------------------------------------------------------
-- v_churn_risk: rules-based risk flag per active customer (complements the ML model)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_churn_risk AS
SELECT
    c.customer_id, c.segment, c.plan, c.mrr, c.usage_score, c.support_tickets, c.nps_score,
    CASE
        WHEN c.usage_score < 30 AND c.support_tickets > 5 THEN 'Critical Risk'
        WHEN c.usage_score < 50 OR  c.support_tickets > 3   THEN 'Elevated Risk'
        ELSE 'Normal'
    END AS rules_based_risk_flag
FROM customers c
WHERE c.is_churned = FALSE;

-- -----------------------------------------------------------------------------
-- v_segment_profitability: revenue and estimated gross profit by segment
-- (gross margin assumptions mirror finance_analytics/config/settings.py)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_segment_profitability AS
SELECT
    c.segment,
    COUNT(DISTINCT c.customer_id)                                    AS customers,
    SUM(vr.total_revenue)                                              AS total_revenue,
    ROUND(SUM(vr.total_revenue) * CASE c.segment
        WHEN 'Enterprise'      THEN 0.78
        WHEN 'Mid-Market'      THEN 0.72
        WHEN 'Small Business'  THEN 0.65
        WHEN 'Startup'         THEN 0.60
        ELSE 0.65 END, 2)                                                AS estimated_gross_profit
FROM customers c
JOIN v_customer_revenue vr ON c.customer_id = vr.customer_id
GROUP BY c.segment;

-- -----------------------------------------------------------------------------
-- v_at_risk_customers: active customers with 60+ days of inactivity
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_at_risk_customers AS
SELECT customer_id, segment, plan, mrr, last_transaction_date, recency_days
FROM v_customer_revenue
WHERE is_churned = FALSE
  AND recency_days > 60
ORDER BY recency_days DESC;
