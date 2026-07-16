"""
Pure data-coercion helpers shared by the ingestion layer.

These functions are deliberately side-effect free (no database, no network,
no environment access) so they can be unit tested in isolation. Keeping the
messy real-world parsing logic here — and out of the I/O code — is what makes
the pipeline testable in CI without provisioning a database.
"""

from __future__ import annotations

from datetime import date, datetime


def to_int(value) -> int | None:
    """Coerce a value to int, rounding floats. Returns None for blank/invalid input."""
    if value in (None, ""):
        return None
    try:
        return int(round(float(value)))
    except (ValueError, TypeError):
        return None


def to_num(value) -> float | None:
    """Coerce a value to float. Returns None for blank/invalid input."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def coerce_bool(value) -> bool:
    """Interpret common truthy encodings ('1', 1, 'true', 'yes') as True."""
    return str(value).strip().lower() in {"1", "1.0", "true", "t", "yes", "y"}


def to_date(value, *formats) -> date | None:
    """Parse a date from several accepted formats, returning None on failure."""
    if value in (None, "") or str(value).strip().lower() in {"nan", "none"}:
        return None
    text = str(value).strip()
    for fmt in (formats or ("%Y-%m-%d", "%m/%d/%Y", "%Y%m%d")):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None
