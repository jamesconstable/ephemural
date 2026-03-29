"""Observer location setup for Skyfield calculations."""

from __future__ import annotations

from skyfield.api import wgs84
from skyfield.toposlib import GeographicPosition

from ephemewall.config import Location


def make_observer(location: Location) -> GeographicPosition:
    """Create a Skyfield geographic position from a Location config."""
    return wgs84.latlon(
        location.latitude,
        location.longitude,
        elevation_m=location.elevation,
    )
