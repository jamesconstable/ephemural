"""Tests for meteor shower calculations."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.calc.loader import get_ephemeris
from ephemewall.calc.meteors import compute_visible_showers, load_meteor_showers
from ephemewall.calc.observer import make_observer
from ephemewall.config import Location


@pytest.fixture
def sydney_observer() -> object:
    return make_observer(Location(latitude=-33.87, longitude=151.21))


@pytest.fixture
def ephemeris() -> object:
    return get_ephemeris()


class TestMeteorShowerData:
    def test_loads_showers(self) -> None:
        showers = load_meteor_showers()
        assert len(showers) >= 10
        names = {s.name for s in showers}
        assert "Geminids" in names
        assert "Eta Aquariids" in names

    def test_shower_fields_valid(self) -> None:
        for shower in load_meteor_showers():
            assert 1 <= shower.peak_month <= 12
            assert 1 <= shower.peak_day <= 31
            assert 0 <= shower.radiant_ra_hours < 24
            assert -90 <= shower.radiant_dec_degrees <= 90
            assert shower.zhr > 0


class TestVisibleShowers:
    def test_sydney_sees_some_showers(self, sydney_observer: object, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_visible_showers(
            sydney_observer,  # type: ignore[arg-type]
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        # Sydney should see several showers — Eta Aquariids, Geminids, etc.
        assert len(events) >= 3
        assert all(e.event_type == "meteor_shower" for e in events)
