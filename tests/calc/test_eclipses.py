"""Tests for eclipse calculations."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from ephemewall.calc.eclipses import compute_eclipses
from ephemewall.calc.loader import get_ephemeris


@pytest.fixture
def ephemeris() -> object:
    return get_ephemeris()


class TestEclipses:
    def test_2026_has_eclipses(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_eclipses(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        # 2026 has at least a couple of eclipses
        assert len(events) >= 1

    def test_eclipse_events_have_correct_types(self, ephemeris: object) -> None:
        tz = ZoneInfo("Australia/Sydney")
        events = compute_eclipses(
            ephemeris,  # type: ignore[arg-type]
            date(2026, 1, 1),
            date(2026, 12, 31),
            tz,
        )
        for event in events:
            assert event.event_type.startswith("solar_") or event.event_type.startswith("lunar_")
            assert event.symbol in ("☀", "☾")
