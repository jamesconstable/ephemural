"""Shared test fixtures."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.config import Location, PanelSpec, PosterConfig
from ephemewall.types import DateRange


@pytest.fixture
def sydney_location() -> Location:
    return Location(latitude=-33.87, longitude=151.21, name="Sydney")


@pytest.fixture
def sydney_tz() -> ZoneInfo:
    return ZoneInfo("Australia/Sydney")


@pytest.fixture
def week_range() -> DateRange:
    return DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7))


@pytest.fixture
def year_range() -> DateRange:
    return DateRange(start=date(2025, 1, 1), end=date(2025, 12, 31))


@pytest.fixture
def sydney_week_config(
    sydney_location: Location,
    sydney_tz: ZoneInfo,
    week_range: DateRange,
) -> PosterConfig:
    return PosterConfig(
        location=sydney_location,
        timezone=sydney_tz,
        panels=[PanelSpec(date_range=week_range)],
    )
