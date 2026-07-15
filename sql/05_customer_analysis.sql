-- =============================================================================
-- CUSTOMER ANALYSIS — segmentation, RFM, churn signals, CTEs
-- =============================================================================

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- 1. Customer segmentation summary
-- -----------------------------------------------------------------------------
SELECT
    segment, plan,
    COUNT(*)                       AS customers,
    ROUND(AVG(mrr), 2)               AS avg_mrr,
    ROUND(AVG(usage_score), 1)        AS avg_usage_score,
    ROUND(100.0 * SUM(CASE WHEN is_churned THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY segment, plan
ORDER BY segment, avg_mrr DESC;

-- -----------------------------------------------------------------------------
-- 2. RFM segmentation in pure SQL (CTE chain: recency -> frequency/monetary -> scores -> labels)
-- -----------------------------------------------------------------------------
WITH customer_activity AS (
    SELECT
        c.customer_id,
        (CURRENT_DATE - MAX(t.transaction_date))          AS recency_days,
        COUNT(t.transaction_id)                              AS frequency,
        SUM(t.amount)                                          AS monetary
    FROM customers c
    JOIN transactions t ON c.customer_id = t.customer_id
    WHERE t.status = 'Completed'
    GROUP BY c.customer_id
),
rfm_scored AS (
    SELECT
        customer_id, recency_days, frequency, monetary,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,   -- lower recency_days = more recent = higher score
        NTILE(5) OVER (ORDER BY frequency ASC)       AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)         AS m_score
    FROM customer_activity
)
SELECT
    customer_id, recency_days, frequency, monetary, r_score, f_score, m_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2                  THEN 'New Customers'
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'At Risk (High Value)'
        WHEN r_score <= 2 AND f_score <= 2                  THEN 'Hibernating'
        ELSE 'Needs Attention'
    END AS rfm_segment
FROM rfm_scored
ORDER BY monetary DESC;

-- -----------------------------------------------------------------------------
-- 3. Churn risk signals: high support tickets + low usage (simple rules-based flag,
--    complementary to the ML model in the Python pipeline)
-- -----------------------------------------------------------------------------
SELECT
    customer_id, segment, plan, mrr, support_tickets, usage_score, nps_score,
    CASE
        WHEN usage_score < 30 AND support_tickets > 5 THEN 'Critical Risk'
        WHEN usage_score < 50 OR support_tickets > 3    THEN 'Elevated Risk'
        ELSE 'Normal'
    END AS rules_based_risk_flag
FROM customers
WHERE is_churned = FALSE
ORDER BY usage_score ASC, support_tickets DESC;

-- -----------------------------------------------------------------------------
-- 4. New vs. returning customer counts per month (CTE + LEFT JOIN self-comparison)
-- -----------------------------------------------------------------------------
WITH monthly_customers AS (
    SELECT DISTINCT
        DATE_TRUNC('month', transaction_date)::DATE AS activity_month,
        customer_id
    FROM transactions
    WHERE status = 'Completed'
),
first_seen AS (
    SELECT customer_id, MIN(activity_month) AS first_month
    FROM monthly_customers
    GROUP BY customer_id
)
SELECT
    mc.activity_month,
    SUM(CASE WHEN mc.activity_month = fs.first_month THEN 1 ELSE 0 END) AS new_customers,
    SUM(CASE WHEN mc.activity_month != fs.first_month THEN 1 ELSE 0 END) AS returning_customers
FROM monthly_customers mc
JOIN first_seen fs ON mc.customer_id = fs.customer_id
GROUP BY mc.activity_month
ORDER BY mc.activity_month;

-- -----------------------------------------------------------------------------
-- 5. Customers who upgraded plans (requires a plan_history table in a real system;
--    here approximated via customers whose avg_transaction_value trend increased —
--    included to show CTE + self-join technique for "customer trajectory" questions)
-- -----------------------------------------------------------------------------
WITH first_half AS (
    SELECT customer_id, AVG(amount) AS avg_amount_first_half
    FROM transactions
    WHERE status = 'Completed'
      AND transaction_date < (SELECT MIN(transaction_date) + (MAX(transaction_date) - MIN(transaction_date)) / 2 FROM transactions)
    GROUP BY customer_id
),
second_half AS (
    SELECT customer_id, AVG(amount) AS avg_amount_second_half
    FROM transactions
    WHERE status = 'Completed'
      AND transaction_date >= (SELECT MIN(transaction_date) + (MAX(transaction_date) - MIN(transaction_date)) / 2 FROM transactions)
    GROUP BY customer_id
)
SELECT
    f.customer_id, f.avg_amount_first_half, s.avg_amount_second_half,
    ROUND(100.0 * (s.avg_amount_second_half - f.avg_amount_first_half) / NULLIF(f.avg_amount_first_half, 0), 1) AS pct_change
FROM first_half f
JOIN second_half s ON f.customer_id = s.customer_id
WHERE s.avg_amount_second_half > f.avg_amount_first_half * 1.15  -- 15%+ increase = likely upsell
ORDER BY pct_change DESC;
