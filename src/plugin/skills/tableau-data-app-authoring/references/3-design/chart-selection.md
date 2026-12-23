# Chart selection and encoding

Rules for choosing and encoding each view (Phase 3, Step 4). Choose by the analytical task, the data shape, the audience, and the available space, not by novelty. Colors come from the tokens ([design-system.md](design-system.md)). How a view is drawn (fitting its labels, chart text, and default interactivity) is in [chart-design.md](chart-design.md).

## Choose the form by task

| Task | Strong default | Conditions and alternatives |
| --- | --- | --- |
| Trend over ordered time | Line | Bars for few discrete periods. Small multiples for many series |
| Category comparison or rank | Sorted horizontal bar | Aggregate or filter when labels become unreadable |
| Part-to-whole | 100% stacked bar | A simple pie only under the pie gate below |
| Distribution | Histogram, box plot, strip or dot plot | Simplify annotation for nontechnical audiences without hiding the spread |
| Relationship | Scatter plot | Add a reference or fit line only when meaningful. Don't imply causation |
| Variance from target | Diverging bar or bullet chart | Define the target and the favorable direction explicitly |
| Current value | KPI tile with a comparison | Include the period, unit, benchmark, and favorable direction |
| Exact lookup of a few values | Small table with the key cells emphasized | Not a chart |
| Geography | Dot map with latitude and longitude | The sandbox has no mapping library. Without coordinates, or when precise comparison matters, use ranked bars |
| Status or exception | Table, dot plot, bullet, or labeled indicator | Pair color with text, an icon, or a shape |

When several forms would work, prefer them in this order: bar (when unsure, a *sorted* horizontal bar is the safest default), line, scatter, text or number, heatmap, area (only when volume adds meaning; stacked for part-to-whole), pie (rarely).

One number is a KPI tile, not a chart: a one-bar chart or a two-slice pie says what a number with its comparison says, with more ink.

### Locked thresholds

- Trend: more than 8 periods, a line; 8 or fewer, columns.
- Trend with 2–3 measures on one scale, multiple lines; 4 or more, small multiples; very different scales, separate charts.
- Category comparison: 3–20 categories, a sorted horizontal bar; over 20, the top 10 plus a filter for the rest.
- A rank or comparison is always sorted by value, not alphabetically.

### Guardrails

**Block (replace with a better form):** 3D charts; pies with more than 5 slices; dual axes without a stated reason; bars with a non-zero baseline; alphabetical sort on ranked data.

**Warn (offer an alternative):** more than 6 line series; lines connecting unordered categories; radar charts; gauges where a KPI tile or bullet chart works; tables when the question is about a pattern.

**Pie gate:** allow a pie only with 2–5 parts that sum to a meaningful whole, part-to-whole as the main message, clear labels, and no multiple pies.

Don't set chart-count absolutes. The audience's attention, the pane, and the item's priority set how many views fit.

## Encode by the judgment the viewer must make

People decode encodings with different accuracy. Most to least accurate:

1. Position along a common scale (aligned bars, dot plots)
2. Position along non-aligned identical scales (small multiples)
3. Length, direction, angle
4. Area (bubbles, treemaps)
5. Volume, curvature (3D)
6. Color saturation or shading

So for any value the viewer must read *precisely*, use position. Use color and size only for secondary, low-precision encoding. A shared axis beats a dual axis. For "spot the cluster, outlier, or shape" rather than a precise readout, a dense scatter or heatmap can beat a long bar list: match the encoding to the question.

Mistakes to avoid: lines on unordered categories (false continuity); unsorted bars; more than 7 color categories (group into "Other"); non-stacked areas with 3+ series (occlusion); filled maps when a bar answers more precisely; fine distinctions encoded by bubble size (a ~10% size change is the smallest difference people notice).

## Don't lie

- **Bars start at zero.** Bar length encodes from a common baseline, and a truncated axis inflates the ratio. Lines encode by position, so a non-zero baseline can be legitimate *if it is labeled*.
- **No deceptive dual axis.** Two unrelated measures on independent scales can be made to cross anywhere. Prefer a shared axis, or index both to % change. If you must use a dual axis, synchronize and label it.
- **Area and size are rough only.** Doubling a value doubles a bubble's area, but the radius grows as √, so viewers over-read big bubbles.
- **Log scales, truncated axes, and normalized values** need a clear label and a reason.
- **Show provenance and uncertainty.** Show the datasource name and an as-of time. Where relevant, show a reference band or interval and the sample size. A number with no target, prior, or benchmark is hard to judge.
- **Don't imply causation** from a scatter and a trend line without a caveat.

## Title and annotate

- **The title follows the message** (design-data-app.md, Step 4): a sentence that states the answer when the answer is known and stable; the question or measure, with a data-filled status line, when the viewer drives the answer. Never a typed number.
- **Direct labels beat a legend.** Put the category name next to its mark, for example at a line's end. When a legend is needed, put it next to the chart it serves. A 2–4-category chart can use its title as the legend, with the category words colored to match the marks.
- **Reference lines and bands give context:** target, prior period, average, a good or bad range.
- **Callouts spotlight the point.** Annotate the one mark that carries the insight with the insight and its implication, not just its value.
- **Labels in plain language:** display names, units, period context, and consistent number formats. Required information is never only in a tooltip.

## Declutter, within reason

Cut what doesn't carry data or help read it: decoration that dominates the data, heavy gridlines, borders, and gradients that encode nothing. But minimalism isn't dogma: faint gridlines help value lookup, controlled embellishment can help memory, and accessibility always beats a lower ink count. Interaction lets you keep the first view clean and put detail on demand.

## Specify each view

For each view, the spec records: the region and item it serves, the form, the fields and aggregation (by query id), the sort or order, the benchmark, the encodings, the title and key labels, the label plan and interaction ([chart-design.md](chart-design.md)), and the caveat that would invalidate the choice.
