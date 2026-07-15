# Case Study Questions & Solutions

Open-ended, whiteboard-style problems an interviewer might pose using this
project as the jumping-off point. Each includes a full worked solution
approach, not just a one-liner.

---

## Case Study 1: "Leadership wants to cut the at-risk list in half. How do you respond?"

**The ask:** "1,492 at-risk customers is too many for Customer Success to
handle. Can you just show us the top 750?"

**Solution approach:**
1. Clarify the actual constraint: is it CS capacity (can only call N
   customers/week) or a desire for a "cleaner" number? These need different
   fixes.
2. If it's capacity: don't just truncate the list arbitrarily — resort by
   `churn_probability` × `mrr` (expected revenue at risk, not just churn
   probability alone) so the 750 you *do* act on are the highest-value,
   highest-confidence cases, not just "flagged."
3. If it's about the flag rate itself: explain that the flagged count is
   directly a function of the F1-optimized decision threshold (currently
   tuned for recall over precision). Raising the threshold reduces the
   flagged count but *will* miss more true churners — a real trade-off, not
   a free lunch. Show the precision/recall curve at a few candidate
   thresholds so leadership makes an informed choice rather than getting an
   arbitrarily smaller list that quietly drops actual at-risk accounts.
4. Recommend against silently truncating — document whichever choice is
   made (threshold change vs. priority sort) so the reasoning survives past
   this one conversation.

---

## Case Study 2: "Revenue is up 15% year-over-year, but the CFO is worried. Why might that be?"

**Solution approach:**
1. Check *how* the 15% was achieved — new customer growth vs. expansion
   revenue (existing customers upgrading) vs. price increases. Each has a
   different risk profile.
2. Check churn concurrently — this project's own numbers show +1.88%
   trailing revenue growth *alongside* 13.12% churn. Growth can coexist
   with — and mask — a leaky-bucket problem if acquisition is compensating
   for losses rather than being additive.
3. Check revenue concentration (Pareto/quintile analysis, `sql/
   04_revenue_analysis.sql` Q7) — if growth is concentrated in a small
   number of large accounts, that's a concentration risk (losing one
   account matters a lot more) even if the aggregate number looks healthy.
4. Check margin, not just revenue — revenue growth funded by heavy
   discounting or a shift toward lower-margin segments can look great on
   the top line while eroding profitability (`Profitability Analysis`
   page).
5. Conclusion for the CFO: "up 15%" is a headline, not a diagnosis — the
   follow-up questions above determine whether it's *durable, healthy*
   growth.

---

## Case Study 3: "The churn model flags a customer as 92% likely to churn, but they've been a loyal customer for 3 years with no complaints. What do you tell the account manager?"

**Solution approach:**
1. Don't dismiss the model, but don't treat 92% as gospel either — check
   the specific feature values driving that customer's score (feature
   importance is global; this customer's individual drivers might be
   unusual, e.g. a recent drop in `usage_score` the account manager hasn't
   noticed yet, or a genuine outlier the model handles poorly).
2. Check the model's precision at this probability band — a 92% predicted
   probability doesn't mean 92% of *actual outcomes* at that score are
   churn; check calibration if this matters for high-stakes individual
   decisions (this project's model isn't explicitly calibration-checked,
   which is a fair thing to flag as a limitation).
3. Recommend the account manager treat this as "worth a proactive check-in
   call," not "this customer is definitely leaving" — the practical value
   of a churn model is triage prioritization, not individual-customer
   certainty.
4. If this pattern repeats often (long-tenured, engaged customers getting
   flagged), that's a signal worth investigating — possibly a feature
   interaction the model over-weights for long-tenure accounts specifically.

---

## Case Study 4: "Design a metric to detect if a new onboarding flow actually improves retention, using only data you already have."

**Solution approach:**
1. This is exactly what cohort analysis is for. Compare the retention curve
   (`build_retention_matrix()` / `sql/06_cohort_analysis.sql`) of cohorts
   that signed up *after* the onboarding change against cohorts from
   *before* it, at the same number of months since signup (so you're
   comparing month-3 retention to month-3 retention, not month-3 to
   month-12).
2. Watch for confounds: did anything else change at the same time
   (pricing, a marketing channel shift that changed the *type* of customer
   signing up, seasonality)? A before/after comparison without controlling
   for these can attribute someone else's effect to onboarding.
3. If possible, prefer a true A/B test (randomly assign new signups to old
   vs. new onboarding, run both concurrently) over a before/after cohort
   comparison — it eliminates the "was it onboarding or was it just
   different customers/timing" ambiguity entirely.
4. Define success concretely up front: e.g. "month-3 retention improves by
   at least 5 percentage points, sustained through month-6" — not just "the
   line looks better," which invites motivated reasoning after the fact.

---

## Case Study 5: "You have budget to acquire 500 new customers. How do you decide which segment to target?"

**Solution approach:**
1. Pull CLV by segment and by plan (`clv_by_segment()`, `clv_by_plan()`)
   alongside the segment-level gross margin (`segment_profitability()`) —
   not revenue alone.
2. Cross-reference against the estimated CAC for each channel/segment (if
   channel-level CAC data existed — flag this as a real gap in the current
   synthetic dataset, which uses one blended CAC assumption).
3. Weigh payback period, not just lifetime ratio — a segment with a great
   CLV:CAC ratio but a 24-month payback period is a very different bet for
   a cash-constrained company than a 2-month payback period segment, even
   at a similar ratio.
4. Sanity-check churn rate by segment too (`clv_by_segment()` includes
   this) — acquiring 500 customers into a segment with a 20%+ churn rate
   means budgeting for meaningful attrition of that same cohort within the
   first year, which affects the real expected return.
5. Recommend: prioritize the segment with the best combination of CLV:CAC,
   acceptable payback period, and lower churn rate — explicitly reject
   "pick whichever segment has the most total revenue today," since that
   optimizes for the wrong thing.
