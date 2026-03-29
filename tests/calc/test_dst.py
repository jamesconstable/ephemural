"""Tests for DST detection and curve splitting."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from ephemewall.calc.dst import find_dst_transitions, split_at_dst
from ephemewall.types import TimePoint


class TestFindDSTTransitions:
    def test_sydney_has_two_transitions_per_year(self) -> None:
        tz = ZoneInfo("Australia/Sydney")
        transitions = find_dst_transitions(date(2025, 1, 1), date(2025, 12, 31), tz)
        # Sydney has DST end in April and DST start in October
        assert len(transitions) == 2

    def test_sydney_april_transition(self) -> None:
        tz = ZoneInfo("Australia/Sydney")
        transitions = find_dst_transitions(date(2025, 4, 1), date(2025, 4, 15), tz)
        assert len(transitions) == 1
        t = transitions[0]
        # AEDT (UTC+11) -> AEST (UTC+10)
        assert t.offset_before_hours == 11.0
        assert t.offset_after_hours == 10.0

    def test_no_dst_timezone(self) -> None:
        tz = ZoneInfo("Australia/Brisbane")  # No DST
        transitions = find_dst_transitions(date(2025, 1, 1), date(2025, 12, 31), tz)
        assert len(transitions) == 0


class TestSplitAtDST:
    def test_no_transitions_returns_single_segment(self) -> None:
        tz = ZoneInfo("Australia/Sydney")
        points = [
            TimePoint(wall_clock=datetime(2025, 6, 1, 5, 0, tzinfo=tz), is_dst=False),
            TimePoint(wall_clock=datetime(2025, 6, 2, 5, 0, tzinfo=tz), is_dst=False),
        ]
        segments = split_at_dst(points, "Sunrise", [])
        assert len(segments) == 1
        assert len(segments[0].points) == 2

    def test_splits_at_transition(self) -> None:
        tz = ZoneInfo("Australia/Sydney")
        transitions = find_dst_transitions(date(2025, 4, 1), date(2025, 4, 15), tz)

        # Create points spanning the April DST transition
        points = [
            TimePoint(
                wall_clock=datetime(2025, 4, d, 6, 0, tzinfo=tz),
                is_dst=bool(datetime(2025, 4, d, 6, 0, tzinfo=tz).dst()),
            )
            for d in range(4, 10)
        ]

        segments = split_at_dst(points, "Sunrise", transitions)
        assert len(segments) == 2
        assert all(seg.label == "Sunrise" for seg in segments)

    def test_empty_points(self) -> None:
        segments = split_at_dst([], "Sunrise", [])
        assert len(segments) == 0
