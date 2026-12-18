# Chart selection

> Adapted from the Tableau visualization advisor. Step 4 of [design-flow.md](design-flow.md) uses it. Where [design-data-app.md](design-data-app.md) differs, this file wins.

Choose by analytical task, data shape, audience, and available space—not by novelty.

| Task | Strong default | Conditions and alternatives |
| --- | --- | --- |
| Trend over ordered time | line | use bars for few discrete periods; use small multiples for many series |
| Category comparison/rank | sorted horizontal bar | aggregate or filter when labels become unreadable |
| Part-to-whole | 100% stacked bar | simple pie only for a few clearly different parts when angle judgment is acceptable |
| Distribution | histogram, box plot, strip/dot plot | simplify annotation for nontechnical audiences without hiding spread |
| Relationship | scatter plot | add reference/fit only when meaningful; avoid implying causation |
| Variance from target | diverging bar or bullet chart | define target and favorable direction explicitly |
| Current KPI | KPI card with comparison | include period, unit, benchmark, and favorable direction |
| Geography | symbol/filled map | prefer bars when precise comparison matters or geography is incidental |
| Status/exception | table, dot plot, bullet, or labeled indicator | pair color with text/icon/shape |

## Locked thresholds

- Trend: more than 8 periods, line; 8 or fewer, columns.
- Trend with 2–3 measures on one scale, multi-line; 4 or more measures, small multiples; very different scales, separate charts.
- Category comparison: 3–20 categories, sorted horizontal bar; over 20, top 10 plus a filter for the rest.
- Rank or comparison is always sorted by value, not alphabetically.
- Bars start at zero. Lines may truncate the axis if labeled.

## Guardrails

**Block (replace with a better form):** 3D charts; pies with more than 5 slices; dual axes without a stated reason; bars with a non-zero baseline; alphabetical sort on ranked data.

**Warn (offer an alternative):** more than 6 line series; lines connecting unordered categories; radar charts; gauges where a KPI card or bullet chart works; tables when the question is about a pattern.

**Pie gate:** allow a pie only with 2–5 parts that sum to a meaningful whole, part-to-whole as the main message, clear labels, and no multiple pies.

- Avoid decorative distortion and unlabeled dual axes.
- Avoid many overlapping lines; select/highlight, facet, or summarize.
- Do not use a gauge when a bullet chart or KPI card communicates status more compactly.
- Limit categorical color to a legible, consistent set; use position for comparison.
- Use a dual axis only when the relationship warrants shared visual space, scales are disclosed, and marks are distinguishable.
- Use log scales, truncated axes, or normalized values only with clear labels and a reason.
- Avoid chart-count absolutes. Use audience attention, viewport, and question priority to determine capacity.

For each recommended view specify question, mark/chart, fields and aggregation, sort/order, benchmark, encodings, key labels, and the caveat that would invalidate the choice.

## In a coded data app

- **You draw every mark.** Simple forms (bars, lines, dots, KPI tiles, tables) are plain SVG or DOM; see [design-system.md](design-system.md), "Which library".
- **One number is a KPI tile, not a chart.** A one-bar chart or a two-slice pie says what a number with its comparison says, with more ink.
- **Exact lookup of a few values is a small table** with the key cells emphasized, not a chart.
- **Maps:** there is no mapping library in the sandbox. Draw a dot map only when latitude and longitude exist; otherwise use ranked bars.
