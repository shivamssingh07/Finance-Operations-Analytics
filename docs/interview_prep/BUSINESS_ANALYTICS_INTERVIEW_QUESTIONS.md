# Business Analytics Interview Questions & Answers (20)

**1. What's the difference between MRR and ARR, and when do you use each?**
MRR (Monthly Recurring Revenue) is the normalized monthly subscription
revenue; ARR (Annual Recurring Revenue) is MRR × 12. MRR is better for
month-to-month operational tracking (did we grow this month?); ARR is
better for board-level/annual planning and investor conversations.

**2. What's the difference between churn rate and retention rate?**
Churn rate = % of customers lost in a period; retention rate = % of
customers kept (typically `1 - churn rate` for simple logo churn, though
revenue retention and logo retention can diverge — a company can lose many
small customers (high logo churn) while still growing revenue (positive
net revenue retention) if remaining/expanding customers offset the loss.

**3. What is CLV:CAC ratio, and what's considered "healthy"?**
Customer Lifetime Value divided by Customer Acquisition Cost. A commonly
cited rule of thumb is 3:1 or higher being healthy; below 1:1 means you're
losing money on every customer acquired. This project found 14.33x
overall — very healthy, though the report explicitly flags that a blended
ratio can hide segment-level variance worth investigating before treating
it as uniformly good news.

**4. What is payback period, and why does it matter alongside CLV:CAC?**
The time it takes for a customer's revenue to cover their acquisition
cost. Even a healthy CLV:CAC ratio can hide a cash-flow problem if payback
takes too long relative to your runway — CLV:CAC tells you if it's
profitable *eventually*; payback period tells you how long you have to
wait and fund that gap.

**5. What's the difference between logo churn and revenue churn?**
Logo churn counts customers lost regardless of size. Revenue churn
(sometimes "gross revenue churn") weights by the MRR lost. A company can
have high logo churn (losing many small accounts) but low revenue churn if
those accounts were low-value — the two metrics can tell very different
stories and both should be tracked.

**6. What is RFM segmentation, and what's it used for in practice?**
Scoring customers on Recency (how recently they engaged), Frequency (how
often), and Monetary (how much they spend), then bucketing into named
segments (Champions, At Risk, Hibernating, etc.). It's primarily a
*marketing/CS targeting* framework — deciding which customers get which
treatment — distinct from a predictive churn model, though the two are
complementary.

**7. What is cohort analysis, and why is it more informative than an aggregate retention number?**
Cohort analysis tracks groups of customers who started at the same time
(e.g. signup month) over their subsequent lifecycle, rather than a single
blended retention rate across all customers regardless of tenure. It
reveals whether retention is *improving* over time (newer cohorts retain
better than older ones — a sign product/onboarding changes are working) in
a way a single aggregate number can't.

**8. What is Customer Lifetime Value, and what are the two broad ways to compute it?**
The total value a customer generates over their relationship with the
business. Historical/realized CLV sums actual revenue to date (simple,
conservative, backward-looking — what this project uses). Predictive CLV
models (e.g. BG/NBD + Gamma-Gamma) forecast expected *future* value based
on behavioral patterns — more complex but forward-looking, useful for
acquisition decisions on brand-new customers with no history yet.

**9. How would you explain "at-risk MRR" to a non-technical stakeholder?**
"Of the customers actively paying us right now, our model flags $393K
worth of monthly revenue as being at meaningfully elevated risk of
cancelling — that's the size of the problem Customer Success should be
triaging, not a guarantee those customers will definitely leave."

**10. What's the difference between a leading indicator and a lagging indicator, with an example from this project?**
A lagging indicator confirms something has already happened (e.g. churn
itself, or last month's revenue). A leading indicator predicts it before
it happens (e.g. `usage_score` declining, which this project's model found
to be the single strongest churn predictor) — leading indicators are what
you can actually act on proactively.

**11. Why might a company with strong revenue growth still be an unhealthy business?**
Growth can mask underlying churn if new customer acquisition outpaces
losses — but if churn is high, the business is running on a "leaky
bucket," constantly needing more acquisition spend just to stay flat, and
CAC payback risk compounds. This project's approach of reporting churn
rate *alongside* growth rate (not growth in isolation) is deliberately
designed to surface this.

**12. What's the difference between gross margin and gross profit?**
Gross margin is a percentage (gross profit ÷ revenue); gross profit is a
dollar amount (revenue − cost of goods sold). A segment can have higher
gross profit but lower margin than another (high volume, lower-margin
segment) — both numbers matter and can lead to different prioritization
decisions.

**13. How would you decide where to allocate additional customer acquisition budget?**
Not on revenue volume alone — on CLV:CAC and gross margin by segment/plan/
channel, since a segment with lower revenue but higher margin and CLV can
be a better acquisition target than a larger, lower-margin one. This
project's Profitability Analysis page deliberately separates "highest
revenue" from "highest margin" segments since they aren't always the same.

**14. What questions would you ask before trusting a churn prediction model's output operationally?**
What's the model's precision/recall at the deployed threshold (how many
false alarms per true catch)? Was it validated on a genuinely held-out
period, not just cross-validated? Are the top predictive features
plausible business signals (this project: usage score, tenure) or
suspicious leakage? Is the flagged population size (1,492 here) actually
actionable for the team receiving it, or overwhelming?

**15. What is a Pareto analysis, and how does it apply to a customer base?**
Checking whether a small share of customers accounts for a
disproportionate share of value — the "80/20 rule." This project's SQL
revenue-quintile analysis (`sql/04_revenue_analysis.sql` Q7) quantifies
this directly: the top 20% of customers by revenue account for a
specific, measurable share of total revenue, which should inform account-
management prioritization.

**16. How would you set up an A/B test to validate whether a retention intervention actually works?**
Randomly split the at-risk-flagged population into a treatment group
(receives the intervention — e.g. proactive outreach) and a control group
(receives nothing), then compare actual churn rates between the two groups
over a defined follow-up window, with statistical significance testing —
not just "did the treated group's churn rate look lower," since natural
variance could explain a small difference.

**17. What's the risk of over-fitting a business strategy to a single quarter's data?**
Seasonality (this project finds a real Q4 revenue lift) and one-off events
can masquerade as durable trends. Multi-year data and cohort-based analysis
(comparing like periods, like cohorts) reduce the risk of reacting to
noise as if it were signal.

**18. How would you communicate a model's uncertainty to a non-technical audience without either overstating confidence or being uselessly vague?**
Give a concrete range instead of a single number where possible (this
project's forecast confidence intervals), state the validation method in
plain language ("tested against 6 months of real data the model never
saw"), and always pair a risk flag with what decision it's meant to
inform, so the audience knows how much weight to put on it.

**19. What's the difference between a KPI and a metric?**
Every KPI is a metric, but not every metric is a KPI — a KPI is a metric
explicitly tied to a business objective and tracked as a decision-driving
number (e.g. churn rate, ARR). A metric can be any measured quantity,
including diagnostic ones that only matter in service of understanding a
KPI (e.g. `tickets_per_month` as a diagnostic input to the churn KPI, not
a headline number itself).

**20. If leadership asks "is the business healthy?" in one sentence, how do you answer using this project's numbers?**
"Revenue is growing (+1.88%/month trailing average) with a defensible
forecast, unit economics are strong (14.33x CLV:CAC), but churn (13.12%)
is concentrated and largely predictable from product usage — meaning
there's a clear, actionable lever (proactive engagement outreach) to
improve the picture further, not just a number to passively report."
