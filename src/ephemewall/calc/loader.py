"""Skyfield data file management.

Downloads and caches JPL ephemeris files on first use.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

from skyfield.api import Loader
from skyfield.jpllib import SpiceKernel
from skyfield.timelib import Timescale

_DATA_DIR = Path.home() / ".cache" / "ephemewall"
_LOADER = Loader(str(_DATA_DIR))

# DE421 is a lightweight (~17 MB) ephemeris covering 1900–2050.
# Sufficient for wall poster date ranges.
_EPHEMERIS_FILE = "de421.bsp"


def get_loader() -> Loader:
    """Return the shared Skyfield data loader."""
    return _LOADER


@cache
def get_timescale() -> Timescale:
    """Return a cached Skyfield timescale."""
    return _LOADER.timescale()


@cache
def get_ephemeris() -> SpiceKernel:
    """Load and cache the JPL ephemeris."""
    return _LOADER(_EPHEMERIS_FILE)
