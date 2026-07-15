# Machine Learning Interview Questions & Answers (20)

Heavily grounded in the two real bugs this project's churn model went
through — the strongest answers you can give are ones with a concrete
story attached, and you have two.

**1. What is data leakage, and how did it show up in this project?**
Data leakage is when a model has access, directly or indirectly, to
information it wouldn't have at real prediction time — usually information
derived from the outcome itself. In this project, `recency_days` and
`transaction_count` were computed from a customer's *full* transaction
history, which stops the moment they churn. The model wasn't predicting
churn; it was rediscovering the definition of churn, producing a
suspicious 1.00 ROC AUC.

**2. How do you detect data leakage in practice?**
The biggest tell is a suspiciously perfect metric (accuracy/AUC near 1.0)
on a problem that shouldn't be that easy. Beyond that: check feature
importances for a single dominant feature, check whether any feature is
computed using data from *after* the prediction point in time, and
sanity-check whether a human expert could plausibly predict the outcome
that well from those inputs alone.

**3. Why is ROC AUC not always the right metric to optimize for?**
ROC AUC measures ranking quality across all thresholds and is
threshold-independent — useful for model *selection*, but it doesn't tell
you what happens at the threshold you'll actually deploy. This project's
Gradient Boosting model had a reasonable AUC (0.73) but 0% recall at the
default 0.5 threshold — AUC alone would have hidden that failure.

**4. Explain precision vs. recall, and how you'd choose which to prioritize.**
Precision: of predicted positives, how many are actually positive (avoids
false alarms). Recall: of actual positives, how many did you catch (avoids
missed cases). For churn prediction feeding a cheap intervention (an
automated email), favor recall — catching more true churners is worth some
false positives. For an expensive intervention (a personal account manager
call), favor precision.

**5. What's an F1 score, and why did this project use an F1-optimal threshold?**
F1 is the harmonic mean of precision and recall, balancing both. This
project selected the classification threshold that maximizes F1 on held-out
data (via `precision_recall_curve`) instead of the default 0.5 cutoff,
because 0.5 is arbitrary and — on this ~13% imbalanced churn target —
caused the model to never predict the positive class at all.

**6. How do you handle class imbalance in a classification problem?**
Options include: class-balanced sample/class weights (used here for
Gradient Boosting via `compute_sample_weight`), resampling (SMOTE,
undersampling), choosing threshold-independent metrics (AUC, PR-AUC) for
model selection, and post-hoc threshold tuning (used here) rather than
relying on the default 0.5 cutoff.

**7. Why does `GradientBoostingClassifier` not have a `class_weight` parameter like `RandomForestClassifier` does?**
Scikit-learn's `GradientBoostingClassifier` doesn't expose `class_weight`
directly (unlike `RandomForestClassifier` or `LogisticRegression`). The
workaround used in this project is passing `sample_weight` explicitly to
`.fit()`, computed via `sklearn.utils.class_weight.compute_sample_weight`.

**8. What's the difference between bagging and boosting?**
Bagging (Random Forest) trains many independent models on bootstrapped
samples and averages/votes their predictions, reducing variance. Boosting
(Gradient Boosting) trains models sequentially, each correcting the
previous model's errors, reducing bias — generally more accurate but more
prone to overfitting and slower to train, hence the need for careful
hyperparameter tuning (this project's `GridSearchCV` over depth/learning
rate/n_estimators).

**9. What does `GridSearchCV` do, and what are its trade-offs vs. `RandomizedSearchCV`?**
`GridSearchCV` exhaustively evaluates every combination in a specified
parameter grid via cross-validation — guaranteed to find the best
combination *within the grid*, but expensive as the grid grows.
`RandomizedSearchCV` samples a fixed number of random combinations —
cheaper, scales better to large search spaces, but not exhaustive. This
project uses `GridSearchCV` with deliberately modest grids (2-3 values per
hyperparameter) to keep the search tractable while still being genuine
tuning, not a single guess.

**10. What is cross-validation, and why not just use a single train/test split?**
Cross-validation splits data into k folds, training on k-1 and validating
on the held-out fold, rotating through all folds — giving a more robust
performance estimate than one split, which could be lucky/unlucky. This
project uses `cv=5` (or `cv=3` in the faster app-config variant) inside
`GridSearchCV`, plus a separate final held-out test set for the reported
metrics.

**11. Why should hyperparameter tuning use cross-validation, but the final reported metric use a separate untouched test set?**
Using the test set both for model selection *and* final evaluation leaks
information — you'd be reporting performance on data the model selection
process already "saw" indirectly. This project splits data once into
train/test up front; `GridSearchCV`'s internal CV folds only ever touch the
training portion, and the reported ROC AUC/precision/recall come from the
untouched test set.

**12. What's the difference between a parametric and a non-parametric model, with examples from this project?**
Parametric models (Logistic Regression) assume a fixed functional form
with a bounded set of parameters, regardless of data size — fast, simple,
interpretable, but limited to the relationships that form can express.
Non-parametric models (Random Forest, Gradient Boosting) can grow in
complexity with the data and capture non-linear interactions, at the cost
of interpretability and overfitting risk.

**13. Why include a Logistic Regression baseline alongside the tuned ensemble models?**
It's a fast, interpretable sanity check: if a tuned Random Forest can't
meaningfully beat a simple linear baseline, that's a signal something's
wrong (or the problem is genuinely close to linear) — and it establishes
the minimum bar the more complex models need to clear to justify their
added complexity.

**14. What is feature importance, and how is it computed differently for tree models vs. linear models?**
For tree ensembles (Random Forest, Gradient Boosting), importance reflects
how much each feature reduces impurity (e.g. Gini) across all splits where
it's used. For linear models (Logistic Regression), the absolute
coefficient magnitude (on standardized features) reflects each feature's
contribution to the decision boundary. This project's `_feature_importance`
function branches on model type to compute the right one.

**15. Why must features be scaled (`StandardScaler`) for Logistic Regression but not for Random Forest/Gradient Boosting?**
Logistic Regression's coefficients and regularization are sensitive to
feature scale — a feature with a larger numeric range can dominate purely
due to units, not signal. Tree-based models split on threshold comparisons
per feature independently, so relative scale between different features
doesn't affect the splits.

**16. What is stationarity in a time series, and why does it matter for ARIMA?**
A stationary series has constant mean/variance/autocorrelation over time.
ARIMA's autoregressive and moving-average components assume stationarity;
non-stationary series need differencing (the "I" in ARIMA) to remove
trend/seasonality before the model can fit meaningfully. This project
tests stationarity via the Augmented Dickey-Fuller test before selecting
the differencing order.

**17. How do you validate a forecasting model's accuracy honestly?**
Hold out the most recent N periods, train only on data before that window,
forecast forward, and compare against the actual held-out values (MAPE,
RMSE, etc.) — never evaluate accuracy on data the model was fit on. This
project holds out the last 6 months for exactly this reason, reporting
0.96% MAPE on genuinely unseen data.

**18. What is silhouette score, and how was it used in this project's K-Means clustering?**
Silhouette score measures how well-separated clusters are (each point's
similarity to its own cluster vs. the nearest other cluster), ranging from
-1 to 1. This project searches candidate `k` values (2-7) and picks the one
maximizing average silhouette score, rather than guessing `k` arbitrarily.

**19. Why standardize features before K-Means but not before Random Forest?**
K-Means uses Euclidean distance, which is scale-sensitive — an unscaled
feature with a large numeric range (e.g. CLV in dollars vs. usage_score
0-100) would dominate the distance calculation. Random Forest splits each
feature independently on thresholds, so scale doesn't affect its behavior
(same reasoning as Q15).

**20. If your model's performance metrics look "too good," what's your process?**
First suspicion, not celebration: check for leakage (does any feature
encode post-outcome information?), check the train/test split is genuinely
disjoint with no overlap or duplicated rows, check the target distribution
for near-trivial class separability, and sanity-check against domain
knowledge — would a human expert really predict this well from these
inputs? This project's 1.00-to-0.73 ROC AUC correction is a direct example
of following that process.
