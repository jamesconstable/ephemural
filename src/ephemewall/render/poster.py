"""Top-level poster renderer.

Orchestrates all drawing operations to produce the final output image.
"""

from __future__ import annotations

import cairo

from ephemewall.config import PosterConfig
from ephemewall.layout.labels import LabelPlacer, draw_placed_labels
from ephemewall.layout.projection import Projection, compute_extents
from ephemewall.render.axes import draw_axes
from ephemewall.render.bands import draw_bands
from ephemewall.render.curves import draw_curve_segments
from ephemewall.render.markers import draw_discrete_events, draw_moon_phase_markers
from ephemewall.render.surfaces import create_surface, finish_surface
from ephemewall.render.theme import Colour, StrokeStyle, get_theme
from ephemewall.types import EphemerisData, OutputFormat


def render(config: PosterConfig, data: EphemerisData) -> None:
    """Render a complete poster to the configured output file."""
    theme = get_theme(config.theme_name)
    extents = compute_extents(data)
    projection = Projection(extents, config.orientation)

    surface = create_surface(
        config.output_format,
        config.output_path,
        extents.width,
        extents.height,
        dpi=config.dpi,
    )
    ctx = cairo.Context(surface)

    # For PNG output, scale from points to pixels
    if config.output_format == OutputFormat.PNG:
        scale = config.dpi / 72.0
        ctx.scale(scale, scale)

    # Background
    ctx.set_source_rgba(*theme.background.as_tuple())
    ctx.paint()

    # Label placer — shared across all panels for global collision avoidance
    placer = LabelPlacer(
        ctx,
        projection,
        font_family=theme.label_font_family,
        font_size=theme.label_font_size,
    )

    # Draw each panel
    for panel in data.panels:
        # 1. Twilight bands (background layer)
        draw_bands(ctx, panel.twilight_bands, theme.band_fills, projection, extents)

        # 2. Constellation transit curves (faint background lines)
        constellation_style = StrokeStyle(
            colour=Colour(0.6, 0.6, 0.6, 0.3), width=0.3, dash_pattern=[1.0, 2.0]
        )
        for group in panel.constellation_curves:
            if not group:
                continue
            draw_curve_segments(ctx, group, constellation_style, projection)
            label = group[0].label
            placer.place_curve_label(
                label,
                group,
                colour=(0.6, 0.6, 0.6, 0.5),
                font_size=theme.label_font_size - 1,
            )

        # 3. Axes and gridlines (drawn on top of bands, beneath curves)
        draw_axes(ctx, extents, projection, theme)

        # 4. Planet curves + labels
        for _planet, curve_groups in panel.planet_curves.items():
            for group in curve_groups:
                if not group:
                    continue
                label = group[0].label
                style = theme.curve_styles.get(
                    label,
                    StrokeStyle(colour=Colour(0.7, 0.7, 0.7), width=0.4),
                )
                draw_curve_segments(ctx, group, style, projection)
                # Place a label along this curve
                colour_tuple = style.colour.as_tuple()
                placer.place_curve_label(label, group, colour=colour_tuple)

        # 5. Moon curves + labels
        for group in panel.moon_curves:
            if not group:
                continue
            label = group[0].label
            style = theme.curve_styles.get(
                label,
                StrokeStyle(colour=Colour(0.8, 0.8, 0.6), width=0.4),
            )
            draw_curve_segments(ctx, group, style, projection)
            colour_tuple = style.colour.as_tuple()
            placer.place_curve_label(label, group, colour=colour_tuple)

        # 6. Moon phase markers
        draw_moon_phase_markers(ctx, panel.moon_phases, projection)

        # 7. Discrete events (solstices, oppositions, eclipses, meteors, etc.)
        draw_discrete_events(
            ctx,
            panel.discrete_events,
            projection,
            extents.height,
            font_family=theme.label_font_family,
            font_size=theme.label_font_size - 1,
        )

    # 8. Draw all placed labels
    draw_placed_labels(ctx, placer.get_all_placed(), font_family=theme.label_font_family)

    # Border
    ctx.set_source_rgba(*theme.border_style.colour.as_tuple())
    ctx.set_line_width(theme.border_style.width)
    ctx.rectangle(0, 0, extents.width, extents.height)
    ctx.stroke()

    finish_surface(surface, config.output_format, config.output_path)
