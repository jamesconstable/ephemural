"""Solar event calculations: sunrise/sunset, twilights, solstices, equinoxes.

Uses Skyfield's almanac module for all computations.  All returned times are
localised to the observer's timezone as TimePoint objects.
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
    CurvePair,
    CurveSegment,
    DiscreteEvent,
    TimePoint,
)


def compute_twilight_bands(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[CurvePair]:
    """Compute the four twilight bands (civil, nautical, astronomical, night).

    Each band is a CurvePair with upper (PM) and lower (AM) curve segments.
    Returns bands ordered from outermost (civil) to innermost (night).
    """
    transitions = find_dst_transitions(start, end, tz)

    # We need sunrise/sunset and the three twilight boundaries.
    # Skyfield's dark_twilight_day() returns a function whose value indicates
    # the current twilight state:
    #   0 = night (below -18°)
    #   1 = astronomical twilight (-18° to -12°)
    #   2 = nautical twilight (-12° to -6°)
    #   3 = civil twilight (-6° to 0°)
    #   4 = day (above 0°)

    # We compute daily event times by iterating day by day and finding
    # the relevant rise/set for each horizon angle.
    sun_rise_points, sun_set_points = _compute_rise_set_pair(
        observer, ephemeris, start, end, tz, horizon_degrees=-0.8333
    )
    civil_rise_points, civil_set_points = _compute_rise_set_pair(
        observer, ephemeris, start, end, tz, horizon_degrees=-6.0
    )
    nautical_rise_points, nautical_set_points = _compute_rise_set_pair(
        observer, ephemeris, start, end, tz, horizon_degrees=-12.0
    )
    astro_rise_points, astro_set_points = _compute_rise_set_pair(
        observer, ephemeris, start, end, tz, horizon_degrees=-18.0
    )

    bands = [
        CurvePair(
            upper=split_at_dst(sun_set_points, "Sunset", transitions),
            lower=split_at_dst(sun_rise_points, "Sunrise", transitions),
            label="Civil twilight",
            band_id="civil",
        ),
        CurvePair(
            upper=split_at_dst(civil_set_points, "Civil dusk", transitions),
            lower=split_at_dst(civil_rise_points, "Civil dawn", transitions),
            label="Nautical twilight",
            band_id="nautical",
        ),
        CurvePair(
            upper=split_at_dst(nautical_set_points, "Nautical dusk", transitions),
            lower=split_at_dst(nautical_rise_points, "Nautical dawn", transitions),
            label="Astronomical twilight",
            band_id="astronomical",
        ),
        CurvePair(
            upper=split_at_dst(astro_set_points, "Astronomical dusk", transitions),
            lower=split_at_dst(astro_rise_points, "Astronomical dawn", transitions),
            label="Night",
            band_id="night",
        ),
    ]
    return bands


def compute_solar_curves(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[list[CurveSegment]]:
    """Compute individual solar event curves (sunrise, sunset).

    Returns a list of curve groups, each split at DST boundaries.
    """
    transitions = find_dst_transitions(start, end, tz)
    rise_points, set_points = _compute_rise_set_pair(
        observer, ephemeris, start, end, tz, horizon_degrees=-0.8333
    )
    return [
        split_at_dst(rise_points, "Sunrise", transitions),
        split_at_dst(set_points, "Sunset", transitions),
    ]


def compute_solstices_equinoxes(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Find solstices and equinoxes in the date range."""
    ts = get_timescale()
    t0 = ts.from_datetime(datetime.combine(start, datetime.min.time(), tzinfo=UTC))
    t1 = ts.from_datetime(datetime.combine(end, datetime.min.time(), tzinfo=UTC))

    times, kinds = almanac.find_discrete(t0, t1, almanac.seasons(ephemeris))

    # Determine hemisphere from observer context — for now we use generic labels.
    # kinds: 0=March equinox, 1=June solstice, 2=September equinox, 3=December solstice
    labels = [
        "March equinox",
        "June solstice",
        "September equinox",
        "December solstice",
    ]

    events: list[DiscreteEvent] = []
    for t, kind in zip(times, kinds, strict=True):
        dt = t.utc_datetime().replace(tzinfo=UTC).astimezone(tz)
        events.append(
            DiscreteEvent(
                time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                event_type="season",
                label=labels[kind],
                symbol="◈",
            )
        )
    return events


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _compute_rise_set_pair(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
    *,
    horizon_degrees: float,
) -> tuple[list[TimePoint], list[TimePoint]]:
    """Compute daily rise and set times for the sun at a given horizon angle.

    Uses a single find_discrete() call over the entire date range, then bins
    events by their local-time date.  This avoids timezone/UTC-window edge cases.

    Returns (rise_points, set_points), one TimePoint per day where the event
    occurs.  Days where the sun doesn't cross the horizon (polar regions)
    are skipped.
    """
    ts = get_timescale()
    sun = ephemeris["sun"]

    # Search from midnight local on start to midnight local on end+1 day
    # to ensure we capture all events in the local-time date range.
    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)

    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    f = almanac.risings_and_settings(ephemeris, sun, observer, horizon_degrees=horizon_degrees)
    times, events = almanac.find_discrete(t0, t1, f)

    # Bin events by local date, keeping only the first rise and first set per day
    rises_by_date: dict[date, datetime] = {}
    sets_by_date: dict[date, datetime] = {}

    for t, is_rise in zip(times, events, strict=True):
        dt_utc = t.utc_datetime().replace(tzinfo=UTC)
        dt_local = dt_utc.astimezone(tz)
        local_date = dt_local.date()

        if local_date < start or local_date > end:
            continue

        if is_rise:
            if local_date not in rises_by_date:
                rises_by_date[local_date] = dt_local
        elif local_date not in sets_by_date:
            sets_by_date[local_date] = dt_local

    # Build sorted point lists
    rise_points: list[TimePoint] = []
    set_points: list[TimePoint] = []

    current = start
    while current <= end:
        if current in rises_by_date:
            dt = rises_by_date[current]
            rise_points.append(TimePoint(wall_clock=dt, is_dst=bool(dt.dst())))
        if current in sets_by_date:
            dt = sets_by_date[current]
            set_points.append(TimePoint(wall_clock=dt, is_dst=bool(dt.dst())))
        current += timedelta(days=1)

    return rise_points, set_points
