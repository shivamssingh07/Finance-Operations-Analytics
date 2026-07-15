# Business Documentation

## Who this is for

Finance, RevOps, and Customer Success stakeholders at a subscription/SaaS
business who need a shared, defensible view of revenue health, churn risk,
and customer value — without each team maintaining its own spreadsheet
version of "the truth."

## Business context

The underlying (synthetic) business: a B2B SaaS company with four pricing
tiers (Basic $49/mo → Enterprise $999/mo), serving four customer segments
(Startup, Small Business, Mid-Market, Enterprise) across 7 countries and 8
industries. Five years of transaction history (2020–2024), 5,000 customers,
135,218 billing transactions.

## Definitions (glossary)

| Term | Definition used in this project |
|---|---|
| **MRR** | Monthly Recurring Revenue — sum of `mrr` across active (non-churned) customers |
| **ARR** | Annual Recurring Revenue — MRR × 12 |
| **Churn** | A customer whose `is_churned` flag is set; simulated as inactivity following declining usage |
| **CLV** | Customer Lifetime Value — **historical realized revenue** per customer (not a forward-looking prediction — see Technical Documentation) |
| **CAC** | Customer Acquisition Cost — a business assumption ($500), not derived from marketing spend data (none exists in this dataset) |
| **At-risk customer** | An active customer whose churn probability, per the trained model, exceeds the F1-optimized decision threshold |
| **RFM segment** | Recency/Frequency/Monetary-based customer bucket (Champions, Loyal, At Risk, Hibernating, etc.) — a marketing/CS targeting framework, distinct from the ML churn model |
| **Cohort** | All customers who signed up in the same calendar month |

## How each analysis maps to a business decision

| Analysis | Business decision it informs |
|---|---|
| Revenue forecasting | Budget planning, board reporting, hiring plans tied to revenue runway |
| Churn prediction | Who Customer Success calls this week, and how urgently |
| RFM segmentation | Which marketing campaign / offer a customer should receive |
| Cohort retention | Whether product/onboarding changes are improving retention over time (compare cohorts before/after a change) |
| CLV by segment/plan | Where to spend the next acquisition dollar |
| Profitability by segment | Whether revenue growth is also margin-healthy growth |

## Key business insights (see Executive Summary for the full write-up)

1. Churn is driven primarily by product disengagement (`usage_score` is the
   top predictor), not price or support friction — the fix is a
   usage-nudge/onboarding play, not a discounting play.
2. Revenue growth (+1.88%/mo trailing 6-month) is real but the forecast
   model expects moderation — plan hiring and spend against the forecast
   band, not the trailing growth rate extrapolated flat.
3. CLV:CAC of 14.33x overall is healthy, but blended metrics hide
   segment-level variance — Enterprise customers are worth acquiring far
   more aggressively than Startup-tier customers on a pure economics basis.
4. 34% of the active base is currently flagged at-risk under an
   F1-optimized (recall-favoring) threshold — this is a deliberate design
   choice (catch more true churners at the cost of some false positives)
   appropriate for a low-cost intervention like an outreach email, and
   should be re-tuned toward precision if the intervention is expensive
   (e.g. a account manager phone call).

## Reading the risk threshold correctly

A common business-side misreading: "1,492 at-risk customers" does **not**
mean the model predicts 1,492 customers will churn — it means 1,492
customers cross a probability threshold chosen to maximize F1 (a balance of
precision and recall), which is deliberately a "catch more true positives,
accept more false positives" choice. Pair the model's `churn_probability`
column (not just the binary flag) with judgment when prioritizing outreach.
