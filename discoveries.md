# Discoveries

Notes on surprises, challenges, and interesting things learnt during development.

## The midnight-wrapping projection trick

The single hardest rendering bug was getting the twilight bands to fill the
correct region. The naive approach — draw a polygon between sunset and sunrise
on the same day — fills the *daytime* region, not the *nighttime* one. The
nighttime region wraps through midnight, which isn't a natural polygon.

The original `generator.py` had a brilliant solution buried in `date_to_point`:

```python
if date.hour >= 12:
    day_diff += 1
    time_diff += 24
```

PM events are shifted one day to the right on the x-axis. This means sunset on
January 1st is plotted at the same x-coordinate as sunrise on January 2nd. The
y-axis then runs from latest sunrise (top) down through midnight to earliest
sunset (bottom). With this transform, each vertical column represents a single
*night* — dusk at the bottom, midnight in the middle, dawn at the top — and
the nighttime polygon becomes a simple closed shape: trace the sunset curve
forward, sunrise curve backward, close.

It took three attempts to get this right. The first attempt used a naive
24-hour window with AM times shifted by +24h, which created the correct shape
at some times of year but inverted it at others. The second attempt tried
wrapping the polygon around the canvas edges, which was fundamentally wrong.
The third attempt finally implemented the PM day-shift trick, and everything
clicked.

## Skyfield's timezone-agnostic search windows

The first implementation of `_compute_rise_set_pair` iterated day-by-day using
UTC midnight windows and checked `local_date == current` to bin events. This
worked perfectly for locations west of UTC (like the Americas) but produced
*zero* sunrise points for Sydney.

The reason: Sydney is UTC+11. Sunrise at 5:30 AM AEDT is 18:30 UTC the
*previous day*. The search window starting at midnight UTC on January 2nd
completely missed the sunrise that occurred at 18:30 UTC on January 1st (which
is 5:30 AM on January 2nd local time).

The fix was to abandon the per-day search entirely and use a single
`find_discrete()` call over the full date range, then bin the results by local
date. This is both simpler and more correct.

**Lesson:** when working with astronomical calculations, always think in local
time for date binning and UTC for computation windows. Never mix the two.

## DST creates visual steps, not errors

Initial instinct was to treat DST transitions as a problem to smooth over. But
looking at the Stargazer's Almanac reference, DST transitions *should* create
visible steps in the curves — that's the physically correct representation.
The clock changes by an hour, so all rise/set times jump by an hour.

The pre-splitting of curves at DST boundaries (which was designed for rendering
dashed connectors between segments) turned out to cause more visual problems
than it solved for band fills. Flattening all segments back into one continuous
polygon and letting the 1-hour y-jump show as a vertical step was the right
approach. The DST segments are still useful metadata for future visual
treatments (annotations, dashed connectors), but for the base band fill they
just need to be drawn continuously.

## Moon rise/set is surprisingly irregular

Unlike the sun, which rises and sets exactly once per day (at non-polar
latitudes), the moon can rise 0 or 2 times in a single day. This is because
the lunar day is ~24h 50min, so the moon's rise time slips later by about 50
minutes each day. Eventually it slips past midnight and there's a day with no
moonrise, followed by a day with two.

This means moon curves naturally have gaps — you can't just connect 365 points
in a line. The curve splits into segments wherever a day is missing, creating a
pattern of sweeping diagonal lines that reset periodically. This is actually
one of the most visually distinctive features of the Stargazer's Almanac.

## Cairo's SVG text rendering

Cairo renders text into SVG as individually positioned glyphs rather than
semantic `<text>` elements. This means the SVG output isn't easily editable in
tools like Inkscape — you can't click on a label and retype it. For a wall
poster that's generated programmatically this is fine, but it's worth knowing
if you ever want to do post-processing.

## Skyfield's `oppositions_conjunctions` for inner planets

For outer planets (Mars–Neptune), `oppositions_conjunctions` returns exactly
what you'd expect: events where the planet is at opposition (opposite the Sun)
or conjunction (same direction as the Sun). But for inner planets (Mercury and
Venus), opposition doesn't occur — they never appear opposite the Sun. Instead,
Skyfield returns the points of maximum elongation, which needed different
labelling in the discrete events code.

## Circular imports in layout modules

Adding multi-panel support created a circular import: `projection.py` imported
from `panels.py` (for `PanelLayout` and layout computation), and `panels.py`
imported from `projection.py` (for the layout constants `MARGIN_LEFT`,
`POINTS_PER_DAY`, etc.).

The fix was straightforward — extract the shared constants into a
`layout/constants.py` module that both can import from. This is a common Python
pattern, but it's easy to miss when you're adding dependencies between modules
that previously didn't depend on each other.

**Lesson:** when two modules in the same package start needing each other's
symbols, extract the shared bits into a third module immediately rather than
hoping `from __future__ import annotations` will save you (it won't — circular
imports fail at module load time, not annotation evaluation time).

## Canvas dimensions are data-dependent

The old `generator.py` computed `earliest-set` and `latest-rise` from the data
to determine the canvas height. This is necessary because the time range
visible on the poster depends on the latitude and time of year — a tropical
location has a narrower range (sunrise and sunset are close to 6 AM/6 PM year
round) while a high-latitude location needs a much taller canvas to show the
extreme variation.

This creates a chicken-and-egg: you need to compute the data before you know
how big the canvas should be. The `compute_extents()` function scans all
computed event times to find the extremes, then derives the canvas dimensions.
This is why rendering is a two-pass process: compute → measure → project →
draw.

## Constellation transits: sidereal extrapolation

The naive approach to computing star transit times — sampling 144 positions per
day per star for 365 days × 16 stars = ~840,000 Skyfield position calculations
— was painfully slow (several minutes for a full year).

But fixed stars have a beautiful property: their transit time drifts by exactly
the sidereal-solar day difference (~3m 55.9s earlier each day). So we only need
*one* accurate transit calculation per star (via the 144-sample search), then
extrapolate forward and backward by adding `1 day - 3m55.9s` per step.

This reduced 840,000 Skyfield calls to just 16 × 144 = 2,304 — a ~365x
speedup. The full-year render with all features (16 stars, 7 planets, moon,
eclipses, meteors) now completes in ~15 seconds.

## Eclipse detection without built-in support

Skyfield v1.54 doesn't have a built-in eclipse detection API (there's an open
issue from 2019). Rather than pulling in another library, we implemented
eclipses by sampling the Sun-Moon angular separation every 6 hours and finding
local minima:

- Solar eclipse: Sun-Moon separation drops below ~1.5°
- Lunar eclipse: Sun-Moon separation rises above ~178.5° (Moon near antisolar
  point)

This is approximate — it detects that an eclipse occurs *somewhere on Earth*,
not at the observer's location. For a wall poster this is the right level of
detail. The classification (total/annular/partial and total/partial/penumbral)
is based on the minimum separation angle, which correlates roughly with eclipse
type.

## Meteor shower visibility is latitude-dependent

A shower's radiant must be above the horizon for meteors to be visible. The
Perseids (declination +58°) are spectacular from the Northern Hemisphere but
barely visible from Sydney at -33.87° — the radiant barely clears the horizon.
Meanwhile, the Alpha Centaurids (declination -59°) are a Southern Hemisphere
exclusive.

We check visibility by computing the radiant's altitude at local midnight on
the peak date. If it's above 10°, the shower is included. This naturally
filters the dataset to showers actually visible from the observer's latitude.
