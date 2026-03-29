"""Eclipse calculations: solar and lunar.

Since Skyfield doesn't have built-in eclipse detection in all versions,
we compute eclipses by finding close approaches:
- Solar eclipse: Sun-Moon angular separation drops below ~1.5°
- Lunar eclipse: Moon-antisun angular separation drops below ~1.5°
  (i.e. the Moon passes through the Earth's shadow)

These are approximate — they detect that an eclipse occurs somewhere on
Earth, not necessarily at the observer's location. This is appropriate
for a wall poster where we want to annotate "a solar eclipse occurs
today" rather than predicting local visibility.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from skyfield.jpllib import SpiceKernel

from ephemewall.calc.loader import get_timescale
from ephemewall.types import DiscreteEvent, EclipseType, TimePoint

# Angular thresholds in degrees
_SOLAR_ECLIPSE_THRESHOLD = 1.5  # Sun-Moon separation for solar eclipse
_LUNAR_ECLIPSE_THRESHOLD = 1.5  # Moon-antisun separation for lunar eclipse


def compute_eclipses(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Find solar and lunar eclipses in the date range.

    Returns DiscreteEvents for each eclipse found, classified by type.
    """
    events: list[DiscreteEvent] = []
    events.extend(_find_solar_eclipses(ephemeris, start, end, tz))
    events.extend(_find_lunar_eclipses(ephemeris, start, end, tz))
    return events


def _find_solar_eclipses(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Find solar eclipses by detecting Sun-Moon close approaches."""
    ts = get_timescale()
    earth = ephemeris["earth"]
    sun = ephemeris["sun"]
    moon = ephemeris["moon"]

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    # Sample every 6 hours to find candidate windows
    n_steps = int((local_end - local_start).total_seconds() / (6 * 3600)) + 1
    times = ts.linspace(t0, t1, n_steps)

    # Compute Sun-Moon angular separation from Earth's centre
    separations = []
    for t in times:
        e = earth.at(t)
        sun_pos = e.observe(sun).apparent()
        moon_pos = e.observe(moon).apparent()
        sep = sun_pos.separation_from(moon_pos)
        separations.append(sep.degrees)

    # Find local minima below threshold
    events: list[DiscreteEvent] = []
    for i in range(1, len(separations) - 1):
        if (
            separations[i] < _SOLAR_ECLIPSE_THRESHOLD
            and separations[i] < separations[i - 1]
            and separations[i] < separations[i + 1]
        ):
            dt = times[i].utc_datetime().replace(tzinfo=UTC).astimezone(tz)
            if dt.date() < start or dt.date() > end:
                continue

            # Classify roughly by minimum separation
            if separations[i] < 0.3:
                eclipse_type = EclipseType.SOLAR_TOTAL
                label = "Total solar eclipse"
            elif separations[i] < 0.6:
                eclipse_type = EclipseType.SOLAR_ANNULAR
                label = "Annular solar eclipse"
            else:
                eclipse_type = EclipseType.SOLAR_PARTIAL
                label = "Partial solar eclipse"

            events.append(
                DiscreteEvent(
                    time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                    event_type=eclipse_type.value,
                    label=label,
                    symbol="☀",
                )
            )

    return events


def _find_lunar_eclipses(
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DiscreteEvent]:
    """Find lunar eclipses by detecting when the Moon approaches the antisolar point."""
    ts = get_timescale()
    earth = ephemeris["earth"]
    sun = ephemeris["sun"]
    moon = ephemeris["moon"]

    local_start = datetime.combine(start, datetime.min.time(), tzinfo=tz)
    local_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=tz)
    t0 = ts.from_datetime(local_start)
    t1 = ts.from_datetime(local_end)

    # Sample every 6 hours
    n_steps = int((local_end - local_start).total_seconds() / (6 * 3600)) + 1
    times = ts.linspace(t0, t1, n_steps)

    # For lunar eclipses, the Moon must be near the antisolar point
    # (i.e. Sun-Moon separation near 180°)
    separations_from_opposition = []
    for t in times:
        e = earth.at(t)
        sun_pos = e.observe(sun).apparent()
        moon_pos = e.observe(moon).apparent()
        sep = sun_pos.separation_from(moon_pos)
        # Distance from exact opposition (180°)
        separations_from_opposition.append(abs(180.0 - sep.degrees))

    # Find local minima below threshold
    events: list[DiscreteEvent] = []
    for i in range(1, len(separations_from_opposition) - 1):
        if (
            separations_from_opposition[i] < _LUNAR_ECLIPSE_THRESHOLD
            and separations_from_opposition[i] < separations_from_opposition[i - 1]
            and separations_from_opposition[i] < separations_from_opposition[i + 1]
        ):
            dt = times[i].utc_datetime().replace(tzinfo=UTC).astimezone(tz)
            if dt.date() < start or dt.date() > end:
                continue

            if separations_from_opposition[i] < 0.3:
                eclipse_type = EclipseType.LUNAR_TOTAL
                label = "Total lunar eclipse"
            elif separations_from_opposition[i] < 0.8:
                eclipse_type = EclipseType.LUNAR_PARTIAL
                label = "Partial lunar eclipse"
            else:
                eclipse_type = EclipseType.LUNAR_PENUMBRAL
                label = "Penumbral lunar eclipse"

            events.append(
                DiscreteEvent(
                    time=TimePoint(wall_clock=dt, is_dst=bool(dt.dst())),
                    event_type=eclipse_type.value,
                    label=label,
                    symbol="☾",
                )
            )

    return events
