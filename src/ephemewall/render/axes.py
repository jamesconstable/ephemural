"""Date and time axis rendering.

Draws month/day labels along the date axis and hour labels along the time
axis, with light gridlines to aid reading.  Adapts to multi-panel layouts
by using the projection's current panel date range.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import cairo

from ephemewall.layout.projection import (
    MARGIN_BOTTOM,
    MARGIN_LEFT,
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
    """Draw date and time axes with gridlines for the current panel."""
    _draw_time_axis(ctx, extents, projection, theme)
    _draw_date_axis(ctx, extents, projection, theme)


def _draw_time_axis(
    ctx: cairo.Context,
    extents: CanvasExtents,
    projection: Projection,
    theme: Theme,
) -> None:
    """Draw hour labels along the left edge and horizontal gridlines.

    Gridlines span only the current panel's x-range.  Hour labels are
    drawn only for the first panel (panel index 0) to avoid duplicates.
    """
    ctx.select_font_face(
        theme.label_font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL
    )
    ctx.set_font_size(theme.label_font_size)

    layout = projection.panel_layout
    drawable_left = layout.x_offset
    drawable_right = layout.x_offset + layout.width
    is_first_panel = layout.index == 0

    # AM hours
    top_hour = math.ceil(extents.latest_rise_hours)
    for h in range(top_hour, 0, -1):
        y = projection.project_time(float(h))
        if y < MARGIN_TOP or y > extents.height - MARGIN_BOTTOM:
            continue

        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH)
        ctx.move_to(drawable_left, y)
        ctx.line_to(drawable_right, y)
        ctx.stroke()

        if is_first_panel:
            label = f"{h}:00"
            text_ext = ctx.text_extents(label)
            ctx.set_source_rgba(*theme.label_colour.as_tuple())
            ctx.move_to(MARGIN_LEFT - text_ext.width - 6, y + text_ext.height / 2)
            ctx.show_text(label)

    # PM hours
    bottom_pm_hour = math.floor(24.0 - extents.earliest_set_hours)
    for h in range(23, bottom_pm_hour - 1, -1):
        time_offset = extents.latest_rise_hours + (24.0 - float(h))
        y = time_offset * 25.0 + MARGIN_TOP

        if y < MARGIN_TOP or y > extents.height - MARGIN_BOTTOM:
            continue

        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH)
        ctx.move_to(drawable_left, y)
        ctx.line_to(drawable_right, y)
        ctx.stroke()

        if is_first_panel:
            label = f"{h}:00"
            text_ext = ctx.text_extents(label)
            ctx.set_source_rgba(*theme.label_colour.as_tuple())
            ctx.move_to(MARGIN_LEFT - text_ext.width - 6, y + text_ext.height / 2)
            ctx.show_text(label)

    # Midnight line
    midnight_y = extents.latest_rise_hours * 25.0 + MARGIN_TOP
    if MARGIN_TOP < midnight_y < extents.height - MARGIN_BOTTOM:
        ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
        ctx.set_line_width(_GRIDLINE_WIDTH * 2)
        ctx.move_to(drawable_left, midnight_y)
        ctx.line_to(drawable_right, midnight_y)
        ctx.stroke()

        if is_first_panel:
            label = "0:00"
            text_ext = ctx.text_extents(label)
            ctx.set_source_rgba(*theme.label_colour.as_tuple())
            ctx.move_to(MARGIN_LEFT - text_ext.width - 6, midnight_y + text_ext.height / 2)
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

    layout = projection.panel_layout
    dr = layout.date_range
    drawable_top = MARGIN_TOP
    drawable_bottom = extents.height - MARGIN_BOTTOM

    # Month boundaries and labels
    ctx.set_font_size(theme.label_font_size + 1)
    current = date(dr.start.year, dr.start.month, 1)
    while current <= dr.end:
        x = projection.project_date(max(current, dr.start))

        # Vertical gridline at month start (skip if it's the panel's first date)
        if current > dr.start:
            ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
            ctx.set_line_width(_GRIDLINE_WIDTH * 2)
            ctx.move_to(x, drawable_top)
            ctx.line_to(x, drawable_bottom)
            ctx.stroke()

        # Month name centred in the visible month span
        if current.month == 12:
            next_month = date(current.year + 1, 1, 1)
        else:
            next_month = date(current.year, current.month + 1, 1)

        visible_start = max(current, dr.start)
        visible_end = min(next_month - timedelta(days=1), dr.end)
        x_start = projection.project_date(visible_start)
        x_end = projection.project_date(visible_end)
        x_centre = (x_start + x_end) / 2

        month_name = _MONTH_NAMES[current.month - 1]
        text_ext = ctx.text_extents(month_name)

        ctx.set_source_rgba(*theme.label_colour.as_tuple())
        ctx.move_to(x_centre - text_ext.width / 2, MARGIN_TOP - 8)
        ctx.show_text(month_name)

        current = next_month

    # Day ticks
    ctx.set_font_size(theme.label_font_size - 1)
    current = dr.start
    while current <= dr.end:
        x = projection.project_date(current)

        if current.day != 1 and current.day % 7 == 1:
            ctx.set_source_rgba(*_GRIDLINE_COLOUR.as_tuple())
            ctx.set_line_width(_GRIDLINE_WIDTH)
            ctx.move_to(x, drawable_top)
            ctx.line_to(x, drawable_top + 4)
            ctx.stroke()
            ctx.move_to(x, drawable_bottom - 4)
            ctx.line_to(x, drawable_bottom)
            ctx.stroke()

        current += timedelta(days=1)
