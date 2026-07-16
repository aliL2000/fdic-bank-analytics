"""Unit tests for the pure data-coercion helpers.

These run in CI with no database or network — they exercise the exact edge
cases (blanks, sentinels, malformed strings) that real API payloads throw at
the pipeline.
"""

from datetime import date

from src.transforms import coerce_bool, to_date, to_int, to_num


class TestToInt:
    def test_valid_values(self):
        assert to_int("42") == 42
        assert to_int(42.0) == 42
        assert to_int("42.7") == 43  # rounds rather than truncates

    def test_blank_values(self):
        assert to_int("") is None
        assert to_int(None) is None

    def test_invalid_values(self):
        assert to_int("abc") is None
        assert to_int("N/A") is None


class TestToNum:
    def test_valid_values(self):
        assert to_num("3.14") == 3.14
        assert to_num(10) == 10.0
        assert to_num("-2.5") == -2.5

    def test_blank_values(self):
        assert to_num("") is None
        assert to_num(None) is None

    def test_invalid_values(self):
        assert to_num("xyz") is None


class TestCoerceBool:
    def test_truthy(self):
        for value in ("1", 1, "true", "True", "YES", "t"):
            assert coerce_bool(value) is True

    def test_falsy(self):
        for value in ("0", 0, "false", "", None, "no"):
            assert coerce_bool(value) is False


class TestToDate:
    def test_iso_format(self):
        assert to_date("2024-01-15") == date(2024, 1, 15)

    def test_us_format(self):
        assert to_date("01/15/2024") == date(2024, 1, 15)

    def test_blank_and_sentinels(self):
        assert to_date("") is None
        assert to_date(None) is None
        assert to_date("nan") is None

    def test_invalid(self):
        assert to_date("not-a-date") is None
