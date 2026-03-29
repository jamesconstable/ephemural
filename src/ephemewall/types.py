"""Shared enums and data structures for the ephemewall package.

These types form the contract between the calculation and rendering layers.
No Skyfield types appear here — all times are standard library datetime objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TwilightPhase(Enum):
    """Layers of twilight, ordered from brightest to darkest."""

    DAY = "day"
    CIVIL = "civil"
    NAUTICAL = "nautical"
    ASTRONOMICAL = "astronomical"
    NIGHT = "night"


class MoonPhase(Enum):
    """Principal lunar phases."""

    NEW = 0
    FIRST_QUARTER = 1
    FULL = 2
    LAST_QUARTER = 3


class EclipseType(Enum):
    SOLAR_PARTIAL = "solar_partial"
    SOLAR_ANNULAR = "solar_annular"
    SOLAR_TOTAL = "solar_total"
    LUNAR_PENUMBRAL = "lunar_penumbral"
    LUNAR_PARTIAL = "lunar_partial"
    LUNAR_TOTAL = "lunar_total"


class Planet(Enum):
    """Planets supported for rise/set/transit calculations.

    Values are Skyfield ephemeris identifiers.
    """

    MERCURY = "mercury"
    VENUS = "venus"
    MARS = "mars"
    JUPITER = "jupiter barycenter"
    SATURN = "saturn barycenter"
    URANUS = "uranus barycenter"
    NEPTUNE = "neptune barycenter"


class Orientation(Enum):
    HORIZONTAL = "horizontal"  # Date on x-axis, time on y-axis
    VERTICAL = "vertical"  # Date on y-axis, time on x-axis


class OutputFormat(Enum):
    SVG = "svg"
    PDF = "pdf"
    PNG = "png"


# ---------------------------------------------------------------------------
# Date range
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DateRange:
    """Inclusive date range."""

    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            msg = f"start ({self.start}) must not be after end ({self.end})"
            raise ValueError(msg)

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


# ---------------------------------------------------------------------------
# Core geometry types — the calc→render boundary
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TimePoint:
    """A single computed event time, localised to the observer's timezone.

    ``wall_clock`` is the local datetime including DST.
    ``is_dst`` indicates whether daylight saving time is active.
    """

    wall_clock: datetime
    is_dst: bool


@dataclass(frozen=True)
class CurveSegment:
    """A contiguous run of daily event times forming a smooth curve.

    DST transitions split year-long curves into multiple segments.
    Each segment has consistent DST state (no discontinuities within).
    """

    points: list[TimePoint]
    label: str  # e.g. "Sunrise", "Venus rise"


@dataclass(frozen=True)
class CurvePair:
    """Two curves bounding a filled region (band).

    For twilight bands, ``upper`` is the evening curve and ``lower``
    is the morning curve.  The area between them is filled.
    """

    upper: list[CurveSegment]
    lower: list[CurveSegment]
    label: str
    band_id: str  # Stable identifier for theming


@dataclass(frozen=True)
class DiscreteEvent:
    """A single notable event at a specific time."""

    time: TimePoint
    event_type: str  # Machine-readable, e.g. "solstice"
    label: str  # Human-readable, e.g. "Summer solstice"
    symbol: str = ""


@dataclass(frozen=True)
class PhaseMarker:
    """Moon phase at a specific time."""

    time: TimePoint
    phase: MoonPhase
    illumination: float  # 0.0–1.0


@dataclass(frozen=True)
class DSTTransition:
    """Records a DST transition for rendering discontinuity effects."""

    date: datetime
    offset_before_hours: float
    offset_after_hours: float
    label: str  # e.g. "AEDT → AEST"


# ---------------------------------------------------------------------------
# Top-level containers
# ---------------------------------------------------------------------------


@dataclass
class PanelData:
    """All computed ephemeris data for one panel's date range."""

    date_range: DateRange
    twilight_bands: list[CurvePair] = field(default_factory=list)
    solar_curves: list[list[CurveSegment]] = field(default_factory=list)
    planet_curves: dict[Planet, list[list[CurveSegment]]] = field(default_factory=dict)
    moon_curves: list[list[CurveSegment]] = field(default_factory=list)
    moon_phases: list[PhaseMarker] = field(default_factory=list)
    constellation_curves: list[list[CurveSegment]] = field(default_factory=list)
    discrete_events: list[DiscreteEvent] = field(default_factory=list)
    dst_transitions: list[DSTTransition] = field(default_factory=list)


@dataclass
class EphemerisData:
    """Complete calculation output for an entire poster."""

    panels: list[PanelData]
