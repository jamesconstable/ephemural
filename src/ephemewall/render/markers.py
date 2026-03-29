"""Discrete event markers and moon phase icons.

Draws symbols at specific points on the canvas for events like
oppositions, conjunctions, greatest elongation, and moon phases.
"""

from __future__ import annotations

import math

import cairo

from ephemewall.layout.projection import Projection
from ephemewall.render.theme import Colour
from ephemewall.types import DiscreteEvent, MoonPhase, PhaseMarker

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
    colour: Colour | None = None,
    radius: float = 2.5,
) -> None:
    """Draw small markers for discrete astronomical events."""
    colour = colour or _DEFAULT_EVENT_COLOUR
    for event in events:
        x, y = projection.project(event.time)
        # Draw a small diamond marker
        ctx.new_path()
        ctx.move_to(x, y - radius)
        ctx.line_to(x + radius, y)
        ctx.line_to(x, y + radius)
        ctx.line_to(x - radius, y)
        ctx.close_path()
        ctx.set_source_rgba(*colour.as_tuple())
        ctx.fill()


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
