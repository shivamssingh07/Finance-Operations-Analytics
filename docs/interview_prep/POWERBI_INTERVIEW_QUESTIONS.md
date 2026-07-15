# Power BI Interview Questions & Answers (20)

Grounded in this project's `powerbi/` build guide — you built this model
even without opening Power BI Desktop, so you can speak to the *design*
decisions concretely.

**1. What's the difference between a star schema and a snowflake schema?**
A star schema has dimension tables joined directly to a central fact table
with no further normalization. A snowflake schema normalizes dimensions
further into sub-dimensions. This project uses a star schema (see
`powerbi/README.md`) — `dim_customer`, `dim_date`, `dim_plan` join directly
to `fact_transactions` — deliberately, since Power BI's VertiPaq engine and
DAX are optimized for star schemas; snowflaking adds join complexity for
little benefit at this data volume.

**2. Why use a separate `dim_date` table instead of just using dates from the fact table?**
A dedicated date table enables time-intelligence DAX functions
(`SAMEPERIODLASTYEAR`, `TOTALYTD`, `DATEADD`) which require a table marked
as a Date Table with a contiguous, complete date range — not just the
dates that happen to appear in transactions.

**3. What's the difference between a calculated column and a measure?**
A calculated column is computed row-by-row at data-refresh time and stored
in the model (uses memory, static until refresh). A measure is computed
dynamically at query time based on the current filter context (e.g. slicer
selections) — used for nearly everything in `powerbi/dax_measures.dax`
since KPIs need to respond to filters, not be frozen at load time.

**4. Explain filter context vs. row context in DAX.**
Row context is "which row am I currently evaluating" (relevant in
calculated columns and iterator functions like `SUMX`). Filter context is
"which filters are currently applied" (from slicers, visual axes, or
`CALCULATE`). `CALCULATE` is the function that modifies filter context —
it's the single most important DAX function to understand deeply.

**5. What does `CALCULATE` do, and why is nearly every measure in this project built on it?**
`CALCULATE(expression, filter1, filter2, ...)` evaluates an expression
under a modified filter context. E.g. `Current MRR` in this project is
`CALCULATE(SUM(mrr), is_churned = FALSE)` — it overrides whatever segment/
plan filters are active with an *additional* filter on churn status.

**6. What's the difference between `SUM()` and `SUMX()`?**
`SUM()` aggregates a single column directly. `SUMX()` is an iterator: it
evaluates an expression row-by-row (in row context) then sums the results
— needed when the calculation itself requires row-level logic, e.g.
`AVERAGEX(dim_customer, dim_customer[lifetime_months])` in this project's
`Avg Customer Lifetime` measure.

**7. What does `ALL()` do inside `CALCULATE`?**
Removes filters on the specified table/column, letting you compute a value
"ignoring" a filter that's otherwise active — e.g. `% of Total Revenue`
type measures divide a filtered value by an `ALL()`-unfiltered total.

**8. What's the difference between `USERELATIONSHIP` and a normal active relationship?**
A table can have multiple relationships to another table, but only one can
be "active" (used automatically). `USERELATIONSHIP` activates a specific
inactive relationship for just that one measure's calculation — used in
this project's `New Customers (Period)` measure, which needs to filter by
`signup_date` rather than the default active `transaction_date`
relationship.

**9. When would you use bidirectional cross-filtering, and why did this project avoid it?**
Bidirectional filtering lets a filter on either side of a relationship
propagate to the other. It's needed for many-to-many scenarios, but
overusing it creates ambiguous filter paths and can silently break other
measures. This project's data model documentation explicitly notes every
relationship is single-direction because every fact is already reachable
from every dimension without it.

**10. What's a drill-through page, and how is it different from a bookmark?**
A drill-through page is a filtered detail view reached by right-clicking a
data point (auto-filtered to that context, e.g. one customer). A bookmark
captures a specific state of visuals/filters/page for one-click navigation
back to a saved view — different mechanisms for different purposes.
`powerbi/dashboard_design.md` specifies drill-through from RFM segments and
at-risk customer rows to a dedicated Customer Detail page.

**11. What's a custom tooltip page?**
A hidden report page, sized for tooltip display and set as a visual's
tooltip in Format → Tooltips, shown on hover instead of the default
single-value tooltip — used in this project to show customer count, avg
MRR, and churn rate on hover over any segment bar.

**12. How do you make a visual's title dynamic based on filter selections?**
Bind the title to a measure (Format visual → Title → fx) instead of static
text — e.g. this project's `Dynamic Title - Churn` measure concatenates the
current churn rate and customer counts directly into the title string,
updating automatically as slicers change.

**13. What's the difference between a slicer and a filter pane filter?**
A slicer is a visible on-canvas control end-users interact with directly.
A filter pane filter is configured by the report author and can be locked/
hidden from end-users. Both apply filter context identically under the
hood.

**14. What does "Sync Slicers" do, and when is it useful?**
Makes a slicer's selection apply across multiple pages instead of
resetting per-page — used in this project so a Segment/Plan/Country filter
set on the Executive Summary page persists when navigating to Customer
Analytics.

**15. What's the difference between Import mode and DirectQuery in Power BI?**
Import mode loads a compressed copy of the data into Power BI's in-memory
VertiPaq engine (fast, but requires scheduled refresh for new data).
DirectQuery sends live queries to the source on every interaction (always
current, but slower and limited in DAX capability). This project's CSV-
based model uses Import mode, appropriate for a dataset this size.

**16. How would you model a many-to-many relationship, e.g. if a customer could belong to multiple segments?**
Via a bridge/junction table between the two dimensions, since Power BI
relationships are natively 1-to-many. This project avoids the need since
`segment` is a single attribute per customer, but it's a common follow-up
question worth having a ready answer for.

**17. What's the purpose of the `SWITCH(TRUE(), ...)` pattern seen in this project's DAX?**
A readable way to express multi-branch conditional logic (like an if/elif
chain) inside a measure — e.g. `Churn Rate Status Color` returns red/amber/
green based on which threshold the churn rate crosses, evaluated top to
bottom until a condition is TRUE.

**18. How do you optimize a slow Power BI report?**
Prefer star schema over flat/snowflake models, minimize calculated columns
in favor of measures, avoid excessive bidirectional relationships, reduce
cardinality of high-cardinality columns where possible (e.g. don't import
a full-precision timestamp column if daily grain suffices), and use
Performance Analyzer to identify which specific visual/DAX query is slow.

**19. What's the difference between a KPI card, a card visual, and a gauge?**
A basic card shows a single value. A KPI visual shows a value plus a trend
against a target with a status indicator. A gauge shows a value against a
min/max range with a target line — better suited to "how close to goal"
metrics than trend-over-time ones.

**20. How would you explain this project's data model to a stakeholder who isn't technical?**
"There's one central table of every payment ever made, and it connects out
to a table describing each customer and a table describing each date — so
you can slice total revenue by any combination of customer segment, plan,
country, or time period, and the numbers always stay consistent because
they all trace back to the same underlying payments."
