"""Calculation engine — orchestrates all astronomical calculations.

This is the single entry point for the calculation layer.
"""

from __future__ import annotations

from ephemewall.calc.constellations import compute_constellation_transits
from ephemewall.calc.eclipses import compute_eclipses
from ephemewall.calc.loader import get_ephemeris
from ephemewall.calc.lunar import compute_lunar_apsides, compute_moon_curves, compute_moon_phases
from ephemewall.calc.meteors import compute_visible_showers
from ephemewall.calc.observer import make_observer
from ephemewall.calc.planets import compute_planet_curves, compute_planet_discrete_events
from ephemewall.calc.solar import (
    compute_solar_curves,
    compute_solstices_equinoxes,
    compute_twilight_bands,
)
from ephemewall.config import PanelSpec, PosterConfig
from ephemewall.types import CurveSegment, EphemerisData, PanelData, Planet


def compute(config: PosterConfig) -> EphemerisData:
    """Run all astronomical calculations for the given configuration.

    Iterates over panels, calls calc modules based on feature toggles,
    and assembles PanelData.
    """
    ephemeris = get_ephemeris()
    observer = make_observer(config.location)

    panels = [
        _compute_panel(config, panel_spec, observer, ephemeris) for panel_spec in config.panels
    ]

    return EphemerisData(panels=panels)


def _compute_panel(
    config: PosterConfig,
    panel_spec: PanelSpec,
    observer: object,
    ephemeris: object,
) -> PanelData:
    """Compute all data for a single panel."""
    dr = panel_spec.date_range

    # Solar — always computed
    twilight_bands = compute_twilight_bands(
        observer,
        ephemeris,
        dr.start,
        dr.end,
        config.timezone,  # type: ignore[arg-type]
    )
    solar_curves = compute_solar_curves(
        observer,
        ephemeris,
        dr.start,
        dr.end,
        config.timezone,  # type: ignore[arg-type]
    )
    discrete_events = compute_solstices_equinoxes(
        ephemeris,
        dr.start,
        dr.end,
        config.timezone,  # type: ignore[arg-type]
    )

    # Planets
    planet_curves: dict[Planet, list[list[CurveSegment]]] = {}
    if config.include_planets:
        for planet in Planet:
            planet_curves[planet] = compute_planet_curves(
                planet,
                observer,
                ephemeris,
                dr.start,
                dr.end,
                config.timezone,  # type: ignore[arg-type]
            )
            discrete_events.extend(
                compute_planet_discrete_events(
                    planet,
                    ephemeris,
                    dr.start,
                    dr.end,
                    config.timezone,  # type: ignore[arg-type]
                )
            )

    # Moon
    moon_curves: list[list[CurveSegment]] = []
    moon_phases = []
    if config.include_moon:
        moon_curves = compute_moon_curves(
            observer,
            ephemeris,
            dr.start,
            dr.end,
            config.timezone,  # type: ignore[arg-type]
        )
        moon_phases = compute_moon_phases(
            ephemeris,
            dr.start,
            dr.end,
            config.timezone,  # type: ignore[arg-type]
        )
        discrete_events.extend(
            compute_lunar_apsides(
                ephemeris,
                dr.start,
                dr.end,
                config.timezone,  # type: ignore[arg-type]
            )
        )

    # Eclipses
    if config.include_eclipses:
        discrete_events.extend(
            compute_eclipses(
                ephemeris,
                dr.start,
                dr.end,
                config.timezone,  # type: ignore[arg-type]
            )
        )

    # Meteor showers
    constellation_curves: list[list[CurveSegment]] = []
    if config.include_meteors:
        discrete_events.extend(
            compute_visible_showers(
                observer,
                ephemeris,
                dr.start,
                dr.end,
                config.timezone,  # type: ignore[arg-type]
            )
        )

    # Constellation transits
    if config.include_constellations:
        constellation_curves = compute_constellation_transits(
            observer,
            ephemeris,
            dr.start,
            dr.end,
            config.timezone,  # type: ignore[arg-type]
        )

    return PanelData(
        date_range=dr,
        twilight_bands=twilight_bands,
        solar_curves=solar_curves,
        planet_curves=planet_curves,
        moon_curves=moon_curves,
        moon_phases=moon_phases,
        constellation_curves=constellation_curves,
        discrete_events=discrete_events,
    )
