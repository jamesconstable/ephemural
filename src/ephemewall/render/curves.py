"""Continuous curve rendering for planet/moon rise/set/transit lines.

Each curve is drawn as a series of line segments connecting projected points.
DST segments within a curve group are drawn independently (with a small gap
at the transition boundary).
"""

from __future__ import annotations

import cairo

from ephemewall.layout.projection import Projection
from ephemewall.render.theme import StrokeStyle
from ephemewall.types import CurveSegment


def draw_curve_segments(
    ctx: cairo.Context,
    segments: list[CurveSegment],
    style: StrokeStyle,
    projection: Projection,
) -> None:
    """Draw a list of curve segments with the given stroke style."""
    _apply_stroke_style(ctx, style)

    for seg in segments:
        if len(seg.points) < 2:  # noqa: PLR2004
            continue

        points = [projection.project(pt) for pt in seg.points]
        ctx.new_path()
        ctx.move_to(*points[0])
        for x, y in points[1:]:
            ctx.line_to(x, y)
        ctx.stroke()


def draw_curve_groups(
    ctx: cairo.Context,
    curve_groups: list[list[CurveSegment]],
    styles: list[StrokeStyle],
    projection: Projection,
) -> None:
    """Draw multiple curve groups, each with its own stroke style.

    Typically used to draw rise/set/transit as three separate styled curves.
    """
    for group, style in zip(curve_groups, styles, strict=False):
        draw_curve_segments(ctx, group, style, projection)


def _apply_stroke_style(ctx: cairo.Context, style: StrokeStyle) -> None:
    """Apply a StrokeStyle to the Cairo context."""
    ctx.set_source_rgba(*style.colour.as_tuple())
    ctx.set_line_width(style.width)
    if style.dash_pattern:
        ctx.set_dash(style.dash_pattern)
    else:
        ctx.set_dash([])
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
