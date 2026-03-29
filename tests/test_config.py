"""Tests for configuration dataclasses."""

from __future__ import annotations

from datetime import date

import pytest

from ephemewall.types import DateRange


class TestDateRange:
    def test_valid_range(self) -> None:
        dr = DateRange(start=date(2025, 1, 1), end=date(2025, 12, 31))
        assert dr.days == 365

    def test_single_day(self) -> None:
        dr = DateRange(start=date(2025, 6, 15), end=date(2025, 6, 15))
        assert dr.days == 1

    def test_invalid_range_raises(self) -> None:
        with pytest.raises(ValueError, match="start.*must not be after.*end"):
            DateRange(start=date(2025, 12, 31), end=date(2025, 1, 1))
