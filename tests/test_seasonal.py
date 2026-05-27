"""Tests for SeasonalChecker in flickr_grab.py."""

from unittest.mock import patch
from datetime import date
import pytest

from flickr_grab import SeasonalChecker


class TestNormalRange:
    """Test date ranges that don't wrap across year end."""

    @patch("flickr_grab.date")
    def test_inside_range(self, mock_date):
        mock_date.today.return_value = date(2026, 7, 15)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is True

    @patch("flickr_grab.date")
    def test_outside_range_before(self, mock_date):
        mock_date.today.return_value = date(2026, 3, 10)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is False

    @patch("flickr_grab.date")
    def test_outside_range_after(self, mock_date):
        mock_date.today.return_value = date(2026, 10, 5)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is False


class TestYearWrapping:
    """Test ranges that wrap from Dec to Jan (e.g. Christmas)."""

    @patch("flickr_grab.date")
    def test_december_in_range(self, mock_date):
        mock_date.today.return_value = date(2026, 12, 25)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("12/1", "1/6") is True

    @patch("flickr_grab.date")
    def test_january_in_range(self, mock_date):
        mock_date.today.return_value = date(2027, 1, 3)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("12/1", "1/6") is True

    @patch("flickr_grab.date")
    def test_february_out_of_range(self, mock_date):
        mock_date.today.return_value = date(2027, 2, 1)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("12/1", "1/6") is False

    @patch("flickr_grab.date")
    def test_november_out_of_range(self, mock_date):
        mock_date.today.return_value = date(2026, 11, 15)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("12/1", "1/6") is False


class TestEdgeCases:
    """Test boundary dates."""

    @patch("flickr_grab.date")
    def test_exactly_on_start(self, mock_date):
        mock_date.today.return_value = date(2026, 5, 1)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is True

    @patch("flickr_grab.date")
    def test_exactly_on_end(self, mock_date):
        mock_date.today.return_value = date(2026, 8, 31)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is True

    @patch("flickr_grab.date")
    def test_day_before_start(self, mock_date):
        mock_date.today.return_value = date(2026, 4, 30)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is False

    @patch("flickr_grab.date")
    def test_day_after_end(self, mock_date):
        mock_date.today.return_value = date(2026, 9, 1)
        mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
        assert SeasonalChecker.is_today_between("5/1", "8/31") is False


class TestParseMonthDay:
    """Test _parse_month_day parsing."""

    def test_single_digit(self):
        assert SeasonalChecker._parse_month_day("5/1") == (5, 1)

    def test_double_digit(self):
        assert SeasonalChecker._parse_month_day("12/31") == (12, 31)

    def test_leading_zero(self):
        assert SeasonalChecker._parse_month_day("05/01") == (5, 1)

    def test_invalid_format_no_slash(self):
        with pytest.raises(ValueError, match="Invalid month/day"):
            SeasonalChecker._parse_month_day("531")

    def test_invalid_month_zero(self):
        with pytest.raises(ValueError, match="Invalid month"):
            SeasonalChecker._parse_month_day("0/1")

    def test_invalid_month_13(self):
        with pytest.raises(ValueError, match="Invalid month"):
            SeasonalChecker._parse_month_day("13/1")

    def test_invalid_day_zero(self):
        with pytest.raises(ValueError, match="Invalid day"):
            SeasonalChecker._parse_month_day("1/0")

    def test_invalid_day_32(self):
        with pytest.raises(ValueError, match="Invalid day"):
            SeasonalChecker._parse_month_day("1/32")

    def test_whitespace_stripped(self):
        assert SeasonalChecker._parse_month_day("  5/1  ") == (5, 1)
