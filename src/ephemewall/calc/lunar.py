"""Lunar calculations: rise/set curves, phases, and apsides.

The moon's orbit means it can rise 0 or 2 times in a single day.
Curves have natural gaps where no event occurs on a given date.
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
    MoonPhase,
    PhaseMarker,
    TimePoint,
)


def compute_moon_curves(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[list[CurveSegment]]:
    """Compute moon rise and set curves.

    Returns [rise_segments, set_segments].  Because the moon can skip
    a rise or set on some days, segments may have gaps — each contiguous
    run of days is one CurveSegment.
    """
    transitions = find_dst_transitions(start, end, tz)

    rise_points = _compute_moon_events(observer, ephemeris, start, end, tz, is_rise=True)
    set_points = _compute_moon_events(observer, ephemeris, start, end, tz, is_rise=False)

    return [
        split_at_dst(rise_points, "Moon rise", transitions),
        split_at_dst(set_points, "Moon set", transitions),
    ]


def compute_moon_phases(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[PhaseMarker]:
    """Find the four principal moon phases in the date range."""
    ts = get_timescale()

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    times, phases = almanac.find_discrete(t0, t1, almanac.moon_phases(ephemeris))

    phase_map = {
        0: MoonPhase.NEW,
        1: MoonPhase.FIRST_QUARTER,
        2: MoonPhase.FULL,
        3: MoonPhase.LAST_QUARTER,
    }

    # Illumination for each phase type
    illumination_map = {
        MoonPhase.NEW: 0.0,
        MoonPhase.FIRST_QUARTER: 0.5,
        MoonPhase.FULL: 1.0,
        MoonPhase.LAST_QUARTER: 0.5,
    }

    markers: list[PhaseMarker] = []
    for t, phase_idx in zip(times, phases, strict=True):
        dt = t.utc_datetime().replace(tzinfo=UTC).astimezone(tz)
        phase = phase_map[int(phase_idx)]
        markers.append(
            PhaseMarker(
                time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                phase=phase,
                illumination=illumination_map[phase],
            )
        )

    return markers


def compute_lunar_apsides(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Find lunar perigee and apogee events.

    Uses find_discrete on the Moon's distance from Earth to detect
    when it crosses a threshold, then classifies as perigee or apogee
    based on whether the distance is decreasing or increasing.
    """
    ts = get_timescale()
    earth = ephemeris["earth"]
    moon = ephemeris["moon"]

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    # Compute Moon distance at regular intervals and find extrema
    # We sample every 6 hours and look for local min/max
    events: list[DiscreteEvent] = []
    step_hours = 6
    n_steps = int((local_end - local_start).total_seconds() / (step_hours * 3600)) + 1

    times_array = ts.linspace(t0, t1, n_steps)
    distances = []
    for t in times_array:
        pos = earth.at(t).observe(moon)
        distances.append(pos.distance().km)

    # Find local minima (perigee) and maxima (apogee)
    for i in range(1, len(distances) - 1):
        if distances[i] < distances[i - 1] and distances[i] < distances[i + 1]:
            # Perigee
            dt = times_array[i].utc_datetime().replace(tzinfo=UTC).astimezone(tz)
            if dt.date() < start or dt.date() > end:
                continue
            events.append(
                DiscreteEvent(
                    time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                    event_type="lunar_perigee",
                    label="Perigee",
                    symbol="P",
                )
            )
        elif distances[i] > distances[i - 1] and distances[i] > distances[i + 1]:
            # Apogee
            dt = times_array[i].utc_datetime().replace(tzinfo=UTC).astimezone(tz)
            if dt.date() < start or dt.date() > end:
                continue
            events.append(
                DiscreteEvent(
                    time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                    event_type="lunar_apogee",
                    label="Apogee",
                    symbol="A",
                )
            )

    return events


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _compute_moon_events(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
    *,
    is_rise: bool,
) -> list[TimePoint]:
    """Compute daily rise or set times for the moon.

    The moon can rise/set 0 or 2 times in a day.  We keep all events
    rather than just one per day, building continuous segments from
    consecutive days that have events.
    """
    ts = get_timescale()
    moon = ephemeris["moon"]

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    f = almanac.risings_and_settings(ephemeris, moon, observer)
    times, events = almanac.find_discrete(t0, t1, f)

    # Bin by local date — keep first event per day (simplification)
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

    points: list[TimePoint] = []
    current = start
    while current <= end:
        if current in by_date:
            dt = by_date[current]
            points.append(TimePoint(wall_clock=dt, is_dst=bool(dt.dst())))
        current += timedelta(days=1)

    return points
