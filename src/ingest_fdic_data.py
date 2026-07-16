"""
FDIC BankFind Suite Data Ingestion
-----------------------------------
Pulls institution financials and historical bank failures from the FDIC
BankFind Suite API and loads them into a Postgres database.

Data source: https://banks.data.fdic.gov/docs/
API (no key required):
    Institutions: https://banks.data.fdic.gov/api/financials  (and /institutions)
    Failures:     https://banks.data.fdic.gov/api/failures

Usage:
    python src/ingest_fdic_data.py

Requires DATABASE_URL in .env (see .env.example).
"""

import os
import sys
import time
import requests
import psycopg2
from psycopg2.extras import execute_batch
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    sys.exit("ERROR: DATABASE_URL not set. Copy .env.example to .env and fill it in.")

INSTITUTIONS_URL = "https://banks.data.fdic.gov/api/institutions"
FAILURES_URL = "https://banks.data.fdic.gov/api/failures"
PAGE_SIZE = 1000


# ── Helpers ──────────────────────────────────────────────────────────────────

def to_int(val):
    try:
        return int(round(float(val))) if val not in (None, "") else None
    except (ValueError, TypeError):
        return None


def to_num(val):
    try:
        return float(val) if val not in (None, "") else None
    except (ValueError, TypeError):
        return None


def to_date(val, fmt="%Y-%m-%d"):
    if not val:
        return None
    s = str(val)
    for f in (fmt, "%m/%d/%Y", "%Y%m%d"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


def fetch(url: str, fields: str, filters: str, offset: int) -> list[dict]:
    params = {
        "fields": fields,
        "limit": PAGE_SIZE,
        "offset": offset,
        "format": "json",
    }
    if filters:
        params["filters"] = filters
    resp = requests.get(url, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    return [row.get("data", row) for row in payload.get("data", [])]


# ── Loaders ──────────────────────────────────────────────────────────────────

INST_FIELDS = (
    "CERT,NAME,CITY,STALP,ACTIVE,ESTYMD,CHRTAGNT,BKCLASS,"
    "ASSET,DEP,NETINC,ROA,ROE,OFFICES,REPDTE"
)


def load_institutions(conn) -> int:
    print("Loading FDIC institutions...")
    total = 0
    offset = 0
    with conn.cursor() as cur:
        while True:
            rows = fetch(INSTITUTIONS_URL, INST_FIELDS, "", offset)
            if not rows:
                break

            records = []
            for r in rows:
                cert = to_int(r.get("CERT"))
                if cert is None:
                    continue
                records.append({
                    "cert":           cert,
                    "name":           r.get("NAME"),
                    "city":           r.get("CITY"),
                    "state":          r.get("STALP"),
                    "active":         str(r.get("ACTIVE")) in ("1", "1.0", "True"),
                    "established":    to_date(r.get("ESTYMD")),
                    "charter_class":  r.get("CHRTAGNT"),
                    "bank_class":     r.get("BKCLASS"),
                    "total_assets":   to_int(r.get("ASSET")),
                    "total_deposits": to_int(r.get("DEP")),
                    "net_income":     to_int(r.get("NETINC")),
                    "roa":            to_num(r.get("ROA")),
                    "roe":            to_num(r.get("ROE")),
                    "num_branches":   to_int(r.get("OFFICES")),
                    "report_date":    to_date(r.get("REPDTE")),
                })

            execute_batch(
                cur,
                """
                INSERT INTO institutions (
                    cert, name, city, state, active, established, charter_class,
                    bank_class, total_assets, total_deposits, net_income, roa, roe,
                    num_branches, report_date
                ) VALUES (
                    %(cert)s, %(name)s, %(city)s, %(state)s, %(active)s, %(established)s,
                    %(charter_class)s, %(bank_class)s, %(total_assets)s, %(total_deposits)s,
                    %(net_income)s, %(roa)s, %(roe)s, %(num_branches)s, %(report_date)s
                )
                ON CONFLICT (cert) DO UPDATE SET
                    name = EXCLUDED.name,
                    active = EXCLUDED.active,
                    total_assets = EXCLUDED.total_assets,
                    total_deposits = EXCLUDED.total_deposits,
                    net_income = EXCLUDED.net_income,
                    roa = EXCLUDED.roa,
                    roe = EXCLUDED.roe,
                    num_branches = EXCLUDED.num_branches,
                    report_date = EXCLUDED.report_date
                """,
                records,
                page_size=500,
            )
            conn.commit()
            total += len(records)
            print(f"  {total} institutions loaded...")
            offset += PAGE_SIZE
            time.sleep(0.3)
            if len(rows) < PAGE_SIZE:
                break
    return total


FAIL_FIELDS = (
    "CERT,NAME,CITYST,PSTALP,FAILDATE,RESTYPE,SAVR,QBFASSET,QBFDEP,COST,PCITY"
)


def load_failures(conn) -> int:
    print("Loading FDIC bank failures...")
    total = 0
    offset = 0
    with conn.cursor() as cur:
        while True:
            rows = fetch(FAILURES_URL, FAIL_FIELDS, "", offset)
            if not rows:
                break

            records = []
            for r in rows:
                fail_date = to_date(r.get("FAILDATE"))
                if fail_date is None:
                    continue
                records.append({
                    "cert":           to_int(r.get("CERT")),
                    "name":           r.get("NAME"),
                    "city":           r.get("PCITY") or r.get("CITYST"),
                    "state":          r.get("PSTALP"),
                    "failure_date":   fail_date,
                    "resolution":     r.get("RESTYPE"),
                    "acquirer":       r.get("SAVR"),
                    "total_assets":   to_int(r.get("QBFASSET")),
                    "total_deposits": to_int(r.get("QBFDEP")),
                    "estimated_loss": to_int(r.get("COST")),
                })

            execute_batch(
                cur,
                """
                INSERT INTO bank_failures (
                    cert, name, city, state, failure_date, resolution, acquirer,
                    total_assets, total_deposits, estimated_loss
                ) VALUES (
                    %(cert)s, %(name)s, %(city)s, %(state)s, %(failure_date)s,
                    %(resolution)s, %(acquirer)s, %(total_assets)s, %(total_deposits)s,
                    %(estimated_loss)s
                )
                """,
                records,
                page_size=500,
            )
            conn.commit()
            total += len(records)
            print(f"  {total} failures loaded...")
            offset += PAGE_SIZE
            time.sleep(0.3)
            if len(rows) < PAGE_SIZE:
                break
    return total


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("=== FDIC BankFind Ingestion ===")
    conn = psycopg2.connect(DATABASE_URL)
    try:
        # Failures table is append-only; clear before reload to avoid dupes
        with conn.cursor() as cur:
            cur.execute("TRUNCATE bank_failures RESTART IDENTITY;")
        conn.commit()

        inst_count = load_institutions(conn)
        fail_count = load_failures(conn)

        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO ingestion_log (dataset, rows_loaded, status, message) "
                "VALUES ('institutions', %s, 'success', 'OK'), "
                "('failures', %s, 'success', 'OK')",
                (inst_count, fail_count),
            )
        conn.commit()
        print(f"\n✓ Done — {inst_count:,} institutions, {fail_count:,} failures loaded.")
    except Exception as exc:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO ingestion_log (dataset, rows_loaded, status, message) "
                "VALUES ('run', 0, 'error', %s)",
                (str(exc),),
            )
        conn.commit()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
