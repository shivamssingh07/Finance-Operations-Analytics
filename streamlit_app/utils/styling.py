"""Shared CSS and small display helpers for a consistent, premium look across pages."""

from __future__ import annotations

import streamlit as st

PRIMARY = "#3B82F6"
SUCCESS = "#10B981"
WARNING = "#F59E0B"
DANGER = "#EF4444"
NEUTRAL = "#64748B"

CUSTOM_CSS = f"""
<style>
    .main {{ padding-top: 1rem; }}

    div[data-testid="stMetric"] {{
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }}
    div[data-testid="stMetricLabel"] {{
        font-weight: 600;
        color: {NEUTRAL};
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.04em;
    }}
    div[data-testid="stMetricValue"] {{
        font-size: 1.6rem;
        font-weight: 700;
        color: #0f172a;
    }}

    h1, h2, h3 {{ font-weight: 700; color: #0f172a; }}

    .section-divider {{
        margin: 1.6rem 0 1.2rem 0;
        border-top: 1px solid #e2e8f0;
    }}

    .insight-box {{
        background-color: #eff6ff;
        border-left: 4px solid {PRIMARY};
        border-radius: 6px;
        padding: 14px 18px;
        margin: 10px 0 18px 0;
    }}
    .insight-box b {{ color: #1e3a8a; }}

    .recommendation-box {{
        background-color: #ecfdf5;
        border-left: 4px solid {SUCCESS};
        border-radius: 6px;
        padding: 14px 18px;
        margin: 10px 0 18px 0;
    }}
    .recommendation-box b {{ color: #065f46; }}

    .risk-box {{
        background-color: #fef2f2;
        border-left: 4px solid {DANGER};
        border-radius: 6px;
        padding: 14px 18px;
        margin: 10px 0 18px 0;
    }}
    .risk-box b {{ color: #991b1b; }}
</style>
"""


def inject_custom_css() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def insight_box(text: str) -> None:
    st.markdown(f'<div class="insight-box"><b>💡 Insight:</b> {text}</div>', unsafe_allow_html=True)


def recommendation_box(text: str) -> None:
    st.markdown(f'<div class="recommendation-box"><b>✅ Recommendation:</b> {text}</div>', unsafe_allow_html=True)


def risk_box(text: str) -> None:
    st.markdown(f'<div class="risk-box"><b>⚠️ Risk:</b> {text}</div>', unsafe_allow_html=True)


def section_divider() -> None:
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
