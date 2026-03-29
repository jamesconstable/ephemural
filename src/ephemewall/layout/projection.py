"""Coordinate projection: maps (date, time-of-day) to (x, y) canvas coordinates.

Follows the Stargazer's Almanac convention:
  - The y-axis represents time offset from the latest sunrise.
  - Top of canvas = latest AM event time (e.g. latest sunrise ~7 AM in winter).
  - Moving downward = going back in time through midnight toward the previous evening.
  - Bottom of canvas = earliest PM event time (e.g. earliest sunset ~5 PM in summer).
  - PM events (hour >= 12) are shifted +1 day on the x-axis, so that evening events
    on day N align horizontally with morning events on day N+1.

Multi-panel support: when multiple panels are provided, each panel occupies its
own horizontal region on the canvas with a gap between them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ephemewall.layout.constants import (
    MARGIN_BOTTOM,
    MARGIN_LEFT,
    MARGIN_TOP,
    POINTS_PER_DAY,
    POINTS_PER_HOUR,
)
from ephemewall.layout.panels import PanelLayout, compute_panel_layouts, compute_total_width
from ephemewall.types import (
    EphemerisData,
    Orientation,
    TimePoint,
)

# Re-export constants for backward compatibility with existing imports
__all__ = [
    "MARGIN_BOTTOM",
    "MARGIN_LEFT",
    "MARGIN_TOP",
    "POINTS_PER_DAY",
    "POINTS_PER_HOUR",
    "CanvasExtents",
    "Projection",
    "compute_extents",
]


@dataclass(frozen=True)
class CanvasExtents:
    """Computed dimensions and bounds of the drawable area."""

    width: float  # Total canvas width in points
    height: float  # Total canvas height in points
    latest_rise_hours: float  # Latest AM event time (hours since midnight)
    earliest_set_hours: float  # Earliest PM event expressed as hours *before* midnight
    panel_layouts: list[PanelLayout]


def compute_extents(
    data: EphemerisData,
    panel_labels: list[str] | None = None,
) -> CanvasExtents:
    """Derive canvas dimensions by scanning all event times in the data.

    Finds the latest AM event time (latest sunrise) and the earliest PM event
    time (earliest sunset) to determine the vertical extent of the canvas.
    """
    latest_rise = 0.0
    earliest_set_before_midnight = 0.0

    for panel in data.panels:
        for band in panel.twilight_bands:
            for seg in band.lower:
                for pt in seg.points:
                    h = _hours_since_midnight(pt)
                    if h <= 12.0:  # noqa: PLR2004
                        latest_rise = max(latest_rise, h)
            for seg in band.upper:
                for pt in seg.points:
                    h = _hours_since_midnight(pt)
                    if h >= 12.0:  # noqa: PLR2004
                        hours_before_midnight = 24.0 - h
                        earliest_set_before_midnight = max(
                            earliest_set_before_midnight, hours_before_midnight
                        )

    latest_rise += 0.5
    earliest_set_before_midnight += 0.5
    total_hours = latest_rise + earliest_set_before_midnight
    height = total_hours * POINTS_PER_HOUR + MARGIN_TOP + MARGIN_BOTTOM

    # Compute panel layouts
    labels = panel_labels or [""] * len(data.panels)
    layouts = compute_panel_layouts(data.panels, labels)
    width = compute_total_width(layouts)

    return CanvasExtents(
        width=width,
        height=height,
        latest_rise_hours=latest_rise,
        earliest_set_hours=earliest_set_before_midnight,
        panel_layouts=layouts,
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

    For multi-panel layouts, the projection uses the panel layout to determine
    the correct x-offset for each date.
    """

    def __init__(
        self,
        extents: CanvasExtents,
        orientation: Orientation = Orientation.HORIZONTAL,
        panel_index: int = 0,
    ) -> None:
        self._extents = extents
        self._orientation = orientation
        self._panel_index = panel_index
        self._layout = extents.panel_layouts[panel_index] if extents.panel_layouts else None

    def for_panel(self, panel_index: int) -> Projection:
        """Return a new Projection bound to a specific panel."""
        return Projection(self._extents, self._orientation, panel_index)

    @property
    def panel_layout(self) -> PanelLayout | None:
        """The current panel's layout, or None."""
        return self._layout

    def project(self, point: TimePoint) -> tuple[float, float]:
        """Map a TimePoint to (x, y) canvas coordinates in points."""
        d = point.wall_clock.date()
        h = _hours_since_midnight(point)

        if h >= 12.0:  # noqa: PLR2004
            day_offset = (d - self._layout.date_range.start).days + 1
            time_offset = self._extents.latest_rise_hours + (24.0 - h)
        else:
            day_offset = (d - self._layout.date_range.start).days
            time_offset = self._extents.latest_rise_hours - h

        x = day_offset * POINTS_PER_DAY + self._layout.x_offset
        y = time_offset * POINTS_PER_HOUR + MARGIN_TOP

        match self._orientation:
            case Orientation.HORIZONTAL:
                return (x, y)
            case Orientation.VERTICAL:
                return (y, x)

    def project_date(self, d: date) -> float:
        """Map a date to its position on the date axis (points)."""
        day_offset = (d - self._layout.date_range.start).days
        return day_offset * POINTS_PER_DAY + self._layout.x_offset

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
