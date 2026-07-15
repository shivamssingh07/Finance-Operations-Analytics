-- =============================================================================
-- REVENUE ANALYSIS — window functions, running totals, YoY/MoM comparisons
-- =============================================================================

SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- 1. Month-over-month revenue with growth rate (window function: LAG)
-- -----------------------------------------------------------------------------
SELECT
    year_month,
    total_revenue,
    LAG(total_revenue) OVER (ORDER BY year_month)                        AS prev_month_revenue,
    ROUND(
        100.0 * (total_revenue - LAG(total_revenue) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_revenue) OVER (ORDER BY year_month), 0), 2
    )                                                                       AS mom_growth_pct
FROM monthly_revenue
ORDER BY year_month;

-- -----------------------------------------------------------------------------
-- 2. Running (cumulative) revenue total — window function: SUM() OVER
-- -----------------------------------------------------------------------------
SELECT
    year_month,
    total_revenue,
    SUM(total_revenue) OVER (ORDER BY year_month ROWS UNBOUNDED PRECEDING) AS cumulative_revenue
FROM monthly_revenue
ORDER BY year_month;

-- -----------------------------------------------------------------------------
-- 3. 3-month rolling average revenue — window function: AVG() OVER with frame
-- -----------------------------------------------------------------------------
SELECT
    year_month,
    total_revenue,
    ROUND(AVG(total_revenue) OVER (
        ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_3mo_avg
FROM monthly_revenue
ORDER BY year_month;

-- -----------------------------------------------------------------------------
-- 4. Year-over-year comparison (same month, prior year) — window function: LAG with offset
-- -----------------------------------------------------------------------------
SELECT
    year_month,
    total_revenue,
    LAG(total_revenue, 12) OVER (ORDER BY year_month) AS revenue_same_month_last_year,
    ROUND(
        100.0 * (total_revenue - LAG(total_revenue, 12) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_revenue, 12) OVER (ORDER BY year_month), 0), 2
    ) AS yoy_growth_pct
FROM monthly_revenue
ORDER BY year_month;

-- -----------------------------------------------------------------------------
-- 5. Revenue ranking of customers within each segment — window function: RANK/DENSE_RANK
-- -----------------------------------------------------------------------------
WITH customer_revenue AS (
    SELECT
        c.customer_id, c.segment, c.plan,
        SUM(t.amount) AS total_revenue
    FROM customers c
    JOIN transactions t ON c.customer_id = t.customer_id
    WHERE t.status = 'Completed'
    GROUP BY c.customer_id, c.segment, c.plan
)
SELECT
    customer_id, segment, plan, total_revenue,
    RANK()       OVER (PARTITION BY segment ORDER BY total_revenue DESC) AS rank_in_segment,
    DENSE_RANK() OVER (PARTITION BY segment ORDER BY total_revenue DESC) AS dense_rank_in_segment,
    NTILE(4)     OVER (PARTITION BY segment ORDER BY total_revenue DESC) AS revenue_quartile
FROM customer_revenue
ORDER BY segment, rank_in_segment;

-- -----------------------------------------------------------------------------
-- 6. Top 10% of customers by revenue (window function: PERCENT_RANK)
-- -----------------------------------------------------------------------------
WITH customer_revenue AS (
    SELECT customer_id, SUM(amount) AS total_revenue
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
),
ranked AS (
    SELECT
        customer_id, total_revenue,
        PERCENT_RANK() OVER (ORDER BY total_revenue DESC) AS pct_rank
    FROM customer_revenue
)
SELECT customer_id, total_revenue
FROM ranked
WHERE pct_rank <= 0.10
ORDER BY total_revenue DESC;

-- -----------------------------------------------------------------------------
-- 7. Revenue concentration (Pareto check): what % of revenue comes from each quintile?
-- -----------------------------------------------------------------------------
WITH customer_revenue AS (
    SELECT customer_id, SUM(amount) AS total_revenue
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
),
ranked AS (
    SELECT
        customer_id, total_revenue,
        NTILE(5) OVER (ORDER BY total_revenue DESC) AS revenue_quintile
    FROM customer_revenue
)
SELECT
    revenue_quintile,
    COUNT(*)                                             AS customers,
    SUM(total_revenue)                                     AS quintile_revenue,
    ROUND(100.0 * SUM(total_revenue) / SUM(SUM(total_revenue)) OVER (), 2) AS pct_of_total_revenue
FROM ranked
GROUP BY revenue_quintile
ORDER BY revenue_quintile;
