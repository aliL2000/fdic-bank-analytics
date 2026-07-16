# Analysis Notes — FDIC Bank Analytics

This document explains the analytical questions the pipeline answers, the schema
design behind them, and the caveats specific to FDIC regulatory data.

## The questions

1. **Where is the banking industry concentrated?**
   `v_state_footprint` rolls up active-institution count, total assets, deposits,
   branches, and average profitability by state. It answers "where are the banks
   and the money" in one aggregation.

2. **Who is largest, and who is most profitable?**
   These are different questions. `v_largest_banks` ranks by total assets;
   `v_most_profitable` ranks by return on assets (ROA) with a $1B asset floor so
   a tiny bank with a freak quarter doesn't top the list. Scale and efficiency
   rarely coincide.

3. **How have bank failures trended?**
   `v_failures_by_year` and `v_failures_by_state` aggregate the full historical
   failure record — count, assets failed, and estimated cost to the insurance
   fund. This is where the 2008–2010 crisis and the 2023 regional-bank episode
   show up as clear spikes.

## Design decisions

- **Two fact tables, one grain each.** `institutions` is current-state (one row
  per active/inactive bank); `bank_failures` is event-grained (one row per
  failure). Keeping them separate avoids conflating a bank's present financials
  with a historical failure event.
- **Truncate-and-reload for failures.** The failures dataset is small and
  append-only at the source, so the ingest truncates and reloads it each run to
  stay a clean mirror — while `institutions` uses upsert to preserve history.
- **Assets/deposits stored in thousands.** The FDIC reports dollar figures in
  thousands; the schema preserves that unit (documented in column comments)
  rather than silently multiplying, so numbers reconcile against FDIC reports.
- **Null-safe coercion.** Regulatory extracts carry blanks and sentinel values;
  `src/transforms.py` converts them to `None` so aggregates aren't corrupted.

## Caveats

- **ROA/ROE are point-in-time.** They reflect the latest reporting period, not a
  trailing average, so a single strong or weak quarter can move a bank's rank.
- **"Failure" has nuance.** Assisted mergers, payouts, and acquisitions are all in
  the failures table under different `resolution` types; counting them together
  overstates outright collapses.
- **Charter class vs bank class.** The FDIC carries several classification fields
  that overlap; the schema keeps both (`charter_class`, `bank_class`) rather than
  forcing a single lossy label.
