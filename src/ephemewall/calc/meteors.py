"""Meteor shower visibility calculations.

Loads a static dataset of major meteor showers and determines which are
visible at the observer's latitude during the date range.  Visibility is
checked by computing whether the shower's radiant is above the horizon
during dark hours around the peak date.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from importlib.resources import files
from zoneinfo import ZoneInfo

from skyfield.api import Star
from skyfield.jpllib import SpiceKernel
from skyfield.toposlib import GeographicPosition

from ephemewall.calc.loader import get_timescale
from ephemewall.types import DiscreteEvent, TimePoint


@dataclass(frozen=True)
class MeteorShower:
    """Static parameters for one meteor shower."""

    name: str
    iau_code: str
    peak_month: int
    peak_day: int
    active_start_month: int
    active_start_day: int
    active_end_month: int
    active_end_day: int
    radiant_ra_hours: float
    radiant_dec_degrees: float
    zhr: int


def load_meteor_showers() -> list[MeteorShower]:
    """Load meteor shower catalogue from package data."""
    data_file = files("ephemewall.data").joinpath("meteor_showers.json")
    raw = json.loads(data_file.read_text(encoding="utf-8"))
    return [MeteorShower(**entry) for entry in raw]


def compute_visible_showers(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
    min_radiant_altitude: float = 10.0,
) -> list[DiscreteEvent]:
    """Find meteor showers visible at the observer's latitude.

    For each shower whose peak falls within the date range, checks whether
    the radiant is above ``min_radiant_altitude`` degrees at local midnight.
    """
    ts = get_timescale()
    earth = ephemeris["earth"]
    location = earth + observer
    showers = load_meteor_showers()

    events: list[DiscreteEvent] = []

    for shower in showers:
        # Find the peak date(s) within the date range
        for year in range(start.year, end.year + 1):
            try:
                peak = date(year, shower.peak_month, shower.peak_day)
            except ValueError:
                continue

            if peak < start or peak > end:
                continue

            # Check radiant altitude at local midnight
            midnight_local = datetime.combine(peak, datetime.min.time(), tzinfo=tz)
            midnight_utc = midnight_local.astimezone(UTC)
            t = ts.from_datetime(midnight_utc)

            radiant = Star(
                ra_hours=shower.radiant_ra_hours,
                dec_degrees=shower.radiant_dec_degrees,
            )
            alt, _, _ = location.at(t).observe(radiant).apparent().altaz()

            if alt.degrees >= min_radiant_altitude:
                dt_local = midnight_utc.astimezone(tz)
                events.append(
                    DiscreteEvent(
                        time=TimePoint(
                            wall_clock=dt_local,
                            is_dst=bool(dt_local.dst()),
                        ),
                        event_type="meteor_shower",
                        label=f"{shower.name} (ZHR {shower.zhr})",
                        symbol="✦",
                    )
                )

    return events
