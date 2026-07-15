-- =============================================================================
-- FINANCE ANALYTICS — DATABASE SCHEMA
-- =============================================================================
-- Target: PostgreSQL 14+ (also compatible with minor tweaks on MySQL 8+ / SQLite)
-- This schema models a normalized SaaS subscription business: one customers
-- table, one transactions table, and a materialized monthly_revenue rollup.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS finance_analytics;
SET search_path TO finance_analytics;

-- -----------------------------------------------------------------------------
-- customers: one row per customer account
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id           VARCHAR(20)     PRIMARY KEY,
    signup_date           DATE            NOT NULL,
    segment               VARCHAR(30)     NOT NULL
                           CHECK (segment IN ('Enterprise', 'Mid-Market', 'Small Business', 'Startup')),
    industry               VARCHAR(30)     NOT NULL,
    country                VARCHAR(30)     NOT NULL,
    plan                   VARCHAR(20)     NOT NULL
                           CHECK (plan IN ('Basic', 'Professional', 'Business', 'Enterprise')),
    mrr                    NUMERIC(10, 2)  NOT NULL CHECK (mrr >= 0),
    contract_length        SMALLINT        NOT NULL CHECK (contract_length IN (1, 12, 24, 36)),
    number_of_users        INTEGER         NOT NULL CHECK (number_of_users > 0),
    support_tickets        INTEGER         NOT NULL DEFAULT 0 CHECK (support_tickets >= 0),
    usage_score             SMALLINT        NOT NULL CHECK (usage_score BETWEEN 0 AND 100),
    nps_score               SMALLINT        CHECK (nps_score BETWEEN -100 AND 100),
    churn_date              DATE,
    is_churned              BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_churn_date_after_signup CHECK (churn_date IS NULL OR churn_date >= signup_date),
    CONSTRAINT chk_churn_consistency CHECK (
        (is_churned = TRUE AND churn_date IS NOT NULL) OR
        (is_churned = FALSE AND churn_date IS NULL)
    )
);

COMMENT ON TABLE customers IS 'One row per customer account (SaaS subscription business).';
COMMENT ON COLUMN customers.mrr IS 'Monthly recurring revenue at current plan, USD.';

-- -----------------------------------------------------------------------------
-- transactions: one row per billing event
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id          VARCHAR(40)     PRIMARY KEY,
    customer_id              VARCHAR(20)     NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    transaction_date          DATE            NOT NULL,
    amount                    NUMERIC(10, 2)  NOT NULL CHECK (amount > 0),
    transaction_type          VARCHAR(20)     NOT NULL
                              CHECK (transaction_type IN ('New', 'Subscription', 'Upgrade', 'Downgrade', 'Refund')),
    status                    VARCHAR(20)     NOT NULL DEFAULT 'Completed'
                              CHECK (status IN ('Completed', 'Pending', 'Failed', 'Refunded')),
    payment_method             VARCHAR(20)     NOT NULL,
    created_at                 TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE transactions IS 'One row per billing/payment event tied to a customer.';

-- -----------------------------------------------------------------------------
-- monthly_revenue: materialized monthly rollup (refreshed by ETL / view below)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS monthly_revenue (
    year_month             DATE            PRIMARY KEY,   -- first day of month
    total_revenue           NUMERIC(14, 2)  NOT NULL,
    num_transactions         INTEGER         NOT NULL,
    avg_transaction           NUMERIC(10, 2)  NOT NULL,
    unique_customers          INTEGER         NOT NULL,
    revenue_growth_pct        NUMERIC(6, 2)
);

COMMENT ON TABLE monthly_revenue IS 'Monthly revenue rollup; can be rebuilt from transactions at any time via ETL script 02.';

-- -----------------------------------------------------------------------------
-- Indexes
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_customers_segment       ON customers(segment);
CREATE INDEX IF NOT EXISTS idx_customers_plan           ON customers(plan);
CREATE INDEX IF NOT EXISTS idx_customers_country         ON customers(country);
CREATE INDEX IF NOT EXISTS idx_customers_signup_date      ON customers(signup_date);
CREATE INDEX IF NOT EXISTS idx_customers_is_churned        ON customers(is_churned);

CREATE INDEX IF NOT EXISTS idx_transactions_customer_id     ON transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date              ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_status              ON transactions(status);
-- Composite index supporting the common "revenue in date range by customer" query pattern
CREATE INDEX IF NOT EXISTS idx_transactions_customer_date         ON transactions(customer_id, transaction_date);

-- -----------------------------------------------------------------------------
-- updated_at trigger (PostgreSQL) — keeps customers.updated_at fresh on UPDATE
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_customers_updated_at ON customers;
CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();
