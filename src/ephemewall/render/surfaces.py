"""Cairo surface factory.

Creates the appropriate Cairo surface based on the desired output format.
All surfaces use points (1 pt = 1/72 inch) as the base unit.
"""

from __future__ import annotations

from pathlib import Path

import cairo

from ephemewall.types import OutputFormat


def create_surface(
    fmt: OutputFormat,
    path: Path,
    width: float,
    height: float,
    dpi: int = 300,
) -> cairo.Surface:
    """Create a Cairo surface for the given output format.

    Args:
        fmt: Output format (SVG, PDF, or PNG).
        path: Output file path.
        width: Canvas width in points.
        height: Canvas height in points.
        dpi: Resolution for PNG output (ignored for vector formats).

    Returns:
        A Cairo surface. Caller must call ``surface.finish()`` when done.
    """
    match fmt:
        case OutputFormat.SVG:
            return cairo.SVGSurface(str(path), width, height)
        case OutputFormat.PDF:
            return cairo.PDFSurface(str(path), width, height)
        case OutputFormat.PNG:
            # Convert points to pixels for raster output
            scale = dpi / 72.0
            pixel_width = int(width * scale)
            pixel_height = int(height * scale)
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixel_width, pixel_height)
            return surface


def finish_surface(
    surface: cairo.Surface,
    fmt: OutputFormat,
    path: Path,
) -> None:
    """Finalise a surface and write to disk.

    For PNG, this writes the image data. For SVG/PDF the surface writes
    incrementally, so this just calls ``finish()``.
    """
    if fmt == OutputFormat.PNG:
        surface.write_to_png(str(path))
    surface.finish()
