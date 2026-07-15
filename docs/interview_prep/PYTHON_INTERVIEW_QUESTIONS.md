# Python Interview Questions & Answers (30)

Mixing core-language questions with pandas/data-analytics-specific ones,
several grounded directly in this project's code.

## Core Python

**1. What's the difference between a list and a tuple?**
Lists are mutable, tuples are immutable. Tuples are hashable (usable as
dict keys / set members) if their contents are; lists are not. Use tuples
for fixed-shape data (e.g. this project's `model_order: tuple[int, int,
int]` for ARIMA (p,d,q) — it should never be mutated).

**2. What is a dataclass, and why use one instead of a dict or plain class?**
`@dataclass` auto-generates `__init__`, `__repr__`, `__eq__` from type-
annotated fields. Versus a dict: attribute access (`result.mape`) is
typo-safe and IDE-autocompletable, unlike `result['mape']`. Versus a plain
class: far less boilerplate. Used throughout this project (`ForecastResult`,
`ChurnModelingResult`, `ExecutiveKPIs`, etc.).

**3. What does `frozen=True` do on a dataclass?**
Makes instances immutable after creation (attempting to set an attribute
raises `FrozenInstanceError`). Used for config classes (`AppConfig`,
`PathsConfig`) in this project since configuration shouldn't silently
mutate mid-run.

**4. Explain `*args` and `**kwargs`.**
`*args` collects extra positional arguments into a tuple; `**kwargs`
collects extra keyword arguments into a dict. Useful for wrapper/decorator
functions that need to pass arguments through unchanged.

**5. What's the difference between `is` and `==`?**
`is` checks object identity (same memory reference); `==` checks value
equality (calls `__eq__`). `is` is correct for `None`/`True`/`False`
checks (`if x is None`), not for comparing values.

**6. What's a generator, and why use one over a list?**
A generator yields values lazily (one at a time, via `yield`) instead of
building the full list in memory. Useful for large/streaming datasets
where materializing the whole collection would be wasteful.

**7. Explain Python's GIL (Global Interpreter Lock) at a high level.**
Only one thread executes Python bytecode at a time per process, which
limits CPU-bound multithreading. This is why CPU-heavy work (e.g. this
project's `GridSearchCV`) uses `n_jobs=-1` for multi**process**
parallelism, not just threads.

**8. What's the difference between `@staticmethod` and `@classmethod`?**
`@staticmethod` takes no implicit first argument (just a namespaced
function). `@classmethod` takes `cls` as its first argument and can access/
modify class-level state or be used as an alternate constructor.

**9. What are Python type hints, and do they affect runtime behavior?**
Type hints (`def f(x: int) -> str`) are documentation/tooling aids for
static analysis (mypy) and IDEs — they are not enforced at runtime by
default. This project uses them throughout for exactly that reason:
catching bugs before running the code, not during.

**10. What's the difference between a shallow copy and a deep copy?**
A shallow copy (`copy.copy()`) copies the outer container but references
to nested mutable objects are shared. A deep copy (`copy.deepcopy()`)
recursively copies everything. `df.copy()` in pandas defaults to a deep
copy of the data.

## Exception handling & code quality

**11. Why define custom exception classes instead of using built-in ones everywhere?**
Specific exceptions (`DataValidationError`, `ModelTrainingError` in this
project) let calling code catch and handle exactly the failure mode it
cares about, and make error messages self-documenting instead of a generic
`ValueError` that could mean anything.

**12. What's the difference between `except Exception` and a bare `except:`?**
A bare `except:` also catches `SystemExit`/`KeyboardInterrupt`, which
almost always shouldn't be silently swallowed. `except Exception` excludes
those. This project's CLI (`main.py`) uses `except Exception` deliberately
at the top-level boundary, logging the full traceback before exiting
non-zero.

**13. What does `raise ... from e` do, and why use it?**
Chains exceptions, preserving the original traceback context while raising
a new, more specific exception — useful for translating a low-level error
(e.g. `FileNotFoundError`) into a domain-specific one (`DataNotFoundError`)
without losing the original diagnostic information.

**14. Why use `logging` instead of `print()` in production code?**
`logging` supports severity levels (DEBUG/INFO/WARNING/ERROR), configurable
output destinations (console + rotating file, as in this project's
`utils/logger.py`), and can be toggled without code changes. `print()`
statements need to be manually found and removed/commented.

## pandas / data analysis

**15. What's the difference between `.loc[]` and `.iloc[]`?**
`.loc[]` selects by label (index/column name); `.iloc[]` selects by
integer position. `df.loc[df['mrr'] > 100]` filters by a boolean mask on
labels; `df.iloc[0:5]` takes the first 5 rows by position regardless of
their index labels.

**16. What does `df.copy()` protect against, and when do you need it?**
Without `.copy()`, a filtered/sliced DataFrame can be a *view* into the
original data; modifying it can trigger a `SettingWithCopyWarning` or
silently mutate the source. This project calls `.copy()` explicitly at the
start of every cleaning/transformation function to guarantee the input
DataFrame is never mutated as a side effect.

**17. What's the difference between `merge()`, `join()`, and `concat()`?**
`merge()` combines DataFrames on column values (like a SQL join).
`join()` is a convenience wrapper around `merge()` for index-based joins.
`concat()` stacks DataFrames along an axis (rows or columns) without
matching on keys.

**18. How do you handle a `SettingWithCopyWarning`?**
It signals pandas is unsure whether you're modifying a view or a copy.
Fix by using `.copy()` explicitly when you intend a new object, or `.loc[]`
for in-place assignment on the original: `df.loc[mask, 'col'] = value`.

**19. What does `groupby().agg()` let you do that `groupby().mean()` doesn't?**
`.agg()` lets you apply different aggregation functions to different
columns in one call, e.g. `df.groupby('segment').agg(revenue=('amount',
'sum'), customers=('customer_id', 'nunique'))` — used throughout this
project's `analytics/` modules.

**20. What's `pd.cut()` vs. `pd.qcut()`?**
`pd.cut()` bins values into equal-*width* intervals you specify explicitly
(used for `risk_category` bucketing on fixed probability thresholds in this
project's churn scoring). `pd.qcut()` bins into equal-*frequency*
(quantile-based) buckets — used for RFM scoring, where each R/F/M score
band should contain roughly equal numbers of customers.

**21. How do you avoid a `SettingWithCopyWarning` when adding a computed column after filtering?**
```python
df = df[df['status'] == 'Completed'].copy()   # explicit copy
df['new_col'] = df['amount'] * 1.1              # safe, operates on the copy
```

**22. What's the performance difference between `.apply()` and a vectorized operation?**
`.apply()` runs a Python function row-by-row (or column-by-column) — slow
for large data. Vectorized operations (`df['a'] + df['b']`,
`np.where(...)`) use compiled NumPy code under the hood and are typically
10-100x faster. This project uses `.apply()` only where necessary (e.g.
`_label_rfm_segment`, which has business-rule branching not easily
vectorized) and vectorized operations everywhere else.

## Testing

**23. What's the purpose of a pytest fixture?**
Reusable setup code (e.g. a small synthetic dataset) shared across test
functions, declared once and injected by name as a test argument. This
project's `conftest.py` defines a `session`-scoped `small_dataset` fixture
so the (relatively) expensive data generation only runs once per test run.

**24. What's the difference between a unit test and an integration test?**
A unit test verifies one function/module in isolation (e.g.
`test_features.py` testing `build_churn_feature_matrix` alone). An
integration test verifies multiple components working together (this
project's `test_pipeline_integration.py` runs the *entire* pipeline
end-to-end and checks real files land on disk).

**25. Why mock/stub external dependencies in tests?**
To keep tests fast, deterministic, and independent of external state (a
live database, network, or — in this project's Streamlit page validation —
a real browser/server). A stub `streamlit` module was used to test page
business logic without spinning up an actual server.

**26. What does test coverage (`pytest-cov`) actually measure, and what doesn't it tell you?**
It measures which lines of code executed during the test run — not whether
the *assertions* are meaningful. 100% coverage with weak assertions is
worse than 70% coverage with rigorous ones; this project targets 78%
coverage with tests that assert real invariants (e.g. "ROC AUC should not
be a suspicious 1.00").

## Project-specific

**27. Walk me through why your churn model's ROC AUC changed from 1.00 to 0.73.**
The original feature set included `recency_days` and `transaction_count`,
both computed from the customer's full transaction history — which by
definition stops the moment they churn. That's data leakage: the model was
trivially learning "large recency = churned" rather than predicting churn
ahead of time. Removing those features and keeping only pre-outcome
signals (usage score, NPS, support tickets, plan attributes) gave an
honest, defensible 0.73.

**28. Why did you choose an F1-optimal threshold instead of the default 0.5?**
With churn at ~13% of the base rate, a naive 0.5 cutoff caused the tuned
Gradient Boosting model to never predict the positive class (0% recall)
while still looking "87% accurate." Selecting the threshold that maximizes
F1 on held-out data balances precision and recall appropriately for an
imbalanced target, recovering 76% recall.

**29. How is your configuration system structured, and why?**
A frozen-dataclass tree (`AppConfig` → `PathsConfig`/`DataGenConfig`/
`ChurnModelConfig`/etc.), loaded via `load_config()` which merges defaults
← YAML file ← environment variables in that precedence order. This avoids
hardcoded constants scattered through the codebase and makes every
tunable parameter discoverable in one place.

**30. If you had another week, what would you improve first?**
A forward-looking probabilistic CLV model (BG/NBD + Gamma-Gamma) instead of
historical-realized CLV, and a model-monitoring/drift-detection story for
the churn classifier in production — both are called out explicitly as
known limitations in `docs/TECHNICAL_DOCUMENTATION.md` rather than
discovered for the first time in the interview.
