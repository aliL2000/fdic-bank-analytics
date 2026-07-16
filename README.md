# FDIC Bank Analytics

End-to-end data pipeline analyzing the U.S. banking sector using the **FDIC BankFind Suite**. Pulls institution financials and historical bank-failure records from the FDIC's public API, loads them into Postgres, and surfaces industry footprint, profitability, and failure-trend KPIs through SQL views and a Python metrics layer.

## What It Does

- Ingests every FDIC-insured institution's financials via the [BankFind Suite API](https://banks.data.fdic.gov/docs/) — no API key required
- Ingests the full historical bank-failure dataset (resolution type, acquirer, estimated loss)
- Stores both in an indexed, analytics-ready Postgres schema
- Exposes six pre-built views covering state footprint, largest/most-profitable banks, and failure trends
- Tracks every ingestion run in an audit log

## Dataset

| Source | Description | Records |
|--------|-------------|---------|
| [FDIC Institutions](https://banks.data.fdic.gov/docs/) | Assets, deposits, ROA/ROE, branches per bank | ~9,000 active + historical |
| [FDIC Failures](https://banks.data.fdic.gov/docs/) | Every insured-bank failure since 1934 | ~4,000 |

Key questions this pipeline answers:

- Which states concentrate the most banking assets and branches?
- Which banks are largest by assets and most profitable by return on assets?
- How have bank failures trended over time, and which states saw the most?
- What was the estimated cost to the deposit insurance fund per failure year?

## Quick Start

```bash
# 1. Clone and install dependencies
git clone https://github.com/aliL2000/fdic-bank-analytics.git
cd fdic-bank-analytics
pip install -r requirements.txt

# 2. Configure database
cp .env.example .env
# Edit .env and set DATABASE_URL to your Postgres connection string

# 3. Initialize schema
psql $DATABASE_URL -f schema.sql

# 4. Ingest data
python src/ingest_fdic_data.py

# 5. Run analytics
python src/metrics.py
```

## Schema

```
institutions   — One row per FDIC-insured bank (financials, branches, ROA/ROE)
bank_failures  — Historical failures (resolution, acquirer, estimated loss)
ingestion_log  — Audit trail of every data load
```

### Views

| View | Description |
|------|-------------|
| `v_state_footprint` | Bank count, assets, deposits, avg ROA/ROE, branches by state |
| `v_largest_banks` | Top 50 active banks by total assets |
| `v_most_profitable` | Top 50 banks by ROA (min $1B assets) |
| `v_failures_by_year` | Failure count, assets failed, estimated loss per year |
| `v_failures_by_state` | Failures and losses aggregated by state |

## Sample Queries

```sql
-- Banking concentration by state
SELECT state, bank_count, total_assets
FROM v_state_footprint
LIMIT 10;

-- Highest return on assets
SELECT name, state, roa, roe
FROM v_most_profitable
LIMIT 10;

-- Failure waves over time
SELECT failure_year, failure_count, estimated_loss
FROM v_failures_by_year
ORDER BY failure_year DESC;
```

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.11 | ETL orchestration |
| psycopg2 | PostgreSQL driver |
| pandas | Data shaping and exploration |
| requests | FDIC BankFind API calls |
| python-dotenv | Secret management |
| PostgreSQL | Analytical storage |

## Security

Real credentials live in `.env` (gitignored). Never commit your `DATABASE_URL`. Use `.env.example` as a template.

## Author

Ali Ladha · [github.com/aliL2000](https://github.com/aliL2000) · [linkedin.com/in/ali-hassan-ladha](https://linkedin.com/in/ali-hassan-ladha/)
