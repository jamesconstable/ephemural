"""Twilight band rendering.

Draws filled regions between pairs of curves (CurvePair) representing
twilight phases.  Bands are drawn from outermost (civil) to innermost (night),
each layered on top of the previous.

Each band is a single filled polygon tracing the PM (evening) curve forward
then the AM (morning) curve backward.  DST transitions create small vertical
steps in the band edges, which is the correct visual representation of the
clock change.
"""

from __future__ import annotations

import cairo

from ephemewall.layout.projection import CanvasExtents, Projection
from ephemewall.render.theme import Colour
from ephemewall.types import CurvePair, CurveSegment


def draw_band(
    ctx: cairo.Context,
    band: CurvePair,
    fill: Colour,
    projection: Projection,
    extents: CanvasExtents,
) -> None:
    """Draw a single twilight band as a filled polygon.

    Traces the upper (PM/evening) curve left→right across all segments,
    then the lower (AM/morning) curve right→left.
    """
    upper_points = _project_segments(band.upper, projection)
    lower_points = _project_segments(band.lower, projection)

    if not upper_points or not lower_points:
        return

    ctx.new_path()

    # PM (evening) curve left to right
    ctx.move_to(*upper_points[0])
    for x, y in upper_points[1:]:
        ctx.line_to(x, y)

    # AM (morning) curve right to left
    for x, y in reversed(lower_points):
        ctx.line_to(x, y)

    ctx.close_path()
    ctx.set_source_rgba(*fill.as_tuple())
    ctx.fill()


def draw_bands(
    ctx: cairo.Context,
    bands: list[CurvePair],
    band_fills: dict[str, Colour],
    projection: Projection,
    extents: CanvasExtents,
) -> None:
    """Draw all twilight bands, layered from outermost to innermost."""
    for band in bands:
        fill = band_fills.get(band.band_id)
        if fill is not None:
            draw_band(ctx, band, fill, projection, extents)


def _project_segments(
    segments: list[CurveSegment],
    projection: Projection,
) -> list[tuple[float, float]]:
    """Project all points from a list of segments into canvas coordinates."""
    points: list[tuple[float, float]] = []
    for seg in segments:
        for pt in seg.points:
            points.append(projection.project(pt))
    return points
