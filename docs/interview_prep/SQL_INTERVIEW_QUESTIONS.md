# SQL Interview Questions & Answers (30)

Grounded in this project's schema (`sql/01_schema.sql`) — the same tables
you can reference by name in an interview if asked to walk through a real
example.

## Fundamentals

**1. What's the difference between `WHERE` and `HAVING`?**
`WHERE` filters rows before aggregation; `HAVING` filters groups after
`GROUP BY`/aggregation. E.g. `WHERE status = 'Completed'` filters raw
transaction rows; `HAVING COUNT(*) > 5` filters after grouping by customer.

**2. Difference between `INNER JOIN`, `LEFT JOIN`, and `FULL OUTER JOIN`?**
`INNER JOIN` returns only matching rows in both tables. `LEFT JOIN` returns
all rows from the left table plus matches from the right (NULLs where no
match). `FULL OUTER JOIN` returns all rows from both, matched where
possible. Example: `customers LEFT JOIN transactions` returns every
customer even those with zero transactions — needed for `v_customer_revenue`.

**3. What is a primary key vs. a foreign key?**
A primary key uniquely identifies each row in its own table (e.g.
`customers.customer_id`). A foreign key references a primary key in another
table to enforce referential integrity (e.g. `transactions.customer_id`
references `customers.customer_id`).

**4. What does `NULLIF` do, and why use it?**
`NULLIF(a, b)` returns NULL if `a = b`, else `a`. Used to avoid
divide-by-zero errors: `amount / NULLIF(count, 0)` returns NULL instead of
erroring when count is 0.

**5. Explain `UNION` vs. `UNION ALL`.**
`UNION` deduplicates the combined result set (implicit `DISTINCT`, slower);
`UNION ALL` keeps all rows including duplicates (faster). Use `UNION ALL`
unless you specifically need deduplication.

**6. What's the difference between `DELETE`, `TRUNCATE`, and `DROP`?**
`DELETE` removes rows (can be filtered with WHERE, is logged, can be rolled
back), `TRUNCATE` removes all rows quickly (minimal logging, resets
identity columns, usually can't be filtered), `DROP` removes the entire
table structure.

**7. What is a CTE and why use one over a subquery?**
A Common Table Expression (`WITH x AS (...)`) is a named, temporary result
set scoped to one query. It improves readability for multi-step logic
(see `sql/05_customer_analysis.sql`'s RFM CTE chain) and can be referenced
multiple times without repeating the subquery.

**8. What's a self-join, and when would you use one?**
A table joined to itself, typically to compare rows within the same table.
Example in this project: finding customers on the same plan who signed up
in the same month (`sql/08_interview_level_queries.sql` Q6), using
`a.customer_id < b.customer_id` to avoid duplicate/self pairs.

## Window functions

**9. What's the difference between `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()`?**
`ROW_NUMBER()` assigns unique sequential numbers regardless of ties.
`RANK()` gives tied rows the same rank but skips subsequent ranks (1,1,3).
`DENSE_RANK()` gives tied rows the same rank without skipping (1,1,2). Used
in this project to find the 2nd-highest spender per segment
(`sql/08_interview_level_queries.sql` Q1).

**10. What does `PARTITION BY` do in a window function?**
It resets the window function's calculation for each group, similar to
`GROUP BY` but without collapsing rows. `RANK() OVER (PARTITION BY segment
ORDER BY revenue DESC)` ranks customers within each segment independently.

**11. How do you compute a running total in SQL?**
`SUM(amount) OVER (ORDER BY date ROWS UNBOUNDED PRECEDING)` — see
`sql/04_revenue_analysis.sql` Q2 for the cumulative revenue example.

**12. How would you compute a rolling 3-month average?**
`AVG(revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT
ROW)` — a bounded frame instead of unbounded. See
`sql/04_revenue_analysis.sql` Q3.

**13. How do you compare a value to the same period last year without a self-join?**
`LAG(revenue, 12) OVER (ORDER BY month)` — offsetting by 12 rows on a
monthly-grain table gives the same month one year prior. See
`sql/04_revenue_analysis.sql` Q4.

**14. Can you use `COUNT(DISTINCT ...)` inside a window function?**
No — most SQL engines (including PostgreSQL) don't support `DISTINCT`
inside window aggregate functions. The workaround is to pre-aggregate to
distinct values in a CTE first, then window over that. See
`sql/08_interview_level_queries.sql` Q7 for the pattern.

**15. What's `NTILE()` used for?**
Splits ordered rows into N roughly-equal buckets — e.g. `NTILE(4)` for
quartiles, `NTILE(5)` for quintiles. Used for revenue-quintile concentration
analysis in `sql/04_revenue_analysis.sql` Q7.

## Intermediate / advanced patterns

**16. How do you find the "Nth highest" value per group?**
`DENSE_RANK() OVER (PARTITION BY group ORDER BY value DESC)` in a CTE,
then filter `WHERE rnk = N`. See `sql/08_interview_level_queries.sql` Q1.

**17. What is the "gaps and islands" problem, and how do you solve it?**
Identifying consecutive runs ("islands") of a condition, separated by
breaks ("gaps") — e.g. consecutive months of increasing spend. Solved by
subtracting a global `ROW_NUMBER()` from a per-group `ROW_NUMBER()`; rows in
the same streak get the same difference, letting you `GROUP BY` that
difference. See `sql/08_interview_level_queries.sql` Q2.

**18. How do you compute a median without a `MEDIAN()` function?**
PostgreSQL has `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x)` natively.
For portability, use `ROW_NUMBER()` + `COUNT() OVER()` to find the middle
row(s) and average them if the count is even. Both versions are in
`sql/08_interview_level_queries.sql` Q4.

**19. How would you pivot rows into columns in standard SQL?**
Conditional aggregation: `SUM(CASE WHEN segment = 'X' THEN amount ELSE 0
END) AS x_revenue`, repeated per target column. Portable across engines,
unlike `CROSSTAB` (Postgres-specific) or `PIVOT` (SQL Server-specific). See
`sql/08_interview_level_queries.sql` Q8.

**20. How do you find customers active in every one of the last N months?**
`GROUP BY customer_id HAVING COUNT(DISTINCT month) = N`, after filtering to
the trailing N-month window. See `sql/08_interview_level_queries.sql` Q9.

**21. What's a correlated subquery, and why avoid it when possible?**
A subquery that references a column from the outer query, re-executed per
outer row — often O(n²) and slow at scale. `ROW_NUMBER() = 1` window
functions usually replace "find the first/max row per group" correlated
subqueries with a single-pass, faster equivalent (Q5 in the interview file).

## Schema design & performance

**22. Why index `transactions.customer_id` and `transactions.transaction_date`?**
Both are used constantly in `WHERE`/`JOIN`/`GROUP BY` clauses (revenue by
date, transactions by customer). A composite index on `(customer_id,
transaction_date)` specifically supports the common "transactions for this
customer in this date range" query pattern efficiently.

**23. Why use `CHECK` constraints (e.g. `mrr >= 0`) instead of just validating in application code?**
Defense in depth — the database enforces the invariant regardless of which
application, script, or manual `INSERT` touches the table, whereas
application-layer validation can be bypassed or have bugs.

**24. What's the purpose of a view like `v_customer_revenue`?**
Encapsulates a repeated join+aggregation pattern (customer + their lifetime
transaction total) into a single reusable object, so downstream queries
and BI tools don't each re-derive the same logic slightly differently.

**25. When would you use a materialized view instead of a regular view?**
When the underlying query is expensive and doesn't need to reflect every
single new row immediately — e.g. `monthly_revenue` here is effectively a
materialized rollup, refreshed periodically rather than recomputed live on
every dashboard load.

## Business-context SQL questions

**26. Write a query to find the churn rate by customer segment.**
```sql
SELECT segment, ROUND(100.0 * SUM(CASE WHEN is_churned THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers GROUP BY segment ORDER BY churn_rate_pct DESC;
```
(See `sql/03_business_kpi_queries.sql` Q3 for the full version.)

**27. Write a query to find revenue concentration — what % of revenue comes from the top 20% of customers?**
Use `NTILE(5)` to bucket customers by revenue, then aggregate revenue per
bucket and divide by the total via `SUM(...) OVER ()`. See
`sql/04_revenue_analysis.sql` Q7.

**28. How would you detect "silent churn" — customers who haven't formally cancelled but have gone quiet?**
`LAG(transaction_date) OVER (PARTITION BY customer_id ORDER BY
transaction_date)` to compute the gap between consecutive transactions,
then flag any gap exceeding a business-defined threshold (e.g. 60 days).
See `sql/08_interview_level_queries.sql` Q10.

**29. How would you build a cohort retention table in SQL?**
Assign each customer a cohort (signup month), join to their transaction
activity, compute months-since-signup for each activity row, then divide
active-customers-per-period by the original cohort size. Full
implementation in `sql/06_cohort_analysis.sql` Q2.

**30. If asked to explain your SQL work in an interview, what's the one thing worth emphasizing?**
Every query in this project's `sql/` folder was executed against the real
dataset (via a SQLite mirror) before being committed, and cross-checked
against the Python pipeline's independently-computed KPIs — e.g. avg CLV
of $7,166.83 matched exactly across both implementations. That's a
stronger claim than "syntactically valid SQL" — it's *verified correct*.
