"""Date and time axis rendering.

Draws month/day labels along the date axis and hour labels along the time
axis, with light gridlines to aid reading.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import cairo

from ephemewall.layout.projection import (
    MARGIN_BOTTOM,
    MARGIN_LEFT,
    MARGIN_RIGHT,
    MARGIN_TOP,
    CanvasExtents,
    Projection,
)
from ephemewall.render.theme import Colour, Theme

_MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

_GRIDLINE_COLOUR = Colour(0.5, 0.5, 0.5, 0.15)
_GRIDLINE_WIDTH = 0.3


def draw_axes(
    ctx: cairo.Context,
    extents: CanvasExtents,
    projection: Projection,
    theme: Theme,
) -> None:
    """Draw date and time axes with gridlines."""
    _draw_time_axis(ctx, extents, projection, theme)
    _draw_date_axis(ctx, extents, projection, theme)


def _draw_time_axis(
    ctx: cairo.Context,
    extents: CanvasExtents,
    projection: Projection,
    theme: Theme,
) -> None:
    """Draw hour labels along the left edge and horizontal gridlines.

    The time axis runs from latest-rise (top) down through midnight
    to earliest-set (bottom).  We label whole hours.
    """
    ctx.select_font_face(
        theme.label_font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL
    )
    ctx.set_font_size(theme.label_font_size)

    # Determine the range of hours to label
    # Top of canvas = latest_rise_hours (e.g. 7.5 = 07:30)
    # Bottom = extends into PM via midnight
    # Hours visible: from latest_rise down to 0 (midnight) then up to (24 - earliest_set)
    # We label AM hours (top portion) and PM hours (bottom portion)

    drawable_left = MARGIN_LEFT
    drawable_right = extents.width - MARGIN_RIGHT

    # AM hours: from the latest rise down to ~0 (midnight-ish)
    top_hour = math.ceil(extents.latest_rise_hours)
    for h in range(top_hour, 0, -1):
        y = projection.project_time(float(h))
        if y < MARGIN_TOP or y > extents.height - MARGIN_BOTTOM:
            continue

        # Gridline
        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH)
        ctx.move_to(drawable_left, y)
        ctx.line_to(drawable_right, y)
        ctx.stroke()

        # Label
        label = f"{h}:00"
        text_ext = ctx.text_extents(label)
        ctx.set_source_rgba(*theme.label_colour.as_tuple())
        ctx.move_to(
            MARGIN_LEFT - text_ext.width - 6,
            y + text_ext.height / 2,
        )
        ctx.show_text(label)

    # PM hours: these map via the PM projection (offset through midnight)
    # A PM hour h maps to y-offset = latest_rise + (24 - h)
    # We need hours from ~12 up to (24 - earliest_set)
    bottom_pm_hour = math.floor(24.0 - extents.earliest_set_hours)
    for h in range(23, bottom_pm_hour - 1, -1):
        # y offset for PM hour h = latest_rise + (24 - h)
        time_offset = extents.latest_rise_hours + (24.0 - float(h))
        y = time_offset * 25.0 + MARGIN_TOP  # POINTS_PER_HOUR = 25.0

        if y < MARGIN_TOP or y > extents.height - MARGIN_BOTTOM:
            continue

        # Gridline
        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH)
        ctx.move_to(drawable_left, y)
        ctx.line_to(drawable_right, y)
        ctx.stroke()

        # Label
        label = f"{h}:00"
        text_ext = ctx.text_extents(label)
        ctx.set_source_rgba(*theme.label_colour.as_tuple())
        ctx.move_to(
            MARGIN_LEFT - text_ext.width - 6,
            y + text_ext.height / 2,
        )
        ctx.show_text(label)

    # Midnight label
    midnight_offset = extents.latest_rise_hours
    midnight_y = midnight_offset * 25.0 + MARGIN_TOP
    if MARGIN_TOP < midnight_y < extents.height - MARGIN_BOTTOM:
        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH * 2)
        ctx.move_to(drawable_left, midnight_y)
        ctx.line_to(drawable_right, midnight_y)
        ctx.stroke()

        label = "0:00"
        text_ext = ctx.text_extents(label)
        ctx.set_source_rgba(*theme.label_colour.as_tuple())
        ctx.move_to(
            MARGIN_LEFT - text_ext.width - 6,
            midnight_y + text_ext.height / 2,
        )
        ctx.show_text(label)


def _draw_date_axis(
    ctx: cairo.Context,
    extents: CanvasExtents,
    projection: Projection,
    theme: Theme,
) -> None:
    """Draw month names and day-of-month ticks along the top and bottom."""
    ctx.select_font_face(
        theme.label_font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL
    )

    dr = extents.date_range
    drawable_top = MARGIN_TOP
    drawable_bottom = extents.height - MARGIN_BOTTOM

    # Month boundaries and labels
    ctx.set_font_size(theme.label_font_size + 1)
    current = date(dr.start.year, dr.start.month, 1)
    while current <= dr.end:
        x = projection.project_date(current)

        # Vertical gridline at month start
        if current > dr.start:
            ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
            ctx.set_line_width(_GRIDLINE_WIDTH * 2)
            ctx.move_to(x, drawable_top)
            ctx.line_to(x, drawable_bottom)
            ctx.stroke()

        # Month name centred in the month's span
        if current.month == 12:
            next_month = date(current.year + 1, 1, 1)
        else:
            next_month = date(current.year, current.month + 1, 1)
        month_end = min(next_month - timedelta(days=1), dr.end)
        x_end = projection.project_date(month_end)
        x_centre = (x + x_end) / 2

        month_name = _MONTH_NAMES[current.month - 1]
        text_ext = ctx.text_extents(month_name)

        # Draw above the chart
        ctx.set_source_rgba(*theme.label_colour.as_tuple())
        ctx.move_to(x_centre - text_ext.width / 2, MARGIN_TOP - 8)
        ctx.show_text(month_name)

        # Advance to next month
        current = next_month

    # Day ticks — small ticks every 7 days, tiny ones every day
    ctx.set_font_size(theme.label_font_size - 1)
    current = dr.start
    while current <= dr.end:
        x = projection.project_date(current)

        if current.day == 1:
            # Already drawn as month boundary
            pass
        elif current.day % 7 == 1:
            # Weekly tick
            ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
            ctx.set_line_width(_GRIDLINE_WIDTH)
            ctx.move_to(x, drawable_top)
            ctx.line_to(x, drawable_top + 4)
            ctx.stroke()
            ctx.move_to(x, drawable_bottom - 4)
            ctx.line_to(x, drawable_bottom)
            ctx.stroke()

        current += timedelta(days=1)
