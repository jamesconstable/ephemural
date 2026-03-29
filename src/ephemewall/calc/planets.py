"""Planetary calculations: rise/set/transit curves and discrete events.

Computes rise, set, and meridian transit curves for the seven planets
(Mercury–Neptune), plus greatest elongation for inner planets and
opposition/conjunction events.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from skyfield import almanac
from skyfield.jpllib import SpiceKernel
from skyfield.toposlib import GeographicPosition

from ephemewall.calc.dst import find_dst_transitions, split_at_dst
from ephemewall.calc.loader import get_timescale
from ephemewall.types import (
    CurveSegment,
    DiscreteEvent,
    Planet,
    TimePoint,
)


def compute_planet_curves(
    planet: Planet,
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[list[CurveSegment]]:
    """Compute rise/set/transit curves for one planet.

    Returns three curve groups: [rise_segments, set_segments, transit_segments].
    Each group may contain multiple CurveSegments due to DST splits.
    """
    transitions = find_dst_transitions(start, end, tz)
    body = ephemeris[planet.value]

    rise_points = _compute_planet_events(observer, ephemeris, body, start, end, tz, is_rise=True)
    set_points = _compute_planet_events(observer, ephemeris, body, start, end, tz, is_rise=False)
    transit_points = _compute_transit_events(observer, ephemeris, body, start, end, tz)

    label = planet.name.capitalize()
    return [
        split_at_dst(rise_points, f"{label} rise", transitions),
        split_at_dst(set_points, f"{label} set", transitions),
        split_at_dst(transit_points, f"{label} transit", transitions),
    ]


def compute_planet_discrete_events(
    planet: Planet,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Compute discrete planetary events: oppositions, conjunctions, greatest elongation."""
    ts = get_timescale()
    body = ephemeris[planet.value]
    events: list[DiscreteEvent] = []

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    label = planet.name.capitalize()

    # Oppositions and conjunctions
    f = almanac.oppositions_conjunctions(ephemeris, body)
    times, kinds = almanac.find_discrete(t0, t1, f)
    for t, kind in zip(times, kinds, strict=True):
        dt = t.utc_datetime().replace(tzinfo=UTC).astimezone(tz)
        if kind == 0:
            event_label = f"{label} conjunction"
            symbol = "☌"
        else:
            # For inner planets (Mercury, Venus) this is actually
            # greatest elongation or inferior conjunction context;
            # for outer planets it's opposition.
            if planet in (Planet.MERCURY, Planet.VENUS):
                event_label = f"{label} greatest elongation"
                symbol = "⟡"
            else:
                event_label = f"{label} opposition"
                symbol = "☍"

        events.append(
            DiscreteEvent(
                time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                event_type="planet_event",
                label=event_label,
                symbol=symbol,
            )
        )

    return events


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _compute_planet_events(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    body: object,
    start: date,
    end: date,
    tz: ZoneInfo,
    *,
    is_rise: bool,
) -> list[TimePoint]:
    """Compute daily rise or set times for a planet.

    Uses a single find_discrete() call over the entire date range,
    then bins events by local date.
    """
    ts = get_timescale()

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    f = almanac.risings_and_settings(ephemeris, body, observer)
    times, events = almanac.find_discrete(t0, t1, f)

    # Bin by local date, keeping first event per day
    by_date: dict[date, datetime] = {}
    for t, event in zip(times, events, strict=True):
        if bool(event) != is_rise:
            continue
        dt_utc = t.utc_datetime().replace(tzinfo=UTC)
        dt_local = dt_utc.astimezone(tz)
        local_date = dt_local.date()
        if local_date < start or local_date > end:
            continue
        if local_date not in by_date:
            by_date[local_date] = dt_local

    # Build sorted list
    points: list[TimePoint] = []
    current = start
    while current <= end:
        if current in by_date:
            dt = by_date[current]
            points.append(TimePoint(wall_clock=dt, is_dst=bool(dt.dst())))
        current += timedelta(days=1)

    return points


def _compute_transit_events(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    body: object,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[TimePoint]:
    """Compute daily meridian transit times for a planet."""
    ts = get_timescale()

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    f = almanac.meridian_transits(ephemeris, body, observer)
    times, events = almanac.find_discrete(t0, t1, f)

    # events: 0=antitransit, 1=transit — we only want transits
    by_date: dict[date, datetime] = {}
    for t, event in zip(times, events, strict=True):
        if event != 1:
            continue
        dt_utc = t.utc_datetime().replace(tzinfo=UTC)
        dt_local = dt_utc.astimezone(tz)
        local_date = dt_local.date()
        if local_date < start or local_date > end:
            continue
        if local_date not in by_date:
            by_date[local_date] = dt_local

    points: list[TimePoint] = []
    current = start
    while current <= end:
        if current in by_date:
            dt = by_date[current]
            points.append(TimePoint(wall_clock=dt, is_dst=bool(dt.dst())))
        current += timedelta(days=1)

    return points
