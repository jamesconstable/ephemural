"""Tests for planetary calculations."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.calc.loader import get_ephemeris
from ephemewall.calc.observer import make_observer
from ephemewall.calc.planets import compute_planet_curves, compute_planet_discrete_events
from ephemewall.config import Location
from ephemewall.types import Planet


@pytest.fixture
def sydney_observer() -> object:
    return make_observer(Location(latitude=-33.87, longitude=151.21))


@pytest.fixture
def ephemeris() -> object:
    return get_ephemeris()


class TestPlanetCurves:
    def test_returns_three_curve_groups(self, sydney_observer: object, ephemeris: object) -> None:
        """Each planet should produce rise, set, and transit curve groups."""
        tz = ZoneInfo("Australia/Sydney")
        groups = compute_planet_curves(
            Planet.MARS,
            sydney_observer,  # type: ignore[arg-type]
            ephemeris,  # type: ignore[arg-type]
            date(2026, 6, 1),
            date(2026, 6, 7),
            tz,
        )
        assert len(groups) == 3

    def test_mars_has_daily_events(self, sydney_observer: object, ephemeris: object) -> None:
        """Mars should rise and set roughly every day."""
        tz = ZoneInfo("Australia/Sydney")
        groups = compute_planet_curves(
            Planet.MARS,
            sydney_observer,  # type: ignore[arg-type]
            ephemeris,  # type: ignore[arg-type]
            date(2026, 6, 1),
            date(2026, 6, 7),
            tz,
        )
        rise_pts = sum(len(s.points) for s in groups[0])
        set_pts = sum(len(s.points) for s in groups[1])
        transit_pts = sum(len(s.points) for s in groups[2])
        assert rise_pts >= 5
        assert set_pts >= 5
        assert transit_pts >= 5

    def test_labels_include_planet_name(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        groups = compute_planet_curves(
            Planet.VENUS,
            sydney_observer,  # type: ignore[arg-type]
            ephemeris,  # type: ignore[arg-type]
            date(2026, 6, 1),
            date(2026, 6, 7),
            tz,
        )
        labels = {seg.label for group in groups for seg in group}
        assert "Venus rise" in labels
        assert "Venus set" in labels
        assert "Venus transit" in labels

    def test_all_planets_compute_without_error(
        self, sydney_observer: object, ephemeris: object
    ) -> None:
        """Smoke test: all seven planets should compute without errors."""
        tz = ZoneInfo("Australia/Sydney")
        for planet in Planet:
            groups = compute_planet_curves(
                planet,
                sydney_observer,  # type: ignore[arg-type]
                ephemeris,  # type: ignore[arg-type]
                date(2026, 6, 1),
                date(2026, 6, 7),
                tz,
            )
            assert len(groups) == 3, f"{planet.name} should return 3 groups"


class TestPlanetDiscreteEvents:
    def test_venus_has_events_in_2026(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_planet_discrete_events(
            Planet.VENUS,
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        assert len(events) > 0
        assert all(e.event_type == "planet_event" for e in events)
