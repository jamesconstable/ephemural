"""Discrete event markers and moon phase icons.

Draws symbols at specific points on the canvas for events like
oppositions, conjunctions, greatest elongation, and moon phases.
"""

from __future__ import annotations

import math

import cairo

from ephemewall.layout.projection import MARGIN_BOTTOM, Projection
from ephemewall.render.theme import Colour
from ephemewall.types import DiscreteEvent, MoonPhase, PhaseMarker

# Event types that should be rendered as date-axis annotations
_DATE_ANNOTATION_TYPES = frozenset(
    {
        "meteor_shower",
        "solar_partial",
        "solar_annular",
        "solar_total",
        "lunar_penumbral",
        "lunar_partial",
        "lunar_total",
        "season",
    }
)

_DEFAULT_MOON_COLOUR = Colour(0.9, 0.9, 0.9)
_DEFAULT_EVENT_COLOUR = Colour(1.0, 1.0, 1.0)


def draw_moon_phase_markers(
    ctx: cairo.Context,
    phases: list[PhaseMarker],
    projection: Projection,
    radius: float = 3.0,
    colour: Colour | None = None,
) -> None:
    """Draw moon phase icons at their computed positions."""
    colour = colour or _DEFAULT_MOON_COLOUR
    for marker in phases:
        x, y = projection.project(marker.time)
        _draw_moon_icon(ctx, x, y, radius, marker.phase, colour)


def draw_discrete_events(
    ctx: cairo.Context,
    events: list[DiscreteEvent],
    projection: Projection,
    extents_height: float,
    colour: Colour | None = None,
    radius: float = 2.5,
    font_family: str = "sans-serif",
    font_size: float = 5.0,
) -> None:
    """Draw discrete astronomical events.

    Events whose type is in ``_DATE_ANNOTATION_TYPES`` (eclipses, meteor
    showers, solstices) are rendered as labelled tick marks along the
    bottom margin.  Other events (conjunctions, oppositions) are drawn
    as small diamond markers at their projected position.
    """
    colour = colour or _DEFAULT_EVENT_COLOUR
    annotation_colour = Colour(0.85, 0.85, 0.85, 0.9)

    # Track x-positions of annotations to stagger overlapping ones
    annotation_slots: list[float] = []

    for event in events:
        if event.event_type in _DATE_ANNOTATION_TYPES:
            _draw_date_annotation(
                ctx,
                event,
                projection,
                extents_height,
                annotation_colour,
                font_family,
                font_size,
                annotation_slots,
            )
        else:
            x, y = projection.project(event.time)
            ctx.new_path()
            ctx.move_to(x, y - radius)
            ctx.line_to(x + radius, y)
            ctx.line_to(x, y + radius)
            ctx.line_to(x - radius, y)
            ctx.close_path()
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.fill()


def _draw_date_annotation(
    ctx: cairo.Context,
    event: DiscreteEvent,
    projection: Projection,
    extents_height: float,
    colour: Colour,
    font_family: str,
    font_size: float,
    used_slots: list[float],
) -> None:
    """Draw a labelled annotation at the bottom margin for a date-based event."""
    x = projection.project_date(event.time.wall_clock.date())

    # Tick mark from chart bottom into the margin
    chart_bottom = extents_height - MARGIN_BOTTOM
    ctx.set_source_rgba(*colour.as_tuple())
    ctx.set_line_width(0.4)
    ctx.move_to(x, chart_bottom)
    ctx.line_to(x, chart_bottom + 5)
    ctx.stroke()

    # Label — rotated 90° so it reads bottom-to-top
    ctx.save()
    ctx.select_font_face(font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(font_size)

    # Use symbol + short label
    label = f"{event.symbol} {event.label}" if event.symbol else event.label
    text_ext = ctx.text_extents(label)

    # Stagger y offset if too close to an existing annotation
    y_offset = chart_bottom + 7
    for slot_x in used_slots:
        if abs(x - slot_x) < text_ext.height + 2:
            y_offset += text_ext.height + 3
            break
    used_slots.append(x)

    ctx.translate(x, y_offset)
    ctx.rotate(math.pi / 2)
    ctx.set_source_rgba(*colour.as_tuple())
    ctx.move_to(0, 0)
    ctx.show_text(label)
    ctx.restore()


def _draw_moon_icon(
    ctx: cairo.Context,
    x: float,
    y: float,
    radius: float,
    phase: MoonPhase,
    colour: Colour,
) -> None:
    """Draw a single moon phase icon.

    - New moon: empty circle (outline only)
    - Full moon: filled circle
    - First/last quarter: half-filled circle
    """
    ctx.new_path()

    match phase:
        case MoonPhase.NEW:
            # Empty circle
            ctx.arc(x, y, radius, 0, 2 * math.pi)
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.set_line_width(0.5)
            ctx.stroke()

        case MoonPhase.FULL:
            # Filled circle
            ctx.arc(x, y, radius, 0, 2 * math.pi)
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.fill()

        case MoonPhase.FIRST_QUARTER:
            # Right half filled (southern hemisphere convention)
            ctx.arc(x, y, radius, 0, 2 * math.pi)
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.set_line_width(0.5)
            ctx.stroke()
            # Fill right half
            ctx.new_path()
            ctx.arc(x, y, radius, -math.pi / 2, math.pi / 2)
            ctx.close_path()
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.fill()

        case MoonPhase.LAST_QUARTER:
            # Left half filled (southern hemisphere convention)
            ctx.arc(x, y, radius, 0, 2 * math.pi)
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.set_line_width(0.5)
            ctx.stroke()
            # Fill left half
            ctx.new_path()
            ctx.arc(x, y, radius, math.pi / 2, 3 * math.pi / 2)
            ctx.close_path()
            ctx.set_source_rgba(*colour.as_tuple())
            ctx.fill()
