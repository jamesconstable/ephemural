"""Label placement with collision avoidance.

Places text labels along curves, rotated to follow the curve tangent,
without overlapping each other.  Uses Cairo's text_extents() for accurate
font metrics.

The algorithm:
  1. For each curve, compute candidate positions at regular intervals.
  2. At each candidate, compute the curve tangent angle and the label
     bounding box (rotated rectangle).
  3. Greedily assign labels, rejecting any that overlap already-placed labels.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cairo

from ephemewall.layout.projection import Projection
from ephemewall.types import CurveSegment


@dataclass(frozen=True)
class PlacedLabel:
    """A label with its final position and rotation on the canvas."""

    text: str
    x: float
    y: float
    rotation: float  # Radians
    font_size: float
    colour: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 0.9)


@dataclass(frozen=True)
class _BoundingBox:
    """Axis-aligned bounding box for collision detection."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def overlaps(self, other: _BoundingBox) -> bool:
        return not (
            self.x_max < other.x_min
            or other.x_max < self.x_min
            or self.y_max < other.y_min
            or other.y_max < self.y_min
        )


class LabelPlacer:
    """Places labels along curves without overlapping.

    Uses Cairo's text_extents() for font metric queries.
    """

    def __init__(
        self,
        ctx: cairo.Context,
        projection: Projection,
        font_family: str = "sans-serif",
        font_size: float = 6.0,
    ) -> None:
        self._ctx = ctx
        self._projection = projection
        self._font_family = font_family
        self._font_size = font_size
        self._placed: list[tuple[PlacedLabel, _BoundingBox]] = []

    def place_curve_label(
        self,
        text: str,
        segments: list[CurveSegment],
        colour: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 0.9),
        font_size: float | None = None,
    ) -> PlacedLabel | None:
        """Find a non-overlapping position for a label along a curve.

        Tries candidate positions along the curve at regular intervals,
        selecting the first that doesn't collide.
        """
        font_size = font_size or self._font_size

        # Project all points
        all_points: list[tuple[float, float]] = []
        for seg in segments:
            for pt in seg.points:
                all_points.append(self._projection.project(pt))

        if len(all_points) < 3:  # noqa: PLR2004
            return None

        # Measure the text
        self._ctx.select_font_face(
            self._font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL
        )
        self._ctx.set_font_size(font_size)
        text_ext = self._ctx.text_extents(text)
        text_width = text_ext.width
        text_height = text_ext.height

        # Try candidate positions: at 25%, 50%, 75% along the curve
        n = len(all_points)
        candidates = [n // 4, n // 2, 3 * n // 4]

        for idx in candidates:
            if idx < 1 or idx >= n - 1:
                continue

            x, y = all_points[idx]

            # Compute tangent angle from neighbouring points
            x_prev, y_prev = all_points[idx - 1]
            x_next, y_next = all_points[idx + 1]
            dx = x_next - x_prev
            dy = y_next - y_prev
            angle = math.atan2(dy, dx)

            # Compute the axis-aligned bounding box of the rotated label
            bbox = _rotated_bbox(x, y, text_width, text_height, angle, padding=2.0)

            # Check for collisions
            if not any(bbox.overlaps(existing_bbox) for _, existing_bbox in self._placed):
                label = PlacedLabel(
                    text=text,
                    x=x,
                    y=y,
                    rotation=angle,
                    font_size=font_size,
                    colour=colour,
                )
                self._placed.append((label, bbox))
                return label

        return None

    def get_all_placed(self) -> list[PlacedLabel]:
        """Return all successfully placed labels."""
        return [label for label, _ in self._placed]


def draw_placed_labels(
    ctx: cairo.Context,
    labels: list[PlacedLabel],
    font_family: str = "sans-serif",
) -> None:
    """Draw all placed labels onto the Cairo context."""
    for label in labels:
        ctx.save()
        ctx.select_font_face(font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(label.font_size)
        ctx.set_source_rgba(*label.colour)

        # Move to position and rotate
        ctx.translate(label.x, label.y)
        ctx.rotate(label.rotation)

        # Draw text offset slightly above the curve
        ctx.move_to(0, -3)
        ctx.show_text(label.text)
        ctx.restore()


def _rotated_bbox(
    cx: float,
    cy: float,
    width: float,
    height: float,
    angle: float,
    padding: float = 0.0,
) -> _BoundingBox:
    """Compute the axis-aligned bounding box of a rotated rectangle.

    The rectangle is centred at (cx, cy) with the given width and height,
    rotated by the given angle.
    """
    hw = (width / 2) + padding
    hh = (height / 2) + padding

    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    # Four corners of the rotated rectangle
    corners_x = []
    corners_y = []
    for dx, dy in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]:
        rx = cx + dx * cos_a - dy * sin_a
        ry = cy + dx * sin_a + dy * cos_a
        corners_x.append(rx)
        corners_y.append(ry)

    return _BoundingBox(
        x_min=min(corners_x),
        y_min=min(corners_y),
        x_max=max(corners_x),
        y_max=max(corners_y),
    )
