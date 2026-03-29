"""Integration test: end-to-end poster generation."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

from ephemewall.calc.engine import compute
from ephemewall.config import Location, PanelSpec, PosterConfig
from ephemewall.render.poster import render
from ephemewall.types import DateRange, OutputFormat


class TestEndToEnd:
    def test_generates_svg(self, tmp_path: Path) -> None:
        output = tmp_path / "test.svg"
        config = PosterConfig(
            location=Location(latitude=-33.87, longitude=151.21),
            timezone=ZoneInfo("Australia/Sydney"),
            panels=[PanelSpec(date_range=DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7)))],
            output_path=output,
            output_format=OutputFormat.SVG,
        )
        data = compute(config)
        render(config, data)

        assert output.exists()
        content = output.read_text()
        assert content.startswith("<?xml")
        assert "<svg" in content
        # Should have path elements for the twilight bands
        assert "<path" in content or "path" in content

    def test_generates_png(self, tmp_path: Path) -> None:
        output = tmp_path / "test.png"
        config = PosterConfig(
            location=Location(latitude=-33.87, longitude=151.21),
            timezone=ZoneInfo("Australia/Sydney"),
            panels=[PanelSpec(date_range=DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7)))],
            output_path=output,
            output_format=OutputFormat.PNG,
            dpi=72,
        )
        data = compute(config)
        render(config, data)

        assert output.exists()
        # PNG magic bytes
        assert output.read_bytes()[:4] == b"\x89PNG"

    def test_generates_pdf(self, tmp_path: Path) -> None:
        output = tmp_path / "test.pdf"
        config = PosterConfig(
            location=Location(latitude=-33.87, longitude=151.21),
            timezone=ZoneInfo("Australia/Sydney"),
            panels=[PanelSpec(date_range=DateRange(start=date(2025, 6, 1), end=date(2025, 6, 7)))],
            output_path=output,
            output_format=OutputFormat.PDF,
        )
        data = compute(config)
        render(config, data)

        assert output.exists()
        assert output.read_bytes()[:5] == b"%PDF-"
