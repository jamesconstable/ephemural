"""DST detection and curve splitting.

The calculation layer detects DST transitions and pre-splits curves at those
boundaries.  The render layer receives pre-split CurveSegment lists and draws
each segment as a continuous path, handling gaps between segments with whatever
visual treatment the theme dictates.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from ephemewall.types import CurveSegment, DSTTransition, TimePoint


def find_dst_transitions(
    start: date,
    end: date,
    tz: ZoneInfo,
) -> list[DSTTransition]:
    """Scan a date range for DST transitions.

    Walks day-by-day comparing UTC offsets to detect changes.
    """
    transitions: list[DSTTransition] = []
    current = start
    one_day = timedelta(days=1)

    prev_dt = datetime.combine(current, time(12, 0), tzinfo=tz)
    prev_offset = prev_dt.utcoffset()
    current += one_day

    while current <= end:
        curr_dt = datetime.combine(current, time(12, 0), tzinfo=tz)
        curr_offset = curr_dt.utcoffset()

        if curr_offset != prev_offset and prev_offset is not None and curr_offset is not None:
            transitions.append(
                DSTTransition(
                    date=curr_dt,
                    offset_before_hours=prev_offset.total_seconds() / 3600,
                    offset_after_hours=curr_offset.total_seconds() / 3600,
                    label=f"UTC{_format_offset(prev_offset)} → UTC{_format_offset(curr_offset)}",
                )
            )

        prev_offset = curr_offset
        current += one_day

    return transitions


def split_at_dst(
    points: list[TimePoint],
    label: str,
    transitions: list[DSTTransition],
) -> list[CurveSegment]:
    """Split a contiguous list of TimePoints into CurveSegments at DST boundaries.

    Each resulting segment has consistent DST state.
    """
    if not points:
        return []

    if not transitions:
        return [CurveSegment(points=points, label=label)]

    transition_dates = {t.date.date() for t in transitions}
    segments: list[CurveSegment] = []
    current_segment: list[TimePoint] = []

    for point in points:
        point_date = point.wall_clock.date()

        if current_segment and point_date in transition_dates:
            # DST changed — close the current segment and start a new one
            segments.append(CurveSegment(points=current_segment, label=label))
            current_segment = []

        current_segment.append(point)

    if current_segment:
        segments.append(CurveSegment(points=current_segment, label=label))

    return segments


def _format_offset(offset: timedelta) -> str:
    """Format a UTC offset as e.g. '+11:00'."""
    total_seconds = int(offset.total_seconds())
    sign = "+" if total_seconds >= 0 else "-"
    total_seconds = abs(total_seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    return f"{sign}{hours}:{minutes:02d}"
