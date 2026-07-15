"""
Synthetic SaaS financial data generator.

Produces three related tables that mimic a real subscription business:

- ``customers``    : one row per customer (firmographics, plan, churn flag)
- ``transactions``  : one row per billing event
- ``monthly_revenue``: transactions aggregated to a monthly time series

The generator is deterministic given a random seed, which keeps the whole
pipeline (and every downstream chart / metric) reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

import numpy as np
import pandas as pd

from finance_analytics.config.settings import DataGenConfig
from finance_analytics.utils.logger import get_logger

logger = get_logger(__name__)

SEGMENTS = ["Enterprise", "Mid-Market", "Small Business", "Startup"]
SEGMENT_WEIGHTS = [0.10, 0.25, 0.40, 0.25]

INDUSTRIES = [
    "Technology", "Healthcare", "Finance", "Retail",
    "Manufacturing", "Education", "Real Estate", "Other",
]
INDUSTRY_WEIGHTS = [0.25, 0.15, 0.15, 0.12, 0.10, 0.08, 0.08, 0.07]

COUNTRIES = ["USA", "UK", "Canada", "Germany", "France", "Australia", "Other"]
COUNTRY_WEIGHTS = [0.40, 0.15, 0.10, 0.10, 0.08, 0.07, 0.10]

PLANS = ["Basic", "Professional", "Business", "Enterprise"]
PLAN_WEIGHTS = [0.35, 0.30, 0.25, 0.10]
PLAN_PRICES: dict[str, int] = {
    "Basic": 49,
    "Professional": 149,
    "Business": 399,
    "Enterprise": 999,
}

PAYMENT_METHODS = ["Credit Card", "ACH", "Wire Transfer", "PayPal"]
PAYMENT_METHOD_WEIGHTS = [0.60, 0.20, 0.15, 0.05]


@dataclass
class GeneratedDataset:
    """Container for the three tables produced by the generator."""

    customers: pd.DataFrame
    transactions: pd.DataFrame
    monthly_revenue: pd.DataFrame


class SyntheticFinanceDataGenerator:
    """
    Generates a realistic, internally-consistent SaaS financial dataset.

    Example
    -------
    >>> gen = SyntheticFinanceDataGenerator(DataGenConfig(n_customers=1000))
    >>> dataset = gen.generate()
    >>> dataset.customers.shape[0]
    1000
    """

    def __init__(self, config: DataGenConfig | None = None) -> None:
        self.config = config or DataGenConfig()
        self._rng = np.random.default_rng(self.config.random_seed)
        # np.random.* (legacy global API) is used for a few calls below for
        # parity with historical output; seed it too for full determinism.
        np.random.seed(self.config.random_seed)

    def generate(self) -> GeneratedDataset:
        """Run the full generation pipeline and return all three tables."""
        logger.info(
            "Generating synthetic dataset: n_customers=%d, range=%s..%s",
            self.config.n_customers, self.config.start_date, self.config.end_date,
        )
        start = pd.to_datetime(self.config.start_date)
        end = pd.to_datetime(self.config.end_date)

        customers = self._generate_customers(start, end)
        customers, transactions = self._generate_transactions(customers, start, end)
        customers = self._enrich_customer_metrics(customers, transactions, end)
        monthly_revenue = self._aggregate_monthly_revenue(transactions)

        logger.info(
            "Generation complete: %d customers, %d transactions, %d monthly periods",
            len(customers), len(transactions), len(monthly_revenue),
        )
        return GeneratedDataset(customers, transactions, monthly_revenue)

    # ------------------------------------------------------------------
    # Step 1: customer master data
    # ------------------------------------------------------------------
    def _generate_customers(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        n = self.config.n_customers
        logger.debug("Generating %d customer master records", n)

        df = pd.DataFrame({
            "customer_id": [f"CUST_{i:06d}" for i in range(1, n + 1)],
            "signup_date": pd.to_datetime([
                start + timedelta(days=int(self._rng.integers(0, (end - start).days)))
                for _ in range(n)
            ]),
            "segment": self._rng.choice(SEGMENTS, n, p=SEGMENT_WEIGHTS),
            "industry": self._rng.choice(INDUSTRIES, n, p=INDUSTRY_WEIGHTS),
            "country": self._rng.choice(COUNTRIES, n, p=COUNTRY_WEIGHTS),
            "plan": self._rng.choice(PLANS, n, p=PLAN_WEIGHTS),
        })
        df["mrr"] = df["plan"].map(PLAN_PRICES)
        df["contract_length"] = self._rng.choice([1, 12, 24, 36], n, p=[0.30, 0.40, 0.20, 0.10])

        n_users = np.where(
            df["segment"] == "Enterprise", self._rng.integers(50, 500, n),
            np.where(
                df["segment"] == "Mid-Market", self._rng.integers(10, 50, n),
                np.where(
                    df["segment"] == "Small Business", self._rng.integers(2, 10, n),
                    self._rng.integers(1, 5, n),
                ),
            ),
        )
        df["number_of_users"] = n_users
        df["support_tickets"] = self._rng.poisson(lam=2, size=n)
        df["usage_score"] = np.clip(self._rng.normal(65, 20, n), 0, 100).astype(int)
        df["nps_score"] = np.clip(self._rng.normal(30, 40, n), -100, 100).astype(int)

        return df

    # ------------------------------------------------------------------
    # Step 2: transaction history + churn event simulation
    # ------------------------------------------------------------------
    def _generate_transactions(
        self, customers: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        logger.debug("Simulating transaction history and churn events")
        customers = customers.copy()
        customers["churn_date"] = pd.NaT
        customers["is_churned"] = 0.0

        records = []
        for idx, customer in customers.iterrows():
            signup = customer["signup_date"]
            mrr = customer["mrr"]
            usage_score = customer["usage_score"]

            # Lower product usage -> higher probability of eventually churning.
            churn_probability = max(0.05, (100 - usage_score) / 200)
            will_churn = self._rng.random() < churn_probability

            if will_churn:
                days_to_churn = int(self._rng.integers(90, 730))
                churn_date = min(signup + timedelta(days=days_to_churn), end)
            else:
                churn_date = end

            current_date = signup
            txn_num = 1
            while current_date <= churn_date and current_date <= end:
                amount = mrr * self._rng.uniform(0.90, 1.10)
                if self._rng.random() < 0.05:  # occasional upsell
                    amount *= self._rng.uniform(1.2, 1.5)

                records.append({
                    "transaction_id": f"{customer['customer_id']}_TXN_{txn_num:04d}",
                    "customer_id": customer["customer_id"],
                    "transaction_date": current_date,
                    "amount": round(float(amount), 2),
                    "transaction_type": "Subscription" if txn_num > 1 else "New",
                    "status": "Completed",
                    "payment_method": self._rng.choice(PAYMENT_METHODS, p=PAYMENT_METHOD_WEIGHTS),
                })
                current_date = current_date + pd.DateOffset(months=1)
                txn_num += 1

            if will_churn and churn_date < end:
                customers.loc[idx, "churn_date"] = churn_date
                customers.loc[idx, "is_churned"] = 1.0

        transactions = pd.DataFrame(records)
        logger.debug("Simulated %d transactions", len(transactions))
        return customers, transactions

    # ------------------------------------------------------------------
    # Step 3: derived customer-level metrics (lifetime, CLV, RFM inputs)
    # ------------------------------------------------------------------
    def _enrich_customer_metrics(
        self, customers: pd.DataFrame, transactions: pd.DataFrame, end: pd.Timestamp
    ) -> pd.DataFrame:
        logger.debug("Enriching customer records with lifetime/CLV/RFM fields")
        customers = customers.copy()

        customers["lifetime_months"] = (
            (customers["churn_date"].fillna(end) - customers["signup_date"]).dt.days / 30
        ).round(1)

        rev = transactions.groupby("customer_id")["amount"].sum().rename("total_revenue")
        last_txn = transactions.groupby("customer_id")["transaction_date"].max().rename("last_transaction_date")
        txn_count = transactions.groupby("customer_id").size().rename("transaction_count")
        avg_txn = transactions.groupby("customer_id")["amount"].mean().rename("avg_transaction_value")

        customers = (
            customers.merge(rev, on="customer_id", how="left")
            .merge(last_txn, on="customer_id", how="left")
            .merge(txn_count, on="customer_id", how="left")
            .merge(avg_txn, on="customer_id", how="left")
        )
        customers["clv"] = customers["total_revenue"]
        customers["recency_days"] = (end - customers["last_transaction_date"]).dt.days
        customers["cohort_month"] = customers["signup_date"].dt.to_period("M").astype(str)

        return customers

    # ------------------------------------------------------------------
    # Step 4: monthly revenue time series
    # ------------------------------------------------------------------
    @staticmethod
    def _aggregate_monthly_revenue(transactions: pd.DataFrame) -> pd.DataFrame:
        txns = transactions.copy()
        txns["year_month"] = txns["transaction_date"].dt.to_period("M")

        monthly = txns.groupby("year_month").agg(
            total_revenue=("amount", "sum"),
            num_transactions=("amount", "count"),
            avg_transaction=("amount", "mean"),
            unique_customers=("customer_id", "nunique"),
        ).reset_index()

        monthly["year_month"] = monthly["year_month"].dt.to_timestamp()
        monthly["revenue_growth"] = monthly["total_revenue"].pct_change() * 100
        monthly["month"] = monthly["year_month"].dt.month
        monthly["quarter"] = monthly["year_month"].dt.quarter
        monthly["is_q4"] = (monthly["quarter"] == 4).astype(int)
        return monthly
