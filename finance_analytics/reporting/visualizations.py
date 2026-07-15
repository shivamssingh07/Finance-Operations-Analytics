"""
Matplotlib/Seaborn visualization builders.

Each function builds and saves exactly one figure and returns its path, so
the pipeline (or a notebook, or the Streamlit app) can call individual
charts without re-running the whole suite.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.gridspec import GridSpec

from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

plt.style.use("seaborn-v0_8-darkgrid")
sns.set_palette("husl")


def _save(fig, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved figure: %s", path)
    return path


def plot_revenue_forecast(history: pd.Series, forecast: pd.Series, conf_int: pd.DataFrame, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(history.index, history.values, linewidth=2.5, color="#3498db", marker="o", markersize=4, label="Historical")
    ax.plot(forecast.index, forecast.values, linewidth=2.5, color="#2ecc71", marker="D", markersize=5, linestyle="--", label="Forecast")
    ax.fill_between(forecast.index, conf_int.iloc[:, 0], conf_int.iloc[:, 1], color="#2ecc71", alpha=0.2, label="95% CI")
    ax.set_title("Revenue Trend & 12-Month Forecast", fontweight="bold", fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Revenue ($)")
    ax.legend()
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")
    return _save(fig, out_path)


def plot_churn_model_comparison(evaluations: dict, out_path: Path) -> Path:
    names = list(evaluations.keys())
    metrics = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(names))
    width = 0.15
    for i, metric in enumerate(metrics):
        values = [getattr(evaluations[n], metric) for n in names]
        ax.bar(x + i * width, values, width, label=metric.upper())
    ax.set_xticks(x + width * 2)
    ax.set_xticklabels(names)
    ax.set_title("Churn Model Comparison", fontweight="bold", fontsize=14)
    ax.set_ylabel("Score")
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_path)


def plot_roc_curves(evaluations: dict, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 7))
    for name, ev in evaluations.items():
        ax.plot(ev.fpr, ev.tpr, linewidth=2.5, label=f"{name} (AUC={ev.roc_auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Random")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves - Churn Models", fontweight="bold", fontsize=14)
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    return _save(fig, out_path)


def plot_feature_importance(importance_df: pd.DataFrame, out_path: Path, top_n: int = 10) -> Path:
    top = importance_df.head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top["feature"], top["importance"], color="coral", edgecolor="black", alpha=0.85)
    ax.set_title(f"Top {top_n} Churn Predictors", fontweight="bold", fontsize=14)
    ax.set_xlabel("Feature Importance")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out_path)


def plot_confusion_matrix(confusion, model_name: str, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(5.5, 5))
    sns.heatmap(confusion, annot=True, fmt="d", cmap="Blues", ax=ax,
                xticklabels=["Retained", "Churned"], yticklabels=["Retained", "Churned"])
    ax.set_title(f"Confusion Matrix - {model_name}", fontweight="bold")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    return _save(fig, out_path)


def plot_cohort_retention_heatmap(retention_matrix: pd.DataFrame, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(14, 8))
    sns.heatmap(retention_matrix.iloc[:, :13], annot=True, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "Retention %"})
    ax.set_title("Cohort Retention Heatmap", fontweight="bold", fontsize=14)
    ax.set_xlabel("Months Since Signup")
    ax.set_ylabel("Signup Cohort")
    return _save(fig, out_path)


def plot_rfm_segments(rfm_summary: pd.DataFrame, out_path: Path) -> Path:
    counts = rfm_summary["Count"].sort_values()
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = sns.color_palette("Spectral", len(counts))
    ax.barh(counts.index, counts.values, color=colors, edgecolor="black", alpha=0.85)
    ax.set_title("RFM Customer Segments", fontweight="bold", fontsize=14)
    ax.set_xlabel("Customer Count")
    for i, v in enumerate(counts.values):
        ax.text(v, i, f" {v:,.0f}", va="center", fontweight="bold")
    return _save(fig, out_path)


def plot_clv_distribution(customers: pd.DataFrame, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(customers["clv"], bins=50, color="#9b59b6", alpha=0.75, edgecolor="black")
    ax.axvline(customers["clv"].mean(), color="red", linestyle="--", linewidth=2, label=f"Mean: ${customers['clv'].mean():,.0f}")
    ax.axvline(customers["clv"].median(), color="green", linestyle="--", linewidth=2, label=f"Median: ${customers['clv'].median():,.0f}")
    ax.set_title("Customer Lifetime Value Distribution", fontweight="bold", fontsize=14)
    ax.set_xlabel("CLV ($)")
    ax.set_ylabel("Customers")
    ax.legend()
    return _save(fig, out_path)


def plot_profitability_dashboard(profitability: pd.DataFrame, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(profitability))
    width = 0.35
    ax.bar(x - width / 2, profitability["Total_Revenue"] / 1000, width, label="Revenue ($K)", color="#3498db", edgecolor="black", alpha=0.85)
    ax.bar(x + width / 2, profitability["Gross_Profit"] / 1000, width, label="Gross Profit ($K)", color="#2ecc71", edgecolor="black", alpha=0.85)
    ax.set_xticks(x)
    ax.set_xticklabels(profitability.index, rotation=30, ha="right")
    ax.set_title("Revenue & Profit by Segment", fontweight="bold", fontsize=14)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_path)


def plot_executive_dashboard(
    ts_history: pd.Series, forecast: pd.Series, conf_int: pd.DataFrame,
    kpi_text: str, risk_dist: pd.Series, retention_curve: pd.Series,
    profitability: pd.DataFrame, rfm_counts: pd.Series, plan_clv: pd.DataFrame,
    churn_probs: pd.Series, geo_top: pd.DataFrame, cluster_summary: pd.DataFrame,
    feature_importance: pd.DataFrame, out_path: Path,
) -> Path:
    """Single-page executive dashboard combining 11 panels (mirrors the original notebook's final dashboard)."""
    fig = plt.figure(figsize=(24, 16))
    gs = GridSpec(4, 4, figure=fig, hspace=0.5, wspace=0.35)

    ax1 = fig.add_subplot(gs[0, :2])
    ax1.plot(ts_history.index, ts_history.values, linewidth=3, color="#3498db", marker="o", markersize=5, label="Historical")
    ax1.plot(forecast.index, forecast.values, linewidth=3, color="#2ecc71", marker="D", markersize=6, linestyle="--", label="Forecast")
    ax1.fill_between(forecast.index, conf_int.iloc[:, 0], conf_int.iloc[:, 1], color="#2ecc71", alpha=0.2)
    ax1.set_title("Revenue Trend & 12-Month Forecast", fontweight="bold", fontsize=13)
    ax1.legend(fontsize=9)
    ax1.grid(alpha=0.3)
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha="right")

    ax2 = fig.add_subplot(gs[0, 2:])
    ax2.axis("off")
    ax2.text(0.05, 0.5, kpi_text, transform=ax2.transAxes, fontsize=12, va="center",
              fontfamily="monospace", bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.3))

    ax3 = fig.add_subplot(gs[1, 0])
    colors_risk = ["#2ecc71", "#f39c12", "#e67e22", "#e74c3c"]
    ax3.pie(risk_dist.values, labels=risk_dist.index, autopct="%1.1f%%", colors=colors_risk[:len(risk_dist)], startangle=90)
    ax3.set_title("Customer Risk Distribution", fontweight="bold", fontsize=11)

    ax4 = fig.add_subplot(gs[1, 1])
    ax4.plot(retention_curve.index, retention_curve.values, marker="o", linewidth=3, color="#e74c3c")
    ax4.fill_between(retention_curve.index, retention_curve.values, alpha=0.3, color="#e74c3c")
    ax4.set_title("Avg Cohort Retention", fontweight="bold", fontsize=11)
    ax4.set_ylim(0, 105)

    ax5 = fig.add_subplot(gs[1, 2:])
    xp = np.arange(len(profitability))
    w = 0.35
    ax5.bar(xp - w/2, profitability["Total_Revenue"]/1000, w, label="Revenue", color="#3498db", edgecolor="black")
    ax5.bar(xp + w/2, profitability["Gross_Profit"]/1000, w, label="Profit", color="#2ecc71", edgecolor="black")
    ax5.set_xticks(xp)
    ax5.set_xticklabels(profitability.index, rotation=30, ha="right", fontsize=9)
    ax5.set_title("Revenue & Profit by Segment ($K)", fontweight="bold", fontsize=11)
    ax5.legend(fontsize=8)

    ax6 = fig.add_subplot(gs[2, 0])
    rc = rfm_counts.sort_values()
    ax6.barh(range(len(rc)), rc.values, color=sns.color_palette("Spectral", len(rc)), edgecolor="black")
    ax6.set_yticks(range(len(rc)))
    ax6.set_yticklabels(rc.index, fontsize=8)
    ax6.set_title("RFM Segments", fontweight="bold", fontsize=11)

    ax7 = fig.add_subplot(gs[2, 1])
    pc = plan_clv.sort_values("Avg_CLV", ascending=False)
    ax7.bar(range(len(pc)), pc["Avg_CLV"], color=sns.color_palette("coolwarm", len(pc)), edgecolor="black")
    ax7.set_xticks(range(len(pc)))
    ax7.set_xticklabels(pc.index, rotation=30, ha="right", fontsize=8)
    ax7.set_title("Avg CLV by Plan", fontweight="bold", fontsize=11)

    ax8 = fig.add_subplot(gs[2, 2:])
    ax8.hist(churn_probs, bins=50, color="steelblue", alpha=0.75, edgecolor="black")
    ax8.axvline(0.5, color="red", linestyle="--", linewidth=2, label="Risk Threshold")
    ax8.set_title("Churn Probability Distribution", fontweight="bold", fontsize=11)
    ax8.legend(fontsize=8)

    ax9 = fig.add_subplot(gs[3, 0])
    ax9.pie(geo_top["Total_Revenue"], labels=geo_top.index, autopct="%1.1f%%",
            colors=sns.color_palette("Set3", len(geo_top)), startangle=90)
    ax9.set_title("Revenue by Geography (Top 5)", fontweight="bold", fontsize=11)

    ax10 = fig.add_subplot(gs[3, 1])
    cv = cluster_summary.sort_values("Total_MRR")
    ax10.barh(range(len(cv)), cv["Total_MRR"], color=sns.color_palette("husl", len(cv)), edgecolor="black")
    ax10.set_yticks(range(len(cv)))
    ax10.set_yticklabels([f"C{i}" for i in cv.index], fontsize=8)
    ax10.set_title("MRR by ML Cluster", fontweight="bold", fontsize=11)

    ax11 = fig.add_subplot(gs[3, 2:])
    top_feat = feature_importance.head(10).iloc[::-1]
    ax11.barh(top_feat["feature"], top_feat["importance"], color="coral", edgecolor="black")
    ax11.set_title("Top 10 Churn Predictors", fontweight="bold", fontsize=11)

    fig.suptitle("Financial Operations Analytics — Executive Dashboard", fontsize=20, fontweight="bold", y=1.0)
    return _save(fig, out_path)
