# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Ephemewall generates ephemeris wall posters — large format images showing astronomical events across a date range for a given location. Inspired by the Stargazer's Almanac poster series. The legacy `generator.py` in the repo root is an old prototype for reference only; all active code is under `src/ephemewall/`.

## Tooling

- **Python 3.13+**, using `src/` layout
- **uv**: Package and project management
- **ruff**: Linting and formatting
- **pytest**: Testing
- **Skyfield**: Astronomical calculations (JPL DE421 ephemeris). Uses `skyfield.almanac` for event searching via `find_discrete()`/`find_maxima()`/`find_minima()`
- **PyCairo**: Rendering via Cairo's surface/context model. Same drawing code targets SVG, PDF, and PNG by swapping the surface. Requires `brew install cairo pkg-config` on macOS

## Build & Run Commands

```bash
uv sync                    # Install dependencies
uv run ruff check src/ tests/   # Lint
uv run ruff format src/ tests/  # Format
uv run pytest              # Run all tests
uv run pytest -k "name"   # Run a single test by name
uv run python -m ephemewall output.svg --lat -33.87 --lon 151.21 --start 2025-01-01 --end 2025-12-31 --tz Australia/Sydney
```

## Architecture

Three layers with well-defined boundaries:

- **`calc/`** (Skyfield): Computes astronomical events and returns `EphemerisData` — a tree of dataclasses containing `TimePoint`, `CurveSegment`, `CurvePair`, `DiscreteEvent`, and `PhaseMarker` objects. No Skyfield types escape this layer. DST transitions are detected here and curves are pre-split at boundaries (`calc/dst.py`). The `calc/engine.py:compute()` function is the single entry point.

- **`layout/`**: Maps calculated data to canvas coordinates. `projection.py` handles `(date, time) → (x, y)` mapping for both horizontal and vertical orientations. Label placement (`labels.py`, not yet implemented) will use Cairo's `text_extents()` for font metrics but will not draw.

- **`render/`** (PyCairo): Draws everything to a Cairo surface. `surfaces.py` is a factory for SVG/PDF/PNG surfaces. `bands.py` draws twilight regions as filled polygons between curve pairs. `poster.py:render()` orchestrates all drawing. Theming is in `theme.py`.

The shared data contract lives in `types.py` and `config.py` at the package root.

## Implementation Status

All five planned phases are complete. Areas for future polish:
- DST boundary visual treatment (dashed connectors rather than raw steps)
- Label density and placement refinement
- Legend (`render/legend.py` — not yet implemented)
- Vertical orientation visual polish (axis swapping works but labels untested)
- Print-quality output tuning for large poster formats
- Colour theme refinement toward the Stargazer's Almanac aesthetic

## Design Principles

- Calculation and rendering are decoupled — `EphemerisData` is the contract.
- Flexible date ranges and orientations for multi-panel wall arrangements.
- Labels and symbols must not overlap; layout algorithms handle spacing.
- Proactively suggest workflow improvements — the user is learning agentic development.

## Australian Spelling

Use Australian spelling conventions in all user-facing text, comments, and documentation.
