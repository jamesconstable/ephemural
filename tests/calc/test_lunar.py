"""Tests for lunar calculations."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.calc.loader import get_ephemeris
from ephemewall.calc.lunar import compute_lunar_apsides, compute_moon_curves, compute_moon_phases
from ephemewall.calc.observer import make_observer
from ephemewall.config import Location
from ephemewall.types import MoonPhase


@pytest.fixture
def sydney_observer() -> object:
    return make_observer(Location(latitude=-33.87, longitude=151.21))


@pytest.fixture
def ephemeris() -> object:
    return get_ephemeris()


class TestMoonCurves:
    def test_returns_rise_and_set_groups(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        groups = compute_moon_curves(
            sydney_observer,  # type: ignore[arg-type]
            ephemeris,  # type: ignore[arg-type]
            date(2026, 6, 1),
            date(2026, 6, 7),
            tz,
        )
        assert len(groups) == 2
        labels = {seg.label for group in groups for seg in group}
        assert "Moon rise" in labels
        assert "Moon set" in labels


class TestMoonPhases:
    def test_one_month_has_four_phases(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        phases = compute_moon_phases(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 2, 1),
            date(2026, 2, 28),
            tz,
        )
        # A lunar month is ~29.5 days; Feb should have ~4 phases
        assert len(phases) >= 3
        assert len(phases) <= 5

    def test_full_year_has_about_50_phases(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        phases = compute_moon_phases(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        # ~12.4 lunar months × 4 phases ≈ 49–50
        assert 45 <= len(phases) <= 55

    def test_phases_include_all_types(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        phases = compute_moon_phases(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        phase_types = {p.phase for p in phases}
        assert phase_types == {
            MoonPhase.NEW,
            MoonPhase.FIRST_QUARTER,
            MoonPhase.FULL,
            MoonPhase.LAST_QUARTER,
        }


class TestLunarApsides:
    def test_full_year_has_apsides(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_lunar_apsides(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        # ~13 perigees and ~13 apogees per year
        assert len(events) >= 20
        types = {e.event_type for e in events}
        assert "lunar_perigee" in types
        assert "lunar_apogee" in types
