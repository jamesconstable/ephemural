"""Tests for solar calculations.

Validates sunrise/sunset times against known values.
Tolerances account for atmospheric refraction model differences.
"""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.calc.loader import get_ephemeris
from ephemewall.calc.observer import make_observer
from ephemewall.calc.solar import (
    compute_solstices_equinoxes,
    compute_twilight_bands,
)
from ephemewall.config import Location


@pytest.fixture
def sydney_observer() -> object:
    return make_observer(Location(latitude=-33.87, longitude=151.21))


@pytest.fixture
def ephemeris() -> object:
    return get_ephemeris()


class TestTwilightBands:
    def test_returns_four_bands(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        bands = compute_twilight_bands(
            sydney_observer,
            ephemeris,
            date(2025, 6, 1),
            date(2025, 6, 7),
            tz,  # type: ignore[arg-type]
        )
        assert len(bands) == 4
        assert [b.band_id for b in bands] == ["civil", "nautical", "astronomical", "night"]

    def test_each_band_has_points(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        bands = compute_twilight_bands(
            sydney_observer,
            ephemeris,
            date(2025, 6, 1),
            date(2025, 6, 7),
            tz,  # type: ignore[arg-type]
        )
        for band in bands:
            upper_count = sum(len(s.points) for s in band.upper)
            lower_count = sum(len(s.points) for s in band.lower)
            assert upper_count == 7, f"{band.band_id} upper should have 7 points"
            assert lower_count == 7, f"{band.band_id} lower should have 7 points"

    def test_sunrise_is_before_sunset(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        bands = compute_twilight_bands(
            sydney_observer,
            ephemeris,
            date(2025, 6, 15),
            date(2025, 6, 15),
            tz,  # type: ignore[arg-type]
        )
        civil = bands[0]
        sunrise = civil.lower[0].points[0].wall_clock
        sunset = civil.upper[0].points[0].wall_clock
        assert sunrise < sunset

    def test_sydney_winter_sunrise_around_7am(
        self, sydney_observer: object, ephemeris: object
    ) -> None:
        """Mid-winter Sydney sunrise should be roughly 6:50–7:10 AEST."""
        tz = ZoneInfo("Australia/Sydney")
        bands = compute_twilight_bands(
            sydney_observer,
            ephemeris,
            date(2025, 6, 21),
            date(2025, 6, 21),
            tz,  # type: ignore[arg-type]
        )
        sunrise = bands[0].lower[0].points[0].wall_clock
        assert sunrise.hour == 6 or sunrise.hour == 7
        # More specifically: around 7:00 AEST
        minutes_since_midnight = sunrise.hour * 60 + sunrise.minute
        assert 410 <= minutes_since_midnight <= 430  # 6:50–7:10

    def test_bands_nest_correctly(self, sydney_observer: object, ephemeris: object) -> None:
        """Each twilight boundary should be earlier (AM) or later (PM) than the previous."""
        tz = ZoneInfo("Australia/Sydney")
        bands = compute_twilight_bands(
            sydney_observer,
            ephemeris,
            date(2025, 6, 21),
            date(2025, 6, 21),
            tz,  # type: ignore[arg-type]
        )
        # AM: dawn times should get earlier (civil > nautical > astro > night)
        am_times = [b.lower[0].points[0].wall_clock for b in bands]
        for i in range(len(am_times) - 1):
            assert am_times[i] > am_times[i + 1], (
                f"AM band {bands[i].band_id} should be later than {bands[i + 1].band_id}"
            )

        # PM: dusk times should get later
        pm_times = [b.upper[0].points[0].wall_clock for b in bands]
        for i in range(len(pm_times) - 1):
            assert pm_times[i] < pm_times[i + 1], (
                f"PM band {bands[i].band_id} should be earlier than {bands[i + 1].band_id}"
            )


class TestSolsticesEquinoxes:
    def test_full_year_has_four_events(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_solstices_equinoxes(
            ephemeris,
            date(2025, 1, 1),
            date(2025, 12, 31),
            tz,  # type: ignore[arg-type]
        )
        assert len(events) == 4
        labels = {e.label for e in events}
        assert labels == {
            "March equinox",
            "June solstice",
            "September equinox",
            "December solstice",
        }

    def test_march_equinox_around_march_20(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_solstices_equinoxes(
            ephemeris,
            date(2025, 3, 1),
            date(2025, 3, 31),
            tz,  # type: ignore[arg-type]
        )
        assert len(events) == 1
        assert events[0].label == "March equinox"
        assert events[0].time.wall_clock.month == 3
        assert 19 <= events[0].time.wall_clock.day <= 21
