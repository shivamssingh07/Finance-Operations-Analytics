-- =============================================================================
-- COHORT ANALYSIS — signup-month cohorts, retention curves, cohort revenue
-- =============================================================================

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- 1. Assign each customer to a signup cohort (month granularity)
-- -----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', signup_date)::DATE AS cohort_month
    FROM customers
)
SELECT cohort_month, COUNT(*) AS cohort_size
FROM customer_cohorts
GROUP BY cohort_month
ORDER BY cohort_month;

-- -----------------------------------------------------------------------------
-- 2. Cohort retention matrix: % of each cohort still transacting N months after signup
-- -----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT customer_id, DATE_TRUNC('month', signup_date)::DATE AS cohort_month
    FROM customers
),
activity AS (
    SELECT
        cc.customer_id,
        cc.cohort_month,
        DATE_TRUNC('month', t.transaction_date)::DATE AS activity_month
    FROM customer_cohorts cc
    JOIN transactions t ON cc.customer_id = t.customer_id
    WHERE t.status = 'Completed'
),
period_activity AS (
    SELECT
        cohort_month,
        (EXTRACT(YEAR FROM activity_month) - EXTRACT(YEAR FROM cohort_month)) * 12
          + (EXTRACT(MONTH FROM activity_month) - EXTRACT(MONTH FROM cohort_month)) AS period_number,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM activity
    GROUP BY cohort_month, period_number
),
cohort_sizes AS (
    SELECT cohort_month, active_customers AS cohort_size
    FROM period_activity
    WHERE period_number = 0
)
SELECT
    pa.cohort_month,
    pa.period_number,
    pa.active_customers,
    cs.cohort_size,
    ROUND(100.0 * pa.active_customers / cs.cohort_size, 1) AS retention_pct
FROM period_activity pa
JOIN cohort_sizes cs ON pa.cohort_month = cs.cohort_month
ORDER BY pa.cohort_month, pa.period_number;

-- -----------------------------------------------------------------------------
-- 3. Average retention curve across all cohorts (for a single trend line chart)
-- -----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT customer_id, DATE_TRUNC('month', signup_date)::DATE AS cohort_month
    FROM customers
),
activity AS (
    SELECT
        cc.customer_id, cc.cohort_month,
        DATE_TRUNC('month', t.transaction_date)::DATE AS activity_month
    FROM customer_cohorts cc
    JOIN transactions t ON cc.customer_id = t.customer_id
    WHERE t.status = 'Completed'
),
period_activity AS (
    SELECT
        cohort_month,
        (EXTRACT(YEAR FROM activity_month) - EXTRACT(YEAR FROM cohort_month)) * 12
          + (EXTRACT(MONTH FROM activity_month) - EXTRACT(MONTH FROM cohort_month)) AS period_number,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM activity
    GROUP BY cohort_month, period_number
),
cohort_sizes AS (
    SELECT cohort_month, active_customers AS cohort_size
    FROM period_activity WHERE period_number = 0
),
retention AS (
    SELECT pa.period_number, ROUND(100.0 * pa.active_customers / cs.cohort_size, 1) AS retention_pct
    FROM period_activity pa
    JOIN cohort_sizes cs ON pa.cohort_month = cs.cohort_month
)
SELECT period_number, ROUND(AVG(retention_pct), 1) AS avg_retention_pct
FROM retention
WHERE period_number BETWEEN 0 AND 12
GROUP BY period_number
ORDER BY period_number;

-- -----------------------------------------------------------------------------
-- 4. Revenue generated per cohort, and average revenue per cohort member
-- -----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT customer_id, DATE_TRUNC('month', signup_date)::DATE AS cohort_month
    FROM customers
)
SELECT
    cc.cohort_month,
    COUNT(DISTINCT cc.customer_id)      AS cohort_size,
    ROUND(SUM(t.amount), 2)               AS total_cohort_revenue,
    ROUND(SUM(t.amount) / COUNT(DISTINCT cc.customer_id), 2) AS avg_revenue_per_member
FROM customer_cohorts cc
JOIN transactions t ON cc.customer_id = t.customer_id
WHERE t.status = 'Completed'
GROUP BY cc.cohort_month
ORDER BY cc.cohort_month;
