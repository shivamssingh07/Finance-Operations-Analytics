# LinkedIn Materials

## LinkedIn "Projects" section description

**Finance Operations Analytics — End-to-End SaaS Business Intelligence**

Built a full-stack financial analytics solution for a simulated 5,000-
customer SaaS business: revenue forecasting (SARIMA, 0.96% MAPE), churn
prediction (Gradient Boosting, 0.73 ROC AUC), RFM segmentation, cohort
retention, and CLV analysis — delivered as a tested Python package, a
10-page Streamlit dashboard, a full SQL analytics layer, and a Power BI
build guide.

Along the way, found and fixed two real modeling bugs: a data-leakage issue
that had produced a suspicious 1.00 ROC AUC, and a class-imbalance issue
causing a 0%-recall churn model. Documented both transparently as part of
the deliverable, because that's what defensible analysis looks like under
scrutiny — not a project with zero visible mistakes, but one where mistakes
were caught and fixed.

**Stack:** Python (pandas, scikit-learn, statsmodels), SQL (PostgreSQL),
Streamlit, Plotly, Power BI / DAX, pytest.

🔗 GitHub: [add your repo link]

---

## LinkedIn showcase post (ready to publish)

I spent the last few weeks turning a single messy analytics notebook into a
production-style financial analytics project — and the most useful part
wasn't the dashboards. It was the two bugs I found along the way.

**Bug #1:** My original churn model scored a suspicious 1.00 ROC AUC.
Turned out the feature set included "days since last transaction" — which
is basically just a restatement of "has this customer already churned."
Classic data leakage. Removed it, rebuilt the feature set around actual
leading indicators (usage score, NPS, support tickets), and got an honest
0.73 ROC AUC. Less impressive number, much more real model.

**Bug #2:** After fixing the leakage, my tuned Gradient Boosting classifier
had 0% recall. Zero. It never once predicted "this customer will churn" —
because churn is only ~13% of the base rate, and a naive 0.5 probability
threshold just predicted the majority class every time. Fixed it with
class-balanced sample weights and an F1-optimized threshold instead of the
default cutoff. Recall went from 0% to 76%.

Neither bug was hard to fix. Both were easy to miss if I'd just looked at
"accuracy" and moved on.

The rest of the project: SARIMA revenue forecasting (0.96% MAPE on a real
holdout), RFM segmentation, cohort retention analysis, CLV modeling, a
10-page Streamlit dashboard, a full SQL layer, and a Power BI build guide —
all built on top of a properly tested (47 tests) Python package instead of
a single notebook.

Full writeup + code: [GitHub link]

#DataAnalytics #MachineLearning #Python #SQL #PowerBI #Portfolio
