"""Tests for coordinate projection."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from ephemewall.layout.constants import MARGIN_LEFT, POINTS_PER_DAY
from ephemewall.layout.panels import PanelLayout
from ephemewall.layout.projection import (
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
    """Create test extents with a single panel."""
    total_hours = latest_rise + earliest_set
    dr = DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7))
    layout = PanelLayout(
        index=0,
        date_range=dr,
        x_offset=MARGIN_LEFT,
        width=7 * POINTS_PER_DAY,
    )
    return CanvasExtents(
        width=500.0,
        height=total_hours * 25.0 + 120.0,
        latest_rise_hours=latest_rise,
        earliest_set_hours=earliest_set,
        panel_layouts=[layout],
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
        extents = _make_extents()
        proj = Projection(extents)
        early_morning = _make_tp(2025, 6, 1, 5)
        late_morning = _make_tp(2025, 6, 1, 7)
        _, y_early = proj.project(early_morning)
        _, y_late = proj.project(late_morning)
        assert y_late < y_early

    def test_pm_event_later_in_evening_has_higher_y(self) -> None:
        extents = _make_extents()
        proj = Projection(extents)
        early_evening = _make_tp(2025, 6, 1, 17)
        late_evening = _make_tp(2025, 6, 1, 20)
        _, y_early = proj.project(early_evening)
        _, y_late = proj.project(late_evening)
        assert y_late < y_early

    def test_pm_events_shifted_one_day_right(self) -> None:
        extents = _make_extents()
        proj = Projection(extents)
        am = _make_tp(2025, 6, 2, 7)
        pm = _make_tp(2025, 6, 1, 20)
        x_am, _ = proj.project(am)
        x_pm, _ = proj.project(pm)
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

    def test_multi_panel_second_panel_offset(self) -> None:
        """Second panel's dates should start to the right of the first."""
        dr1 = DateRange(start=date(2025, 1, 1), end=date(2025, 6, 30))
        dr2 = DateRange(start=date(2025, 7, 1), end=date(2025, 12, 31))
        layout1 = PanelLayout(index=0, date_range=dr1, x_offset=50.0, width=362.0)
        layout2 = PanelLayout(index=1, date_range=dr2, x_offset=427.0, width=368.0)
        extents = CanvasExtents(
            width=825.0,
            height=400.0,
            latest_rise_hours=7.5,
            earliest_set_hours=7.0,
            panel_layouts=[layout1, layout2],
        )
        proj1 = Projection(extents, panel_index=0)
        proj2 = Projection(extents, panel_index=1)

        # First date of panel 2 should be to the right of last date of panel 1
        x_end_p1 = proj1.project_date(date(2025, 6, 30))
        x_start_p2 = proj2.project_date(date(2025, 7, 1))
        assert x_start_p2 > x_end_p1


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
        assert extents.latest_rise_hours > 7.0
        assert extents.earliest_set_hours > 6.5
        assert len(extents.panel_layouts) == 1
