# Power BI Dashboard Design Specification

## Color theme

Matches the Streamlit app so the two deliverables look like one product,
not two disconnected tools.

| Role | Hex | Usage |
|---|---|---|
| Primary | `#3B82F6` | Main brand accent — headers, primary bars/lines |
| Success | `#10B981` | Positive KPIs, "healthy" status, retained/active |
| Warning | `#F59E0B` | Medium-risk indicators |
| Danger | `#EF4444` | Churned, critical risk, negative deltas |
| Neutral | `#64748B` | Axis labels, secondary text |
| Background | `#F8FAFC` | Page canvas |
| Card background | `#FFFFFF` | Visual containers, with a subtle `#E2E8F0` border |

Import as a custom theme: **View → Themes → Browse for themes**, using this JSON:

```json
{
  "name": "Finance Analytics",
  "dataColors": ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#64748B", "#06B6D4", "#F97316"],
  "background": "#F8FAFC",
  "foreground": "#0F172A",
  "tableAccent": "#3B82F6",
  "good": "#10B981",
  "neutral": "#F59E0B",
  "bad": "#EF4444"
}
```

**Typography:** Segoe UI (Power BI default) throughout — titles 16pt semibold,
KPI card values 28pt bold, axis labels 9pt regular. Avoid mixing fonts; it's
the single fastest way to make a dashboard look unpolished.

## Pages

### Page 1 — Executive Summary
**Purpose:** One glance answers "is the business healthy?" for a leadership audience.

- **Top row:** 5 KPI cards — ARR, Active Customers, Churn Rate %, Avg CLV, At-Risk MRR. Each card uses conditional-formatting font color driven by `Churn Rate Status Color` / `CLV CAC Status Color` where applicable.
- **Middle-left:** Revenue trend line chart (12mo history + forecast, if forecast values are loaded as a separate table) with dynamic title `Dynamic Title - Revenue Trend`.
- **Middle-right:** Donut chart — customer risk category mix (from `fact_churn_score[risk_category]`).
- **Bottom row:** Revenue & profit by segment (clustered bar) + cohort retention line chart.
- **Slicers (top of page, applies to all visuals):** Segment, Plan, Country, Date range.

### Page 2 — Revenue Analytics
- Monthly revenue trend (line) with MoM growth % as a secondary axis or tooltip.
- YoY comparison chart: current year vs. prior year, month-aligned (small multiples or clustered column).
- Revenue by quarter position (Q1–Q4) column chart — surfaces seasonality.
- Matrix visual: Month × Segment revenue (uses the pivot pattern from `sql/08_interview_level_queries.sql` Q8, but computed live via DAX matrix instead).

### Page 3 — Customer Analytics
- Customer count and MRR by segment (bar), by plan (donut), by industry (horizontal bar), by country (map visual using `dim_customer[country]`).
- Usage score distribution (histogram).
- **Slicers:** Segment, Plan, Industry, Country — same slicer panel as Page 1 for consistency.

### Page 4 — RFM Segmentation
- Segment size bar chart + treemap sized by `Total_Value` (monetary), colored by segment.
- Segment summary table (Avg Recency / Frequency / Monetary per segment).
- **Drill-through target:** right-click any RFM segment bar → "Drill through to Customer Detail" (Page 8) filtered to that segment.

### Page 5 — Customer Lifetime Value
- CLV distribution histogram with mean/median reference lines.
- Avg CLV by segment and by plan (bar charts side by side).
- KPI cards: Avg CLV, CLV:CAC Ratio, Payback Period.

### Page 6 — Churn Prediction
- KPI cards: At-Risk Customers, At-Risk MRR, Avg Churn Probability, Critical Risk Count.
- Churn probability distribution histogram with a reference line at the model's decision threshold.
- Risk category breakdown (stacked bar by segment).
- Table visual: at-risk customers sorted by churn probability descending, with conditional formatting (red/amber/green background) on `risk_category`.

### Page 7 — Revenue Forecasting
- Line chart: historical revenue + forecasted revenue (different line styles/colors) + confidence band (uses a min/max area chart layered behind the forecast line).
- Card: Forecast MAPE, 12-month forecast total.
- Note: forecast values must be exported from the Python pipeline (`forecast_result.forecast` + `conf_int`) to a CSV and loaded as an additional small fact table, since Power BI itself isn't running the SARIMA model.

### Page 8 — Customer Detail (drill-through target, hidden from nav)
- Single-customer view: KPI cards (MRR, CLV, tenure, churn probability, RFM segment), transaction history table, usage/NPS trend if historized.
- Set **Page → Drill through → "Keep all filters" off**, filtered field = `customer_id`, so it isolates to exactly one customer regardless of upstream page filters.

### Page 9 — KPI Dashboard (dense reference view)
- A single large table/matrix visual reproducing the full KPI list from `finance_analytics/reporting/kpi.py` (`ExecutiveKPIs`), for anyone who wants every number in one exportable table (Power BI's built-in "Export data" on the visual).

## KPI card design

Each KPI card should show three things, not just a number:
1. **The metric** (large, bold — e.g. "$13.9M")
2. **The label** (small caps, gray — e.g. "ANNUAL RECURRING REVENUE")
3. **A trend indicator** (small colored delta vs. prior period, using the
   `MoM Revenue Growth %` / `YoY Revenue Growth %` measures with an up/down
   triangle icon via conditional formatting)

## Interactive filters (slicers)

A shared, synced slicer panel (**Format → Edit interactions** to keep pages
consistent) across Pages 1–5:
- **Segment** (dropdown, multi-select)
- **Plan** (dropdown, multi-select)
- **Country** (dropdown, multi-select)
- **Signup Date** (between-slider, bound to `dim_customer[signup_date]`)

Use **Sync Slicers** (View → Sync Slicers pane) so a segment filter set on
Page 1 persists when navigating to Page 3, rather than resetting per page.

## Tooltips

Custom tooltip page (**Page 10, hidden, set as a Tooltip page in Page
Information**) showing: customer count, avg MRR, avg usage score, and churn
rate — triggered when hovering over any segment/plan bar across the report,
via **Format visual → General → Tooltips → set to the custom tooltip page**.

## Drill-through design

| From | To | Filter passed |
|---|---|---|
| Any segment/plan visual | Customer Detail (Page 8) | `segment` or `plan` |
| RFM segment bar (Page 4) | Customer Detail (Page 8) | `customer_segment` |
| At-risk customer table row (Page 6) | Customer Detail (Page 8) | `customer_id` |

Add a **"Back"** button (Insert → Buttons → Back) on Page 8 so users aren't
stuck after drilling through.

## Dynamic titles

Bind visual titles to the `Dynamic Title - Revenue Trend` and
`Dynamic Title - Churn` measures (Format visual → Title → Title text → fx →
bind to measure) so titles update automatically as slicers change, instead
of a static hardcoded string that goes stale the moment someone filters.
