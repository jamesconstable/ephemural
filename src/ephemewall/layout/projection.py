"""Coordinate projection: maps (date, time-of-day) to (x, y) canvas coordinates.

Follows the Stargazer's Almanac convention:
  - The y-axis represents time offset from the latest sunrise.
  - Top of canvas = latest AM event time (e.g. latest sunrise ~7 AM in winter).
  - Moving downward = going back in time through midnight toward the previous evening.
  - Bottom of canvas = earliest PM event time (e.g. earliest sunset ~5 PM in summer).
  - PM events (hour >= 12) are shifted +1 day on the x-axis, so that evening events
    on day N align horizontally with morning events on day N+1.

This layout means each column of the poster represents a single night: the top
is the next morning's dawn, the bottom is the previous evening's dusk, and
midnight is somewhere in the middle.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ephemewall.types import (
    DateRange,
    EphemerisData,
    Orientation,
    TimePoint,
)

# ---------------------------------------------------------------------------
# Canvas extents — computed from the data
# ---------------------------------------------------------------------------

# Layout constants (in points; 1 pt = 1/72 inch)
MARGIN_TOP = 40.0
MARGIN_BOTTOM = 80.0
MARGIN_LEFT = 50.0
MARGIN_RIGHT = 30.0

# Scale factors
POINTS_PER_DAY = 2.0  # Horizontal spacing per calendar day
POINTS_PER_HOUR = 25.0  # Vertical spacing per hour of the day


@dataclass(frozen=True)
class CanvasExtents:
    """Computed dimensions and bounds of the drawable area."""

    width: float  # Total canvas width in points
    height: float  # Total canvas height in points
    latest_rise_hours: float  # Latest AM event time (hours since midnight)
    earliest_set_hours: float  # Earliest PM event expressed as hours *before* midnight
    date_range: DateRange


def compute_extents(data: EphemerisData) -> CanvasExtents:
    """Derive canvas dimensions by scanning all event times in the data.

    Finds the latest AM event time (latest sunrise) and the earliest PM event
    time (earliest sunset) to determine the vertical extent of the canvas.
    """
    latest_rise = 0.0  # Latest AM time (hours since midnight), larger = later
    earliest_set_before_midnight = 0.0  # Hours before midnight of earliest PM event

    for panel in data.panels:
        for band in panel.twilight_bands:
            # Lower curves are AM (dawn) events
            for seg in band.lower:
                for pt in seg.points:
                    h = _hours_since_midnight(pt)
                    if h <= 12.0:  # noqa: PLR2004
                        latest_rise = max(latest_rise, h)
            # Upper curves are PM (dusk) events
            for seg in band.upper:
                for pt in seg.points:
                    h = _hours_since_midnight(pt)
                    if h >= 12.0:  # noqa: PLR2004
                        hours_before_midnight = 24.0 - h
                        earliest_set_before_midnight = max(
                            earliest_set_before_midnight, hours_before_midnight
                        )

    # Add padding
    latest_rise += 0.5
    earliest_set_before_midnight += 0.5

    # The total time span covers from the latest rise down through midnight
    # to the earliest set
    total_hours = latest_rise + earliest_set_before_midnight

    # Compute total date span across all panels
    all_start = min(p.date_range.start for p in data.panels)
    all_end = max(p.date_range.end for p in data.panels)
    total_days = (all_end - all_start).days + 1

    width = total_days * POINTS_PER_DAY + MARGIN_LEFT + MARGIN_RIGHT
    height = total_hours * POINTS_PER_HOUR + MARGIN_TOP + MARGIN_BOTTOM

    return CanvasExtents(
        width=width,
        height=height,
        latest_rise_hours=latest_rise,
        earliest_set_hours=earliest_set_before_midnight,
        date_range=DateRange(start=all_start, end=all_end),
    )


# ---------------------------------------------------------------------------
# Projection
# ---------------------------------------------------------------------------


class Projection:
    """Maps TimePoints to (x, y) canvas coordinates.

    Uses the Stargazer's Almanac convention:
      - y=0 (top) = latest AM event time
      - y increases downward through midnight toward the previous evening
      - PM events (hour >= 12) are shifted +1 day on the x-axis

    This means each vertical column represents one night: top is the
    next morning's dawn, bottom is the previous evening's dusk.
    """

    def __init__(
        self,
        extents: CanvasExtents,
        orientation: Orientation = Orientation.HORIZONTAL,
    ) -> None:
        self._extents = extents
        self._orientation = orientation

    def project(self, point: TimePoint) -> tuple[float, float]:
        """Map a TimePoint to (x, y) canvas coordinates in points."""
        d = point.wall_clock.date()
        h = _hours_since_midnight(point)

        if h >= 12.0:  # noqa: PLR2004
            # PM event: shift one day right on x-axis
            # y offset = latest_rise + (24 - h) = distance from top through midnight
            day_offset = (d - self._extents.date_range.start).days + 1
            time_offset = self._extents.latest_rise_hours + (24.0 - h)
        else:
            # AM event: no x shift
            # y offset = latest_rise - h = distance from top
            day_offset = (d - self._extents.date_range.start).days
            time_offset = self._extents.latest_rise_hours - h

        x = day_offset * POINTS_PER_DAY + MARGIN_LEFT
        y = time_offset * POINTS_PER_HOUR + MARGIN_TOP

        match self._orientation:
            case Orientation.HORIZONTAL:
                return (x, y)
            case Orientation.VERTICAL:
                return (y, x)

    def project_date(self, d: date) -> float:
        """Map a date to its position on the date axis (points)."""
        day_offset = (d - self._extents.date_range.start).days
        return day_offset * POINTS_PER_DAY + MARGIN_LEFT

    def project_time(self, hours: float) -> float:
        """Map an AM time-of-day (fractional hours) to its y position.

        Only valid for AM times (< 12h). For PM times, use project() directly.
        """
        time_offset = self._extents.latest_rise_hours - hours
        return time_offset * POINTS_PER_HOUR + MARGIN_TOP


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _hours_since_midnight(point: TimePoint) -> float:
    """Convert a TimePoint to fractional hours since midnight."""
    dt = point.wall_clock
    return dt.hour + dt.minute / 60.0 + dt.second / 3600.0
