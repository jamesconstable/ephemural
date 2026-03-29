"""Constellation and bright star transit calculations.

Loads a static dataset of constellation centroids and bright navigational
stars, and computes their meridian transit times.  These appear as faint
diagonal lines on the poster, helping with sky orientation.

For fixed stars the transit time advances by ~3m56s earlier each day
(sidereal-solar day difference).  We compute one accurate transit via
Skyfield, then extrapolate for the rest of the year — much faster than
per-day position sampling.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from importlib.resources import files
from zoneinfo import ZoneInfo

from skyfield.api import Star
from skyfield.jpllib import SpiceKernel
from skyfield.toposlib import GeographicPosition

from ephemewall.calc.dst import find_dst_transitions, split_at_dst
from ephemewall.calc.loader import get_timescale
from ephemewall.types import CurveSegment, TimePoint

# A sidereal day is ~23h 56m 4.1s.  Stars transit ~3m 55.9s earlier each
# solar day.
_SIDEREAL_DRIFT = timedelta(seconds=-235.9)  # Per solar day


@dataclass(frozen=True)
class CelestialTarget:
    """A fixed celestial target (star or constellation centroid)."""

    name: str
    ra_hours: float
    dec_degrees: float


def load_targets() -> list[CelestialTarget]:
    """Load constellation/star catalogue from package data."""
    data_file = files("ephemewall.data").joinpath("constellations.json")
    raw = json.loads(data_file.read_text(encoding="utf-8"))
    return [CelestialTarget(**entry) for entry in raw]


def compute_constellation_transits(
    observer: GeographicPosition,
    ephemeris: SpiceKernel,
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[list[CurveSegment]]:
    """Compute meridian transit curves for all loaded celestial targets.

    Uses a fast extrapolation approach: compute one accurate transit time
    via Skyfield, then step forward/backward by sidereal day increments.
    """
    ts = get_timescale()
    transitions = find_dst_transitions(start, end, tz)
    earth = ephemeris["earth"]
    location = earth + observer
    targets = load_targets()

    all_curves: list[list[CurveSegment]] = []

    for target in targets:
        star = Star(ra_hours=target.ra_hours, dec_degrees=target.dec_degrees)

        # Find one accurate transit near the midpoint of the range
        mid_date = start + (end - start) / 2
        seed_transit = _find_one_transit(location, star, mid_date, tz, ts, observer)
        if seed_transit is None:
            continue

        # Extrapolate forward and backward from the seed
        points: list[TimePoint] = []
        one_day = timedelta(days=1)

        # Forward from seed
        transit_utc = seed_transit.astimezone(UTC)
        current = mid_date
        while current <= end:
            dt_local = transit_utc.astimezone(tz)
            if dt_local.date() == current and start <= current <= end:
                points.append(TimePoint(wall_clock=dt_local, is_dst=bool(dt_local.dst())))
            transit_utc += one_day + _SIDEREAL_DRIFT
            current += one_day

        # Backward from seed
        transit_utc = seed_transit.astimezone(UTC) - one_day - _SIDEREAL_DRIFT
        current = mid_date - one_day
        backward_points: list[TimePoint] = []
        while current >= start:
            dt_local = transit_utc.astimezone(tz)
            if dt_local.date() == current:
                backward_points.append(TimePoint(wall_clock=dt_local, is_dst=bool(dt_local.dst())))
            transit_utc -= one_day + _SIDEREAL_DRIFT
            current -= one_day

        # Combine: backward (reversed) + forward
        backward_points.reverse()
        all_points = backward_points + points

        if all_points:
            segments = split_at_dst(all_points, f"{target.name} transit", transitions)
            all_curves.append(segments)

    return all_curves


def _find_one_transit(
    location: object,
    star: Star,
    target_date: date,
    tz: ZoneInfo,
    ts: object,
    observer: GeographicPosition,
) -> datetime | None:
    """Find an accurate transit time on a specific date by sampling.

    Returns a timezone-aware UTC datetime, or None if the star doesn't
    transit above the horizon on that date.
    """
    midnight = datetime.combine(target_date, datetime.min.time(), tzinfo=tz)
    t_start = ts.from_datetime(midnight.astimezone(UTC))  # type: ignore[union-attr]
    t_end = ts.from_datetime(  # type: ignore[union-attr]
        (midnight + timedelta(hours=24)).astimezone(UTC)
    )

    # Sample every 10 minutes
    sample_times = ts.linspace(t_start, t_end, 144)  # type: ignore[union-attr]
    best_t = None
    best_ha = 999.0

    for t in sample_times:
        pos = location.at(t).observe(star).apparent()  # type: ignore[union-attr]
        alt, _, _ = pos.altaz()
        if alt.degrees < 0:
            continue
        ra, _, _ = pos.radec()
        lst = t.gmst + observer.longitude.degrees / 15.0
        ha = abs(((lst - ra.hours + 12) % 24) - 12)
        if ha < best_ha:
            best_ha = ha
            best_t = t

    if best_t is not None and best_ha < 0.5:  # noqa: PLR2004
        return best_t.utc_datetime().replace(tzinfo=UTC)
    return None
