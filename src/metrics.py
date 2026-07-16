"""
FDIC Bank Analytics — Key Metrics
----------------------------------
Runs analytical queries against the Postgres database and prints results.

Usage:
    python src/metrics.py

Requires DATABASE_URL in .env (see .env.example).
"""

import os
import sys

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    sys.exit("ERROR: DATABASE_URL not set. Copy .env.example to .env and fill it in.")

QUERIES = {
    "Top 10 States by Total Bank Assets": """
        SELECT state, bank_count, total_assets, total_deposits, avg_roa, total_branches
        FROM v_state_footprint
        LIMIT 10;
    """,

    "10 Largest Banks by Assets": """
        SELECT name, city, state, total_assets, total_deposits, roa, num_branches
        FROM v_largest_banks
        LIMIT 10;
    """,

    "Most Profitable Banks (ROA, min $1B assets)": """
        SELECT name, state, total_assets, roa, roe, net_income
        FROM v_most_profitable
        LIMIT 10;
    """,

    "Bank Failures by Year (Last 20 Years On Record)": """
        SELECT failure_year, failure_count, assets_failed, estimated_loss
        FROM v_failures_by_year
        ORDER BY failure_year DESC
        LIMIT 20;
    """,

    "Top 10 States by Bank Failures": """
        SELECT state, failure_count, assets_failed, estimated_loss
        FROM v_failures_by_state
        LIMIT 10;
    """,

    "Overall KPIs": """
        SELECT
            COUNT(*) FILTER (WHERE active)                       AS active_banks,
            COUNT(*) FILTER (WHERE NOT active)                   AS inactive_banks,
            SUM(total_assets) FILTER (WHERE active)              AS total_industry_assets,
            ROUND(CAST(AVG(roa) FILTER (WHERE active) AS NUMERIC), 4) AS avg_roa,
            ROUND(CAST(AVG(roe) FILTER (WHERE active) AS NUMERIC), 4) AS avg_roe
        FROM institutions;
    """,
}


def print_table(rows: list[dict], title: str):
    if not rows:
        print(f"\n[{title}]\nNo data found.\n")
        return

    headers = list(rows[0].keys())
    col_widths = {h: max(len(str(h)), max(len(str(r[h])) for r in rows)) for h in headers}
    row_fmt = "  ".join(f"{{:<{col_widths[h]}}}" for h in headers)
    sep = "  ".join("-" * col_widths[h] for h in headers)

    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")
    print(row_fmt.format(*headers))
    print(sep)
    for row in rows:
        print(row_fmt.format(*[str(row[h]) for h in headers]))


def main():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            for title, sql in QUERIES.items():
                cur.execute(sql)
                rows = [dict(r) for r in cur.fetchall()]
                print_table(rows, title)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
