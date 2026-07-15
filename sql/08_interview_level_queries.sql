-- =============================================================================
-- INTERVIEW-LEVEL SQL QUERIES
-- =============================================================================
-- Classic "prove you can SQL" problems, solved against this schema. Each is
-- commented with the pattern it demonstrates — useful both as portfolio
-- evidence and as your own interview-prep reference.

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- 1. Second-highest-spending customer per segment (classic "Nth highest" problem)
--    Pattern: DENSE_RANK + filter
-- -----------------------------------------------------------------------------
WITH ranked AS (
    SELECT
        c.customer_id, c.segment, SUM(t.amount) AS total_spent,
        DENSE_RANK() OVER (PARTITION BY c.segment ORDER BY SUM(t.amount) DESC) AS rnk
    FROM customers c
    JOIN transactions t ON c.customer_id = t.customer_id
    WHERE t.status = 'Completed'
    GROUP BY c.customer_id, c.segment
)
SELECT segment, customer_id, total_spent
FROM ranked
WHERE rnk = 2;

-- -----------------------------------------------------------------------------
-- 2. Find customers with strictly increasing monthly spend for 3+ consecutive months
--    Pattern: window function (LAG) + gaps-and-islands via ROW_NUMBER difference
-- -----------------------------------------------------------------------------
WITH monthly_spend AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', transaction_date)::DATE AS month,
        SUM(amount) AS spend
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id, DATE_TRUNC('month', transaction_date)
),
flagged AS (
    SELECT
        customer_id, month, spend,
        CASE WHEN spend > LAG(spend) OVER (PARTITION BY customer_id ORDER BY month)
             THEN 1 ELSE 0 END AS is_increase
    FROM monthly_spend
),
streaks AS (
    SELECT
        customer_id, month, spend, is_increase,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY month)
          - ROW_NUMBER() OVER (PARTITION BY customer_id, is_increase ORDER BY month) AS streak_group
    FROM flagged
)
SELECT customer_id, MIN(month) AS streak_start, MAX(month) AS streak_end, COUNT(*) AS consecutive_months
FROM streaks
WHERE is_increase = 1
GROUP BY customer_id, streak_group
HAVING COUNT(*) >= 3
ORDER BY consecutive_months DESC;

-- -----------------------------------------------------------------------------
-- 3. Customers who churned within 90 days of signup ("early churn") vs. the rest
--    Pattern: date arithmetic + CASE bucketing
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN churn_date IS NOT NULL AND (churn_date - signup_date) <= 90
         THEN 'Early Churn (<=90 days)' ELSE 'Retained or Late Churn' END AS churn_bucket,
    COUNT(*) AS customers,
    ROUND(AVG(mrr), 2) AS avg_mrr
FROM customers
GROUP BY churn_bucket;

-- -----------------------------------------------------------------------------
-- 4. Median transaction amount per segment (no native MEDIAN in standard SQL —
--    classic "compute a percentile without a built-in function" problem)
--    Pattern: PERCENTILE_CONT (Postgres has this natively; shown both ways)
-- -----------------------------------------------------------------------------
-- Postgres-native:
SELECT
    c.segment,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY t.amount) AS median_transaction_amount
FROM customers c
JOIN transactions t ON c.customer_id = t.customer_id
WHERE t.status = 'Completed'
GROUP BY c.segment;

-- Portable version (works anywhere window functions exist, no PERCENTILE_CONT needed):
WITH ranked AS (
    SELECT
        c.segment, t.amount,
        ROW_NUMBER() OVER (PARTITION BY c.segment ORDER BY t.amount) AS rn,
        COUNT(*)     OVER (PARTITION BY c.segment)                    AS cnt
    FROM customers c
    JOIN transactions t ON c.customer_id = t.customer_id
    WHERE t.status = 'Completed'
)
SELECT segment, AVG(amount) AS median_transaction_amount
FROM ranked
WHERE rn IN (FLOOR((cnt + 1) / 2.0), CEIL((cnt + 1) / 2.0))
GROUP BY segment;

-- -----------------------------------------------------------------------------
-- 5. Find the first transaction for every customer without a correlated subquery
--    Pattern: ROW_NUMBER() = 1 vs. classic correlated-subquery anti-pattern
-- -----------------------------------------------------------------------------
WITH numbered AS (
    SELECT
        transaction_id, customer_id, transaction_date, amount,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY transaction_date) AS rn
    FROM transactions
    WHERE status = 'Completed'
)
SELECT transaction_id, customer_id, transaction_date, amount
FROM numbered
WHERE rn = 1;

-- -----------------------------------------------------------------------------
-- 6. Self-join: customers on the same plan who signed up in the same month
--    (a naive "find similar customers" / cohort-peer query)
--    Pattern: self-join with inequality guard to avoid duplicate/self pairs
-- -----------------------------------------------------------------------------
SELECT
    a.customer_id AS customer_a, b.customer_id AS customer_b,
    a.plan, DATE_TRUNC('month', a.signup_date) AS signup_month
FROM customers a
JOIN customers b
    ON a.plan = b.plan
   AND DATE_TRUNC('month', a.signup_date) = DATE_TRUNC('month', b.signup_date)
   AND a.customer_id < b.customer_id   -- avoids (A,B)/(B,A) duplicates and (A,A) self-match
ORDER BY signup_month
LIMIT 100;

-- -----------------------------------------------------------------------------
-- 7. Running "distinct customers seen so far" per day (classic "distinct count in
--    a window" — standard window functions can't COUNT(DISTINCT ...) OVER(), so
--    this shows the correlated-subquery / lateral workaround pattern)
-- -----------------------------------------------------------------------------
WITH daily_first_seen AS (
    SELECT customer_id, MIN(transaction_date) AS first_date
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
)
SELECT
    first_date,
    COUNT(*) AS new_customers_that_day,
    SUM(COUNT(*)) OVER (ORDER BY first_date ROWS UNBOUNDED PRECEDING) AS cumulative_distinct_customers
FROM daily_first_seen
GROUP BY first_date
ORDER BY first_date;

-- -----------------------------------------------------------------------------
-- 8. Pivot: revenue by segment as columns, one row per month (classic pivot problem)
--    Pattern: conditional aggregation (portable) vs. CROSSTAB (Postgres-specific)
-- -----------------------------------------------------------------------------
SELECT
    DATE_TRUNC('month', t.transaction_date)::DATE AS month,
    SUM(CASE WHEN c.segment = 'Enterprise'     THEN t.amount ELSE 0 END) AS enterprise_revenue,
    SUM(CASE WHEN c.segment = 'Mid-Market'     THEN t.amount ELSE 0 END) AS mid_market_revenue,
    SUM(CASE WHEN c.segment = 'Small Business' THEN t.amount ELSE 0 END) AS small_business_revenue,
    SUM(CASE WHEN c.segment = 'Startup'        THEN t.amount ELSE 0 END) AS startup_revenue
FROM transactions t
JOIN customers c ON t.customer_id = c.customer_id
WHERE t.status = 'Completed'
GROUP BY DATE_TRUNC('month', t.transaction_date)
ORDER BY month;

-- -----------------------------------------------------------------------------
-- 9. Customers active in every one of the last 6 months (strict retention check)
--    Pattern: GROUP BY + HAVING COUNT(DISTINCT ...) = N
-- -----------------------------------------------------------------------------
SELECT customer_id
FROM transactions
WHERE status = 'Completed'
  AND transaction_date >= (SELECT MAX(transaction_date) FROM transactions) - INTERVAL '6 months'
GROUP BY customer_id
HAVING COUNT(DISTINCT DATE_TRUNC('month', transaction_date)) = 6;

-- -----------------------------------------------------------------------------
-- 10. Gaps-and-islands: find customers with a payment gap of 60+ days between
--     any two consecutive transactions ("silent churn" detector)
--     Pattern: LAG + date difference
-- -----------------------------------------------------------------------------
WITH ordered_txns AS (
    SELECT
        customer_id, transaction_date,
        LAG(transaction_date) OVER (PARTITION BY customer_id ORDER BY transaction_date) AS prev_date
    FROM transactions
    WHERE status = 'Completed'
)
SELECT customer_id, prev_date, transaction_date,
       (transaction_date - prev_date) AS gap_days
FROM ordered_txns
WHERE (transaction_date - prev_date) >= 60
ORDER BY gap_days DESC;
