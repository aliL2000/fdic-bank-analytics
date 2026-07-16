-- FDIC Bank Analytics Schema
-- Run once against your Postgres database to initialize tables and views.

-- ============================================================
-- Core tables
-- ============================================================

-- One row per FDIC-insured institution (current + historical)
CREATE TABLE IF NOT EXISTS institutions (
    cert            INTEGER PRIMARY KEY,   -- FDIC certificate number
    name            TEXT NOT NULL,
    city            TEXT,
    state           TEXT,
    active          BOOLEAN,               -- currently operating?
    established      DATE,
    charter_class   TEXT,                  -- N, SM, NM, SA, SB, etc.
    bank_class      TEXT,
    total_assets    BIGINT,                -- ASSET (thousands USD)
    total_deposits  BIGINT,                -- DEP  (thousands USD)
    net_income      BIGINT,                -- NETINC (thousands USD)
    roa             NUMERIC(8, 4),         -- return on assets (%)
    roe             NUMERIC(8, 4),         -- return on equity (%)
    num_branches    INTEGER,               -- OFFICES
    report_date     DATE                   -- financials as-of date
);

CREATE INDEX IF NOT EXISTS idx_inst_state   ON institutions (state);
CREATE INDEX IF NOT EXISTS idx_inst_active  ON institutions (active);
CREATE INDEX IF NOT EXISTS idx_inst_assets  ON institutions (total_assets);

-- Historical bank failures
CREATE TABLE IF NOT EXISTS bank_failures (
    id              BIGSERIAL PRIMARY KEY,
    cert            INTEGER,
    name            TEXT NOT NULL,
    city            TEXT,
    state           TEXT,
    failure_date    DATE NOT NULL,
    resolution      TEXT,                  -- e.g. "Acquisition", "Payout"
    acquirer        TEXT,
    total_assets    BIGINT,                -- QBFDEP / QBFASSET (thousands USD)
    total_deposits  BIGINT,
    estimated_loss  BIGINT                 -- COST (thousands USD)
);

CREATE INDEX IF NOT EXISTS idx_fail_state ON bank_failures (state);
CREATE INDEX IF NOT EXISTS idx_fail_date  ON bank_failures (failure_date);

CREATE TABLE IF NOT EXISTS ingestion_log (
    id           BIGSERIAL PRIMARY KEY,
    run_at       TIMESTAMPTZ DEFAULT now(),
    dataset      TEXT NOT NULL,
    rows_loaded  INTEGER NOT NULL,
    status       TEXT NOT NULL,
    message      TEXT
);

-- ============================================================
-- Analytics views
-- ============================================================

-- Industry footprint by state (active banks)
CREATE OR REPLACE VIEW v_state_footprint AS
SELECT
    state,
    COUNT(*)                                          AS bank_count,
    SUM(total_assets)                                 AS total_assets,
    SUM(total_deposits)                               AS total_deposits,
    ROUND(CAST(AVG(roa) AS NUMERIC), 4)               AS avg_roa,
    ROUND(CAST(AVG(roe) AS NUMERIC), 4)               AS avg_roe,
    SUM(num_branches)                                 AS total_branches
FROM institutions
WHERE active = TRUE AND state IS NOT NULL
GROUP BY state
ORDER BY total_assets DESC NULLS LAST;

-- Largest banks by total assets
CREATE OR REPLACE VIEW v_largest_banks AS
SELECT
    name,
    city,
    state,
    total_assets,
    total_deposits,
    roa,
    roe,
    num_branches
FROM institutions
WHERE active = TRUE
ORDER BY total_assets DESC NULLS LAST
LIMIT 50;

-- Most profitable banks (min asset size to filter noise)
CREATE OR REPLACE VIEW v_most_profitable AS
SELECT
    name,
    state,
    total_assets,
    roa,
    roe,
    net_income
FROM institutions
WHERE active = TRUE
  AND total_assets >= 1000000    -- >= $1B in assets (thousands)
  AND roa IS NOT NULL
ORDER BY roa DESC
LIMIT 50;

-- Bank failures by year
CREATE OR REPLACE VIEW v_failures_by_year AS
SELECT
    EXTRACT(YEAR FROM failure_date)::INTEGER AS failure_year,
    COUNT(*)                                 AS failure_count,
    SUM(total_assets)                        AS assets_failed,
    SUM(estimated_loss)                      AS estimated_loss
FROM bank_failures
GROUP BY 1
ORDER BY 1;

-- Failures by state
CREATE OR REPLACE VIEW v_failures_by_state AS
SELECT
    state,
    COUNT(*)              AS failure_count,
    SUM(total_assets)     AS assets_failed,
    SUM(estimated_loss)   AS estimated_loss
FROM bank_failures
WHERE state IS NOT NULL
GROUP BY state
ORDER BY failure_count DESC;
