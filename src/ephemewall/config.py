"""Configuration dataclasses for poster generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

from ephemewall.types import DateRange, Orientation, OutputFormat


@dataclass(frozen=True)
class Location:
    """Observer location on Earth."""

    latitude: float  # Degrees, positive north
    longitude: float  # Degrees, positive east
    elevation: float = 0.0  # Metres above sea level
    name: str = ""


@dataclass(frozen=True)
class PanelSpec:
    """One panel in a multi-panel arrangement."""

    date_range: DateRange
    label: str = ""  # Optional panel title, e.g. "ADST 2025–26"


@dataclass(frozen=True)
class PosterConfig:
    """Complete configuration for one poster generation run."""

    location: Location
    timezone: ZoneInfo
    panels: list[PanelSpec]
    orientation: Orientation = Orientation.HORIZONTAL
    output_format: OutputFormat = OutputFormat.SVG
    output_path: Path = field(default_factory=lambda: Path("ephemewall.svg"))
    dpi: int = 300  # Only relevant for PNG

    # Feature toggles
    include_planets: bool = True
    include_moon: bool = True
    include_meteors: bool = True
    include_constellations: bool = True
    include_eclipses: bool = True
    show_dst_discontinuities: bool = True
    theme_name: str = "stargazer"
