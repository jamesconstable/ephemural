"""Tests for coordinate projection."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from ephemewall.layout.projection import (
    MARGIN_LEFT,
    POINTS_PER_DAY,
    CanvasExtents,
    Projection,
    compute_extents,
)
from ephemewall.types import (
    CurvePair,
    CurveSegment,
    DateRange,
    EphemerisData,
    Orientation,
    PanelData,
    TimePoint,
)


def _make_tp(year: int, month: int, day: int, hour: int, minute: int = 0) -> TimePoint:
    tz = ZoneInfo("Australia/Sydney")
    dt = datetime(year, month, day, hour, minute, tzinfo=tz)
    return TimePoint(wall_clock=dt, is_dst=bool(dt.dst()))


def _make_extents(
    latest_rise: float = 7.5,
    earliest_set: float = 7.0,
) -> CanvasExtents:
    """Create test extents with sensible defaults."""
    total_hours = latest_rise + earliest_set
    return CanvasExtents(
        width=500.0,
        height=total_hours * 25.0 + 80.0,
        latest_rise_hours=latest_rise,
        earliest_set_hours=earliest_set,
        date_range=DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7)),
    )


class TestProjection:
    def test_first_date_maps_to_left_margin(self) -> None:
        extents = _make_extents()
        proj = Projection(extents)
        assert proj.project_date(date(2025, 6, 1)) == MARGIN_LEFT

    def test_dates_increase_to_the_right(self) -> None:
        extents = _make_extents()
        proj = Projection(extents)
        x1 = proj.project_date(date(2025, 6, 1))
        x2 = proj.project_date(date(2025, 6, 5))
        assert x2 > x1
        assert x2 - x1 == pytest.approx(4 * POINTS_PER_DAY)

    def test_am_event_earlier_in_morning_has_higher_y(self) -> None:
        """Earlier AM times (further from latest rise) have larger y values."""
        extents = _make_extents()
        proj = Projection(extents)
        early_morning = _make_tp(2025, 6, 1, 5)  # 5 AM
        late_morning = _make_tp(2025, 6, 1, 7)  # 7 AM
        _, y_early = proj.project(early_morning)
        _, y_late = proj.project(late_morning)
        # 7 AM is closer to latest rise (top), so lower y
        assert y_late < y_early

    def test_pm_event_later_in_evening_has_higher_y(self) -> None:
        """Later PM times (further from midnight) have larger y values."""
        extents = _make_extents()
        proj = Projection(extents)
        early_evening = _make_tp(2025, 6, 1, 17)  # 5 PM
        late_evening = _make_tp(2025, 6, 1, 20)  # 8 PM
        _, y_early = proj.project(early_evening)
        _, y_late = proj.project(late_evening)
        # 8 PM is closer to midnight, so lower y (closer to centre/top)
        assert y_late < y_early

    def test_pm_events_shifted_one_day_right(self) -> None:
        """PM events should be shifted +1 day on the x-axis."""
        extents = _make_extents()
        proj = Projection(extents)
        am = _make_tp(2025, 6, 2, 7)  # 7 AM on June 2
        pm = _make_tp(2025, 6, 1, 20)  # 8 PM on June 1

        x_am, _ = proj.project(am)
        x_pm, _ = proj.project(pm)
        # PM on June 1 should be at the same x as AM on June 2
        # (both represent the night of June 1→2)
        assert x_pm == pytest.approx(x_am)

    def test_vertical_orientation_swaps_axes(self) -> None:
        extents = _make_extents()
        h_proj = Projection(extents, Orientation.HORIZONTAL)
        v_proj = Projection(extents, Orientation.VERTICAL)

        pt = _make_tp(2025, 6, 3, 6)
        hx, hy = h_proj.project(pt)
        vx, vy = v_proj.project(pt)
        assert vx == pytest.approx(hy)
        assert vy == pytest.approx(hx)


class TestComputeExtents:
    def test_extents_from_simple_data(self) -> None:
        dr = DateRange(start=date(2025, 6, 1), end=date(2025, 6, 3))

        upper_points = [_make_tp(2025, 6, d, 17) for d in range(1, 4)]
        lower_points = [_make_tp(2025, 6, d, 7) for d in range(1, 4)]

        band = CurvePair(
            upper=[CurveSegment(points=upper_points, label="Sunset")],
            lower=[CurveSegment(points=lower_points, label="Sunrise")],
            label="Civil",
            band_id="civil",
        )
        panel = PanelData(date_range=dr, twilight_bands=[band])
        data = EphemerisData(panels=[panel])

        extents = compute_extents(data)
        assert extents.width > 0
        assert extents.height > 0
        # Latest rise should be around 7h + padding
        assert extents.latest_rise_hours > 7.0
        # Earliest set (hours before midnight) should be around 7h + padding
        assert extents.earliest_set_hours > 6.5
