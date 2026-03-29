"""Visual themes: colours, stroke styles, and fonts.

Themes are immutable dataclasses that define the complete visual style of a
poster.  The renderer looks up colours and styles by band_id or curve label.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Colour:
    """RGBA colour with components in 0.0–1.0 range."""

    r: float
    g: float
    b: float
    a: float = 1.0

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.r, self.g, self.b, self.a)


@dataclass(frozen=True)
class StrokeStyle:
    """Line style for curves and borders."""

    colour: Colour
    width: float = 0.5  # Points
    dash_pattern: list[float] | None = None  # None = solid


@dataclass(frozen=True)
class Theme:
    """Complete visual theme for the poster."""

    # Twilight band fills — keyed by band_id
    band_fills: dict[str, Colour] = field(default_factory=dict)

    # Curve stroke styles — keyed by label or identifier
    curve_styles: dict[str, StrokeStyle] = field(default_factory=dict)

    # Background
    background: Colour = Colour(0.98, 0.98, 1.0)

    # Label font
    label_font_family: str = "sans-serif"
    label_font_size: float = 7.0  # Points
    label_colour: Colour = Colour(0.2, 0.2, 0.2)

    # Border
    border_style: StrokeStyle = StrokeStyle(colour=Colour(0.0, 0.0, 0.0), width=1.0)

    # DST discontinuity
    dst_gap_style: StrokeStyle = StrokeStyle(
        colour=Colour(0.5, 0.5, 0.5, 0.6),
        width=0.3,
        dash_pattern=[2.0, 2.0],
    )


# ---------------------------------------------------------------------------
# Built-in themes
# ---------------------------------------------------------------------------

_VENUS_COLOUR = Colour(1.0, 1.0, 1.0)
_JUPITER_COLOUR = Colour(0.9, 0.8, 0.5)
_SATURN_COLOUR = Colour(0.8, 0.7, 0.4)
_MARS_COLOUR = Colour(1.0, 0.4, 0.3)
_MERCURY_COLOUR = Colour(0.7, 0.5, 0.8)
_URANUS_COLOUR = Colour(0.5, 0.9, 0.9)
_NEPTUNE_COLOUR = Colour(0.4, 0.5, 0.9)
_MOON_COLOUR = Colour(0.8, 0.8, 0.6)

_TRANSIT_DASH = [1.5, 2.0]
_MOON_DASH = [1.0, 1.5]


def _planet_styles(
    name: str,
    colour: Colour,
    width: float = 0.5,
) -> dict[str, StrokeStyle]:
    """Generate rise/set/transit styles for a planet."""
    return {
        f"{name} rise": StrokeStyle(colour=colour, width=width),
        f"{name} set": StrokeStyle(colour=colour, width=width),
        f"{name} transit": StrokeStyle(
            colour=colour, width=width * 0.6, dash_pattern=_TRANSIT_DASH
        ),
    }


STARGAZER = Theme(
    band_fills={
        "civil": Colour(0.50, 0.50, 1.00),
        "nautical": Colour(0.15, 0.15, 0.80),
        "astronomical": Colour(0.05, 0.05, 0.50),
        "night": Colour(0.00, 0.00, 0.20),
    },
    background=Colour(0.98, 0.98, 1.00),
    curve_styles={
        "Sunrise": StrokeStyle(colour=Colour(0.9, 0.6, 0.1), width=0.8),
        "Sunset": StrokeStyle(colour=Colour(0.9, 0.3, 0.1), width=0.8),
        **_planet_styles("Mercury", _MERCURY_COLOUR, 0.5),
        **_planet_styles("Venus", _VENUS_COLOUR, 0.6),
        **_planet_styles("Mars", _MARS_COLOUR, 0.5),
        **_planet_styles("Jupiter", _JUPITER_COLOUR, 0.6),
        **_planet_styles("Saturn", _SATURN_COLOUR, 0.5),
        **_planet_styles("Uranus", _URANUS_COLOUR, 0.4),
        **_planet_styles("Neptune", _NEPTUNE_COLOUR, 0.4),
        "Moon rise": StrokeStyle(colour=_MOON_COLOUR, width=0.4, dash_pattern=_MOON_DASH),
        "Moon set": StrokeStyle(colour=_MOON_COLOUR, width=0.4, dash_pattern=_MOON_DASH),
    },
)

_THEMES: dict[str, Theme] = {
    "stargazer": STARGAZER,
}


def get_theme(name: str) -> Theme:
    """Look up a named theme.

    Raises:
        ValueError: If the theme name is not recognised.
    """
    if name not in _THEMES:
        available = ", ".join(sorted(_THEMES))
        msg = f"Unknown theme {name!r}. Available: {available}"
        raise ValueError(msg)
    return _THEMES[name]
