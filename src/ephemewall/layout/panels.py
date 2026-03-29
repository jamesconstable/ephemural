"""Multi-panel layout calculations.

Computes the horizontal placement of each panel on the canvas, with
gaps between panels for visual separation.  Each panel is an independent
date range that gets its own x-region.
"""

from __future__ import annotations

from dataclasses import dataclass

from ephemewall.layout.constants import (
    MARGIN_LEFT,
    MARGIN_RIGHT,
    POINTS_PER_DAY,
)
from ephemewall.types import DateRange, PanelData

# Gap between panels in points
PANEL_GAP = 15.0


@dataclass(frozen=True)
class PanelLayout:
    """Horizontal placement of one panel on the canvas."""

    index: int
    date_range: DateRange
    x_offset: float  # Left edge of this panel's drawable area (points)
    width: float  # Width of this panel's drawable area (points)
    label: str = ""


def compute_panel_layouts(
    panels: list[PanelData],
    panel_labels: list[str],
) -> list[PanelLayout]:
    """Compute the x-placement of each panel.

    Panels are laid out left-to-right in the order given, with a gap
    between each pair.
    """
    layouts: list[PanelLayout] = []
    x = MARGIN_LEFT

    for i, panel in enumerate(panels):
        days = (panel.date_range.end - panel.date_range.start).days + 1
        panel_width = days * POINTS_PER_DAY

        label = panel_labels[i] if i < len(panel_labels) else ""
        layouts.append(
            PanelLayout(
                index=i,
                date_range=panel.date_range,
                x_offset=x,
                width=panel_width,
                label=label,
            )
        )

        x += panel_width + PANEL_GAP

    return layouts


def compute_total_width(layouts: list[PanelLayout]) -> float:
    """Compute the total canvas width from panel layouts."""
    if not layouts:
        return MARGIN_LEFT + MARGIN_RIGHT
    last = layouts[-1]
    return last.x_offset + last.width + MARGIN_RIGHT
