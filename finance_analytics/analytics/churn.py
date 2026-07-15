"""
Churn prediction: model training, tuning, evaluation, and inference.

Trains and compares three classifiers (Logistic Regression baseline,
Random Forest, Gradient Boosting), tunes the two ensemble models with
GridSearchCV, and selects the winner by ROC AUC on a held-out test set.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from finance_analytics.config.settings import ChurnModelConfig
from finance_analytics.processing.features import build_churn_feature_matrix
from finance_analytics.utils.exceptions import ModelTrainingError
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ModelEvalResult:
    """Evaluation metrics for a single trained classifier."""

    name: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float
    fpr: np.ndarray = field(repr=False)
    tpr: np.ndarray = field(repr=False)
    confusion: np.ndarray = field(repr=False)

    def as_dict(self) -> dict:
        return {
            "name": self.name, "accuracy": self.accuracy, "precision": self.precision,
            "recall": self.recall, "f1": self.f1, "roc_auc": self.roc_auc,
        }


@dataclass
class ChurnModelingResult:
    """Everything produced by a full churn-modeling run."""

    best_model_name: str
    best_estimator: object
    scaler: StandardScaler
    feature_names: list[str]
    evaluations: dict[str, ModelEvalResult]
    feature_importance: pd.DataFrame
    scored_customers: pd.DataFrame
    optimal_threshold: float = 0.5


def train_and_evaluate_models(
    customers: pd.DataFrame,
    as_of: pd.Timestamp,
    config: ChurnModelConfig | None = None,
) -> ChurnModelingResult:
    """
    Train Logistic Regression, Random Forest, and Gradient Boosting churn
    classifiers, tune the ensembles with grid search, and return the best
    model plus scored probabilities for the full customer base.
    """
    config = config or ChurnModelConfig()
    X, y = build_churn_feature_matrix(customers, as_of)
    feature_names = list(X.columns)

    if y.nunique() < 2:
        raise ModelTrainingError("Churn target has only one class; cannot train a classifier.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.test_size, random_state=config.random_seed, stratify=y,
    )

    scaler = StandardScaler().fit(X_train)
    X_train_s = scaler.transform(X_train)
    X_test_s = scaler.transform(X_test)

    evaluations: dict[str, ModelEvalResult] = {}
    fitted_models: dict[str, object] = {}

    # --- Baseline: Logistic Regression -----------------------------------
    logger.info("Training baseline Logistic Regression")
    logreg = LogisticRegression(max_iter=1000, random_state=config.random_seed, class_weight="balanced")
    logreg.fit(X_train_s, y_train)
    evaluations["Logistic Regression"] = _evaluate(logreg, X_test_s, y_test, "Logistic Regression")
    fitted_models["Logistic Regression"] = logreg

    # --- Random Forest (tuned) --------------------------------------------
    logger.info("Tuning Random Forest via GridSearchCV")
    rf_search = GridSearchCV(
        RandomForestClassifier(random_state=config.random_seed, class_weight="balanced"),
        param_grid=config.rf_param_grid,
        scoring=config.scoring,
        cv=config.cv_folds,
        n_jobs=-1,
    )
    rf_search.fit(X_train, y_train)  # tree ensembles don't need scaling
    logger.info("Best RF params: %s (CV %s=%.4f)", rf_search.best_params_, config.scoring, rf_search.best_score_)
    evaluations["Random Forest"] = _evaluate(rf_search.best_estimator_, X_test, y_test, "Random Forest")
    fitted_models["Random Forest"] = rf_search.best_estimator_

    # --- Gradient Boosting (tuned) -----------------------------------------
    # GradientBoostingClassifier has no built-in class_weight parameter, so
    # class imbalance (churn is the minority class) is corrected explicitly
    # via sample weights; without this the model tends to predict "retained"
    # for almost everyone and looks accurate while being practically useless.
    logger.info("Tuning Gradient Boosting via GridSearchCV (with balanced sample weights)")
    sample_weight = compute_sample_weight(class_weight="balanced", y=y_train)
    gb_search = GridSearchCV(
        GradientBoostingClassifier(random_state=config.random_seed),
        param_grid=config.gb_param_grid,
        scoring=config.scoring,
        cv=config.cv_folds,
        n_jobs=-1,
    )
    gb_search.fit(X_train, y_train, sample_weight=sample_weight)
    logger.info("Best GB params: %s (CV %s=%.4f)", gb_search.best_params_, config.scoring, gb_search.best_score_)
    evaluations["Gradient Boosting"] = _evaluate(gb_search.best_estimator_, X_test, y_test, "Gradient Boosting")
    fitted_models["Gradient Boosting"] = gb_search.best_estimator_

    best_name = max(evaluations, key=lambda k: evaluations[k].roc_auc)
    best_model = fitted_models[best_name]
    logger.info("Best churn model: %s (ROC AUC=%.4f)", best_name, evaluations[best_name].roc_auc)

    needs_scaling = best_name == "Logistic Regression"
    importance = _feature_importance(best_model, feature_names, needs_scaling)

    # A fixed 0.5 cutoff is arbitrary and, on an imbalanced target like churn
    # (~13% positive class here), often yields a classifier that never fires.
    # Instead we pick the threshold that maximizes F1 on the held-out test
    # set, which balances catching at-risk customers against alert fatigue
    # from too many false positives.
    best_test_input = X_test_s if needs_scaling else X_test
    test_proba = best_model.predict_proba(best_test_input)[:, 1]
    optimal_threshold = _find_optimal_f1_threshold(y_test, test_proba)
    logger.info("Selected F1-optimal decision threshold: %.3f (vs. naive 0.5)", optimal_threshold)

    scored = _score_all_customers(customers, X, best_model, needs_scaling, scaler, optimal_threshold)

    return ChurnModelingResult(
        best_model_name=best_name,
        best_estimator=best_model,
        scaler=scaler,
        feature_names=feature_names,
        evaluations=evaluations,
        feature_importance=importance,
        scored_customers=scored,
        optimal_threshold=optimal_threshold,
    )


def _find_optimal_f1_threshold(y_true, y_proba) -> float:
    """Return the probability threshold that maximizes F1 on (y_true, y_proba)."""
    precision, recall, thresholds = precision_recall_curve(y_true, y_proba)
    f1_scores = np.where(
        (precision + recall) > 0, 2 * precision * recall / (precision + recall + 1e-12), 0.0
    )
    # precision_recall_curve returns len(thresholds) == len(precision) - 1
    best_idx = int(np.argmax(f1_scores[:-1])) if len(thresholds) else 0
    return float(thresholds[best_idx]) if len(thresholds) else 0.5


def _evaluate(model, X_test, y_test, name: str) -> ModelEvalResult:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    fpr, tpr, _ = roc_curve(y_test, y_proba)
    return ModelEvalResult(
        name=name,
        accuracy=accuracy_score(y_test, y_pred),
        precision=precision_score(y_test, y_pred, zero_division=0),
        recall=recall_score(y_test, y_pred, zero_division=0),
        f1=f1_score(y_test, y_pred, zero_division=0),
        roc_auc=roc_auc_score(y_test, y_proba),
        fpr=fpr, tpr=tpr,
        confusion=confusion_matrix(y_test, y_pred),
    )


def _feature_importance(model, feature_names: list[str], needs_scaling: bool) -> pd.DataFrame:
    if hasattr(model, "feature_importances_"):
        values = model.feature_importances_
    elif hasattr(model, "coef_"):
        values = np.abs(model.coef_[0])
    else:  # pragma: no cover - defensive fallback
        values = np.zeros(len(feature_names))
    return (
        pd.DataFrame({"feature": feature_names, "importance": values})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def _score_all_customers(
    customers: pd.DataFrame, X: pd.DataFrame, model, needs_scaling: bool,
    scaler: StandardScaler, risk_threshold: float,
) -> pd.DataFrame:
    X_input = scaler.transform(X) if needs_scaling else X
    proba = model.predict_proba(X_input)[:, 1]

    scored = customers[["customer_id", "segment", "plan", "mrr", "is_churned"]].copy()
    scored["churn_probability"] = proba
    scored["risk_category"] = pd.cut(
        scored["churn_probability"],
        bins=[-0.01, 0.25, 0.5, 0.75, 1.0],
        labels=["Low", "Medium", "High", "Critical"],
    )
    scored["is_at_risk"] = (scored["churn_probability"] >= risk_threshold) & (scored["is_churned"] == 0)
    return scored


def save_model_artifacts(result: ChurnModelingResult, models_dir: Path) -> None:
    """Persist the winning model, scaler, and a metrics summary to disk."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(result.best_estimator, models_dir / "churn_model.joblib")
    joblib.dump(result.scaler, models_dir / "churn_scaler.joblib")
    joblib.dump(result.feature_names, models_dir / "churn_feature_names.joblib")

    metrics = {name: ev.as_dict() for name, ev in result.evaluations.items()}
    metrics["selected_model"] = result.best_model_name
    with open(models_dir / "churn_model_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    logger.info("Saved churn model artifacts to %s", models_dir)


def load_model_artifacts(models_dir: Path) -> tuple[object, StandardScaler, list[str]]:
    """Load a previously saved churn model, scaler, and feature name list."""
    models_dir = Path(models_dir)
    model = joblib.load(models_dir / "churn_model.joblib")
    scaler = joblib.load(models_dir / "churn_scaler.joblib")
    feature_names = joblib.load(models_dir / "churn_feature_names.joblib")
    return model, scaler, feature_names
