-- =============================================================================
-- BUSINESS KPI QUERIES
-- =============================================================================
-- Standard PostgreSQL dialect. Notes call out where SQLite/MySQL would differ.

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- 1. Headline KPI summary (single row, mirrors the Python pipeline's KPI report)
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*)                                            AS total_customers,
    SUM(CASE WHEN is_churned = FALSE THEN 1 ELSE 0 END)   AS active_customers,
    SUM(CASE WHEN is_churned = TRUE THEN 1 ELSE 0 END)     AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN is_churned THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    SUM(CASE WHEN is_churned = FALSE THEN mrr ELSE 0 END)   AS current_mrr,
    SUM(CASE WHEN is_churned = FALSE THEN mrr ELSE 0 END) * 12 AS current_arr,
    ROUND(AVG(mrr), 2)                                       AS avg_mrr_per_customer
FROM customers;

-- -----------------------------------------------------------------------------
-- 2. Monthly Recurring Revenue (MRR) trend from the transaction ledger
-- -----------------------------------------------------------------------------
SELECT
    DATE_TRUNC('month', transaction_date)::DATE AS month,
    SUM(amount)                                    AS revenue,
    COUNT(*)                                        AS transaction_count,
    COUNT(DISTINCT customer_id)                      AS active_customers
FROM transactions
WHERE status = 'Completed'
GROUP BY DATE_TRUNC('month', transaction_date)
ORDER BY month;

-- -----------------------------------------------------------------------------
-- 3. Churn rate by segment
-- -----------------------------------------------------------------------------
SELECT
    segment,
    COUNT(*)                                            AS total_customers,
    SUM(CASE WHEN is_churned THEN 1 ELSE 0 END)           AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN is_churned THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY segment
ORDER BY churn_rate_pct DESC;

-- -----------------------------------------------------------------------------
-- 4. Customer Lifetime Value (CLV) by plan
-- -----------------------------------------------------------------------------
SELECT
    c.plan,
    COUNT(DISTINCT c.customer_id)             AS customers,
    ROUND(AVG(revenue_per_customer.total_spent), 2) AS avg_clv,
    ROUND(SUM(revenue_per_customer.total_spent), 2) AS total_plan_revenue
FROM customers c
JOIN (
    SELECT customer_id, SUM(amount) AS total_spent
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
) AS revenue_per_customer ON c.customer_id = revenue_per_customer.customer_id
GROUP BY c.plan
ORDER BY avg_clv DESC;

-- -----------------------------------------------------------------------------
-- 5. At-risk revenue: active customers with no transaction in the last 60 days
--    (a simple recency-based proxy churn signal, distinct from the ML model)
-- -----------------------------------------------------------------------------
WITH last_activity AS (
    SELECT customer_id, MAX(transaction_date) AS last_transaction_date
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
)
SELECT
    c.customer_id, c.segment, c.plan, c.mrr, la.last_transaction_date,
    (CURRENT_DATE - la.last_transaction_date) AS days_inactive
FROM customers c
JOIN last_activity la ON c.customer_id = la.customer_id
WHERE c.is_churned = FALSE
  AND la.last_transaction_date < CURRENT_DATE - INTERVAL '60 days'
ORDER BY days_inactive DESC;

-- -----------------------------------------------------------------------------
-- 6. Average Revenue Per Account (ARPA) by country
-- -----------------------------------------------------------------------------
SELECT
    country,
    COUNT(*)              AS customers,
    ROUND(AVG(mrr), 2)      AS arpa,
    ROUND(SUM(mrr), 2)       AS total_mrr
FROM customers
WHERE is_churned = FALSE
GROUP BY country
ORDER BY total_mrr DESC;
