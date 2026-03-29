"""Command-line interface for ephemewall."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

from ephemewall.config import Location, PanelSpec, PosterConfig
from ephemewall.types import DateRange, Orientation, OutputFormat


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="ephemewall",
        description="Generate ephemeris wall posters.",
    )

    parser.add_argument(
        "output",
        type=Path,
        help="Output file path (format inferred from extension unless --format is given)",
    )

    # Location
    parser.add_argument("--lat", type=float, required=True, help="Latitude (decimal degrees, +N)")
    parser.add_argument("--lon", type=float, required=True, help="Longitude (decimal degrees, +E)")
    parser.add_argument("--elevation", type=float, default=0.0, help="Elevation in metres")
    parser.add_argument("--name", default="", help="Location name for display")

    # Date range
    parser.add_argument("--start", type=_parse_date, required=True, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=_parse_date, required=True, help="End date (YYYY-MM-DD)")

    # Timezone
    parser.add_argument(
        "--tz",
        type=ZoneInfo,
        required=True,
        help="IANA timezone (e.g. Australia/Sydney)",
    )

    # Display
    parser.add_argument(
        "--orientation",
        type=str,
        choices=["horizontal", "vertical"],
        default="horizontal",
        help="Poster orientation (default: horizontal)",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["svg", "pdf", "png"],
        default=None,
        help="Output format (default: inferred from file extension)",
    )
    parser.add_argument("--dpi", type=int, default=300, help="DPI for PNG output (default: 300)")
    parser.add_argument("--theme", default="stargazer", help="Theme name (default: stargazer)")

    # Multi-panel
    parser.add_argument(
        "--panel",
        action="append",
        default=None,
        help='Panel spec: START,END,"LABEL" (repeatable; if omitted, one panel for --start/--end)',
    )

    # Feature toggles
    parser.add_argument("--no-planets", action="store_true", help="Disable planetary calculations")
    parser.add_argument("--no-moon", action="store_true", help="Disable lunar calculations")
    parser.add_argument("--no-meteors", action="store_true", help="Disable meteor showers")
    parser.add_argument(
        "--no-constellations", action="store_true", help="Disable constellation transits"
    )
    parser.add_argument("--no-eclipses", action="store_true", help="Disable eclipse calculations")
    parser.add_argument(
        "--no-dst", action="store_true", help="Disable DST discontinuity rendering"
    )

    return parser


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    config = _build_config(args)

    from ephemewall.calc.engine import compute
    from ephemewall.render.poster import render

    data = compute(config)
    render(config, data)


def _build_config(args: argparse.Namespace) -> PosterConfig:
    """Convert parsed CLI arguments into a PosterConfig."""
    location = Location(
        latitude=args.lat,
        longitude=args.lon,
        elevation=args.elevation,
        name=args.name,
    )

    # Panels
    if args.panel:
        panels = [_parse_panel_spec(p) for p in args.panel]
    else:
        panels = [PanelSpec(date_range=DateRange(start=args.start, end=args.end))]

    # Output format
    if args.format:
        output_format = OutputFormat(args.format)
    else:
        ext = args.output.suffix.lstrip(".").lower()
        try:
            output_format = OutputFormat(ext)
        except ValueError:
            output_format = OutputFormat.SVG

    return PosterConfig(
        location=location,
        timezone=args.tz,
        panels=panels,
        orientation=Orientation(args.orientation),
        output_format=output_format,
        output_path=args.output,
        dpi=args.dpi,
        include_planets=not args.no_planets,
        include_moon=not args.no_moon,
        include_meteors=not args.no_meteors,
        include_constellations=not args.no_constellations,
        include_eclipses=not args.no_eclipses,
        show_dst_discontinuities=not args.no_dst,
        theme_name=args.theme,
    )


def _parse_date(s: str) -> date:
    """Parse a YYYY-MM-DD date string."""
    return date.fromisoformat(s)


def _parse_panel_spec(s: str) -> PanelSpec:
    """Parse a panel spec string: 'START,END' or 'START,END,LABEL'."""
    parts = s.split(",", maxsplit=2)
    if len(parts) < 2:  # noqa: PLR2004
        msg = f"Panel spec must be START,END[,LABEL], got: {s!r}"
        raise argparse.ArgumentTypeError(msg)

    start = date.fromisoformat(parts[0].strip())
    end = date.fromisoformat(parts[1].strip())
    label = parts[2].strip().strip("\"'") if len(parts) > 2 else ""  # noqa: PLR2004

    return PanelSpec(date_range=DateRange(start=start, end=end), label=label)
