"""Tests for label placement with collision avoidance."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import cairo

from ephemewall.layout.constants import MARGIN_LEFT, POINTS_PER_DAY
from ephemewall.layout.labels import LabelPlacer, PlacedLabel, _BoundingBox
from ephemewall.layout.panels import PanelLayout
from ephemewall.layout.projection import CanvasExtents, Projection
from ephemewall.types import CurveSegment, DateRange, TimePoint


def _make_extents() -> CanvasExtents:
    dr = DateRange(start=date(2025, 1, 1), end=date(2025, 12, 31))
    layout = PanelLayout(
        index=0,
        date_range=dr,
        x_offset=MARGIN_LEFT,
        width=365 * POINTS_PER_DAY,
    )
    return CanvasExtents(
        width=800.0,
        height=500.0,
        latest_rise_hours=7.5,
        earliest_set_hours=7.0,
        panel_layouts=[layout],
    )


def _make_segment(start_day: int, end_day: int, hour: int, label: str = "Test") -> CurveSegment:
    """Create a simple curve segment spanning several days at a fixed hour."""
    tz = ZoneInfo("Australia/Sydney")
    points = [
        TimePoint(
            wall_clock=datetime(2025, 1, start_day + i, hour, 0, tzinfo=tz),
            is_dst=False,
        )
        for i in range(end_day - start_day + 1)
    ]
    return CurveSegment(points=points, label=label)


class TestBoundingBox:
    def test_non_overlapping_boxes(self) -> None:
        a = _BoundingBox(0, 0, 10, 10)
        b = _BoundingBox(20, 20, 30, 30)
        assert not a.overlaps(b)

    def test_overlapping_boxes(self) -> None:
        a = _BoundingBox(0, 0, 10, 10)
        b = _BoundingBox(5, 5, 15, 15)
        assert a.overlaps(b)

    def test_touching_boxes_count_as_overlapping(self) -> None:
        """Adjacent boxes sharing an edge are considered overlapping — this
        is intentional to prevent labels from touching."""
        a = _BoundingBox(0, 0, 10, 10)
        b = _BoundingBox(10, 0, 20, 10)
        assert a.overlaps(b)


class TestLabelPlacer:
    def test_places_label_on_curve(self) -> None:
        extents = _make_extents()
        projection = Projection(extents)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100)
        ctx = cairo.Context(surface)

        placer = LabelPlacer(ctx, projection)
        seg = _make_segment(1, 20, 5, "Test curve")
        result = placer.place_curve_label("Test curve", [seg])

        assert result is not None
        assert result.text == "Test curve"
        assert result.font_size > 0

    def test_avoids_collision(self) -> None:
        extents = _make_extents()
        projection = Projection(extents)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100)
        ctx = cairo.Context(surface)

        placer = LabelPlacer(ctx, projection)

        # Place two labels on the same curve — second should be placed
        # at a different candidate position (or rejected if all collide)
        seg = _make_segment(1, 20, 5, "Curve A")
        result1 = placer.place_curve_label("Curve A", [seg])
        result2 = placer.place_curve_label("Curve A again", [seg])

        assert result1 is not None
        if result2 is not None:
            # If both placed, they should be at different positions
            assert (result1.x, result1.y) != (result2.x, result2.y)

    def test_returns_none_for_too_short_curve(self) -> None:
        extents = _make_extents()
        projection = Projection(extents)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100)
        ctx = cairo.Context(surface)

        placer = LabelPlacer(ctx, projection)
        # Only 2 points — too short for label placement
        seg = _make_segment(1, 2, 5, "Short")
        result = placer.place_curve_label("Short", [seg])
        assert result is None

    def test_get_all_placed(self) -> None:
        extents = _make_extents()
        projection = Projection(extents)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100)
        ctx = cairo.Context(surface)

        placer = LabelPlacer(ctx, projection)
        seg1 = _make_segment(1, 20, 5, "A")
        seg2 = _make_segment(1, 20, 3, "B")
        placer.place_curve_label("Curve A", [seg1])
        placer.place_curve_label("Curve B", [seg2])

        placed = placer.get_all_placed()
        assert len(placed) >= 1
        assert all(isinstance(lbl, PlacedLabel) for lbl in placed)
