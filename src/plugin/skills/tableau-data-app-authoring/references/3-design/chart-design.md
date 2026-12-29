# Chart design: how each view is drawn

This file decides how each view is drawn, once [chart-selection.md](chart-selection.md) has chosen what it is: fitting it to its box, the text on it (title, labels, annotations, note, source, and the type role of each), grouped charts, tables, the tooltip, interaction, and accessibility. Read it in Phase 3, Step 4, for each view's text and label plan, and again in Phase 4 when coding. It applies on every surface: a dashboard panel, a slide, a report figure, a scrolling step.

These rules describe the result, not the code. They hold for hand-written SVG, Canvas, or DOM, and for any library the user names (Vega-Lite, D3, ECharts, and so on). When a library has its own option for a rule (label overlap, tooltips, padding, annotations), use that option and check the result against the rule.

## Fit before you draw

A chart is drawn into a box that is already sized: a dashboard panel, a slide piece, a scrolling step. Work out what fits in it before choosing label sizes and counts.

1. **Measure the box** at render time, in the coordinates you draw in. In a scaled canvas (a deck), read the unscaled size (`clientWidth`, `clientHeight`), not `getBoundingClientRect()`.
2. **Take the text sizes from the container's role variables** (`--type-label`, `--type-meta`; see Text on the chart below).
3. **Work out the band.** For bars and rows, band = plot length ÷ item count. A label fits when band ≥ lines × label size × leading, plus the gap between labels.
4. **If it doesn't fit, change the content, not the type.** In order: one line per label (move secondary details into the tooltip or a second column), then fewer items (top N plus "Other", or a filter), then another layout (horizontal bars for long names, small multiples, a second slide or panel). Never go below the floor (`--type-floor`).

## Labels stay inside and apart

- **Every piece of text stays inside its view**, including value labels, annotations, and the last tick label. Nothing crosses into the next piece, the title, or the source line.
- **Reserve room in the scale for labels.** Leave space in the range at each end where a value label sits outside its mark. Diverging bars (profit, change) need the room on the negative side too: a label past the end of a bar that goes below zero needs as much space as one past a positive bar.
- **Value labels: outside the end of the bar, or inside it.** Put the label just past the end of the bar. When there isn't room there, put it inside the bar, near its end, with a contrasting color (design-system.md, Contrast). A label never sits on the category labels or the axis labels.
- **Category labels are one line by default.** Measure the text and truncate it with "…" at the label width. The full text goes in the tooltip and the mark's accessible name.
- **No overlaps.** Keep at least 4px (or a quarter of the label size, whichever is larger) between any two text boxes. Fix collisions by anchoring the label inward, moving it along the free axis, thinning the ticks, or labeling only the focal and end marks. Don't solve a collision by removing a label the spec requires.
- **Domains include everything drawn.** Derive each numeric domain from every observation, interval, reference line, and annotation, then pad it so the largest mark and its label fit. Bars still start at zero ([chart-selection.md](chart-selection.md), Don't lie).
- **Fit again when anything changes.** Live data brings new values and longer names, the pane can be resized, and Tableau's fonts load after first paint and have different widths from the fallback. Re-measure and redraw on resize and after `document.fonts.ready`. Fitting happens at render time, not only when you write the code.

## Text on the chart

The words on a view tell the reader what it shows, where to look, and how far to trust it. Each element has a job and a type role from [design-system.md](design-system.md) (Type hierarchy), read from the container's role variables. Never type a size into chart code: read the variable (`getComputedStyle(node).getPropertyValue('--type-label')`) and pass it to the library's config if there is one.

| Element | Job | Needed | Role |
|---|---|---|---|
| Title (or group title) | What the view shows, or what it means | Always | Heading, outside the plot, above it |
| Subtitle or status line | The measure, unit, period, and filter; or the current answer, filled from the data | When the title doesn't already say them | Label, `color-text-muted` |
| Panel title | What differs between grouped panels | Grouped charts | Label, in `font-label`; one line |
| Category and value labels | Which mark is which, and its value | Always | Label, one family; numbers in tabular figures; categories one line, truncated with "…" |
| Focal label | The mark that carries the insight | One per view, at most | Label, in `font-label` and `color-accent` |
| Legend | Which color is which | Only when direct labels can't fit | Label, beside the chart it serves |
| Callout | Where to look, and why | When a mark matters more than the rest | Body or Label |
| Reference line and band labels | The benchmark or span the marks are read against | With every line or band | Meta, `color-text-muted`, at the line's end or the band's corner |
| Axis ticks, units, axis titles | How to read the scale | When the marks aren't all labeled | Meta, `color-text-muted` |
| Note | How to read it correctly | When a reader could misread it | Meta, `color-text-muted`, under the view |
| Source | Where the data came from | When the surface has no shared source line, or this view's source differs | Meta, `color-text-muted`, after the note |
| Chart tooltip | Detail on demand | Every data mark (Default interactivity) | Label (title row, `font-label`) and Meta (rows, `font-text`); see Chart tooltip |

Inside a template, the chart keeps these rules and takes the template's sizes, so its text matches the surface. Restyle the furniture (gridlines, axis lines, padding) to the template's look if the spec asks, but keep the roles. Which layer decides what: [design-system.md](design-system.md), Style layers.

### Title and subtitle

- **The title follows the message.** When the answer is known and stable (storytelling, a fixed finding), the title states it as a sentence. When the answer changes as the viewer explores, the title names the question or the measure, and a status line or annotation filled from the data states the current answer. A title never contains a typed number.
- **The title shares the work with the text around it.** When a heading above the view already states the claim (a report section heading, a slide headline, a scrolling step's text), the chart title names the measure or makes a second point. The same sentence never appears in both places. When several views sit under one heading, the heading can name a theme, and each chart title makes its own claim.
- **The subtitle carries the mechanics**, so the title can carry the meaning: "Profit ÷ sales, by region, 2022–2025". Or put the unit on the top tick only ("$1,000", then bare 750, 500…).

| Situation | Title | Subtitle or status line |
|---|---|---|
| A known finding (report, slide) | "Central keeps the least profit from each sales dollar" | "Profit ÷ sales, by region, 2022–2025" |
| The viewer explores (dashboard) | "Profit margin by region" | Status line from the data: "Lowest: Central, 7.9%" |
| A view that only orients (a map of stores) | "Stores by state" | None |

### Labels and legend

- **Direct labels beat a legend.** Put the category name next to its mark, for example at a line's end. When a legend is needed, put it next to the chart it serves.
- **A 2–4-category chart can use its title as the legend**, with the category words colored to match the marks and a second cue (an underline or swatch), so it isn't color alone.
- **Plain language:** display names, units, period context, and consistent number formats. Required information is never only in a tooltip.

### Annotations

An annotation points the reader at what to compare or where to look. It serves an author's argument ("this drop is the promo ending") and plain context alike (a target, an average, a normal range), so it belongs on exploratory views as much as on stories. The title, the direct labels, and the note are covered in their own sections; these are the marks and words added onto the plot.

| Kind | Forms | Use for |
|---|---|---|
| **Callout** | Short text beside a mark, with a thin leader line when it can't sit next to it | The one point that carries the insight: a peak, a drop, an outlier, a gap between two series, the cause of a change |
| **Reference line** | A fixed value (target, budget, break-even, an event date), or a statistic from the data (average, median, trend line) | A benchmark the marks are read against |
| **Band** | A shaded span: a period (campaign, outage, season), a target or normal range, an interval (confidence, min–max) | A range rather than a single value |
| **Marker** | A ring or dot on a mark, an enclosure around a cluster, a bracket across bars or periods, a drop line to the axis, an icon for recurring events | Grouping or pointing without more words |

**Content**

- **One point per annotation.** Say what happened and, when it's known, why: "Sales fell after the promo ended". Don't stack an observation, a cause, and a recommendation in one callout. Two or three short lines at most; longer belongs in the note or the prose.
- **A cause only when it's confirmed.** Otherwise describe the movement: "Peak in week 14" (chart-selection.md, Don't lie).
- **Every line and band is labeled where it sits**, at a line's end or a band's top corner, never only in a legend. A statistic names itself: "Median, $4.2K", "90% interval".
- **Teach by example.** On a chart that's hard to read (a scatter, many lines), annotate two or three marks so the reader learns how to read the rest.

**Look and placement**

- **Budget: one or two annotations per view**, besides the labels. More turns into noise; move the rest to the note, the tooltip, or the text around the view.
- **The main annotation leads.** It gets the focal style (`font-label`, `color-accent`, or the color of the series it's about); others stay muted. Reference lines and bands are neutral and quiet: thin or dashed strokes, light tints behind the marks, never over them.
- **Next to its subject.** Leader lines are thin, straight or with one elbow, and never cross each other or the marks. Multi-line callouts are left-aligned. Annotations follow Labels stay inside and apart.
- **Placed by data, not pixels.** In a data app, anchor each annotation to a data value and fill its text from the query by a rule (the maximum, the last value, the first crossing of the target). When the rule finds nothing (no crossing this period), leave the annotation out rather than pointing at the wrong mark.

| View | Annotation |
|---|---|
| Dashboard trend of daily orders | Dashed reference line "Target 1,200" and a band "Normal range" from the last 90 days |
| Report bar chart of profit by state | Callout on the Texas bar: "Lost $38.3K at 38% off" |
| Slide with quarterly revenue | Bracket across Q3–Q4: "+$1.2M in two quarters" |
| Scatter of discount against margin | Rings on two marks, "Binders" and "Copiers", to show how to read the rest |
| Timeline of support tickets | Band "Outage, Mar 3–5" and an event line "New release" |

### Note and source

Both are optional, and both sit under the view at the Meta role, muted, aligned to the view's left edge, the note first.

- **Note: how to read it correctly.** The calculation (rolling average, per capita, an index), filters and inclusion rules, category definitions, and as-of or pending data. One to three sentences, led by "Note:". Add one when the view will be read without its author, or when a reader could misread it; a log, truncated, or normalized scale always gets one (chart-selection.md, Don't lie).
- **Source: where the data came from.** "Source:" and the datasource name. With several, say what each supplied: "Sources: Superstore (orders); Targets sheet (goals)". When the surface already shows one source line for everything, a view adds its own only when its source differs.

Examples: "Note: Margin is profit ÷ sales on all order lines. 2025 is through Dec 15." "Note: Seven-day rolling average."

## Grouped charts

Several charts can work as one view: small multiples, a before-and-after pair, measures stacked on a shared timeline, or a row of mini charts. chart-selection.md decides when to group; this section is how. It holds on any surface: a dashboard panel, a slide, a report figure.

- **One title for the group** states the shared point or measure. Each panel gets a short panel title naming only what differs ("West", "East"; "Before", "After"), in a parallel pattern.
- **Shared scales by default**, the same x and y domains, so the panels compare at a glance. When a scale must differ, say so in the note ("Scales differ by panel").
- **The same form, size, color mapping, and label style** in every panel. One legend for the group, or direct labels on the first panel only.
- **One note and one source** for the group. A note about one panel names it by position: "Top:", "Left:".
- **Arrange by job:**

  | Job | Layout | Example |
  |---|---|---|
  | A direct comparison | 2 side by side | Margin before and after the price change |
  | One measure across categories (small multiples) | 3–6 in a row or grid, ordered by the insight (largest or the outlier first); alphabetical only when the reader looks items up | Monthly sales, one panel per region |
  | Related measures over the same period | Stacked top to bottom on a shared x axis, so events line up | Orders, discount rate, and margin by week |
  | More than about 6 | Buckets under headings that carry their count ("12 states fell more than 20%"), or a table | Sales change for every state |

- **Mini charts** (a sparkline in a table row or a KPI tile) have no axes: label the end value, keep the scale shared across the rows or say it isn't, and draw the line neutral with the focal point in the accent.
- **In a narrow pane**, panels reflow to fewer columns and keep their shared scales.

## Declutter, within reason

Cut what doesn't carry data or help read it: decoration that dominates the data, heavy gridlines, borders, and gradients that encode nothing. **Quiet the context:** when one or two series carry the point, draw the rest in the neutral grey and keep the accent for those. But minimalism isn't dogma: faint gridlines help value lookup, controlled embellishment can help memory, and accessibility always beats a lower ink count. Interaction lets you keep the first view clean and put detail on demand.

## Data tables

Defaults for a data table, once chart-selection.md has chosen one. The spec can change them:

- **Sort by header.** Each header sorts its column, and a second click reverses the order. The sort covers the whole result, not just the rendered rows.
- **Text, dates, and identifiers align left; numbers align right**, in tabular figures, with the header aligned to its column.
- **At most 100 rows rendered** (up to 500, if the spec raises it), with a row count ("Showing 100 of 4,213") and a filter or search to reach the rest. About 8 columns at most before it scrolls sideways.
- **It scrolls inside its own view**, on both axes, with a sticky header and a sticky first column. On a slide it doesn't scroll: cap it to fit.
- **Borders are a style choice:** horizontal rules (default), full grid, or none, in `color-grid` or `color-border`, always 1px. Long text truncates with "…" and keeps the full text in a tooltip.

## Chart tooltip

The chart tooltip is the tooltip of a data mark. It is part of the chart, so it follows the same layers as the chart's own text (design-system.md, Style layers): the tokens and roles decide its look, the template its sizes, and never the shell or a browser default. Other tooltips in the app (a help icon, a control hint, a shell button) are not chart tooltips and don't follow this section.

This section is the whole definition; there is no shared stylesheet. Write the CSS in the app's `styles.css` (one class, such as `.chart-tooltip`, with `role="tooltip"` on the element), or pass the same values into a library's tooltip options.

- **Look, from the general tokens.** A tooltip is a small floating panel, so it reuses the panel's tokens rather than having its own: background `color-panel` (or `color-surface`), text `color-text`, a 1px `color-border`, corners `radius-sm`, padding from the `space-*` tokens, and `var(--da-shadow-floating, none)` for depth. It uses no treatment the rest of the content doesn't use. No heavy border, no black box. The only other color is the mark's own (a swatch, or the accent for the focal mark).
- **Type, from the chart.** Two tiers, as on any small surface:
  - the title row (the mark's full name) in the chart's label family (`font-label`) at the **Label** role;
  - the rows at the **Meta** role in `font-text`: field names in `color-text-muted`, values in `color-text` with tabular figures, aligned right.

  Each tier takes the role's weight, case, and tracking from the template too, so the tooltip matches the chart's labels.
- **At screen size.** Read the role sizes from the content root and render them at the size the chart's labels appear on screen: the role size × the template's scale (1 when the content isn't scaled; a deck publishes `--deck-scale`). Never below a screen floor of about 12px.
- **Contents:** the mark's full name, its values with units, then the comparison the spec names. It adds context; nothing required lives only here (layout-and-interaction.md, Tooltips).
- **Placement.** Offset from the pointer or the focused mark, never covering the hovered mark, the focal mark, or its label. Keep it inside the pane: flip it near an edge. Append it where the template says. In a scaled stage that is outside the stage, so the slide's scale doesn't apply; there it sits in the shell's DOM, so set its family, sizes, and colors explicitly. It must never pick up the shell's interface font.

## Default interactivity

Unless the spec says a view is static, every chart responds to the pointer and the keyboard. With a library, turn on its tooltip and hover features and check them against this list. Hand-written charts build it themselves.

- **A chart tooltip on every data mark**, shown on hover *and* on keyboard focus. It names the mark and gives its values with units, then the comparison the spec names. It adds context; it doesn't hold information that appears nowhere else (layout-and-interaction.md, Tooltips).
- **Hit targets at least 32px across.** Small marks (points, thin bars) get a transparent hit area around them.
- **Hover highlights.** The hovered mark keeps its color and the others dim, without changing color assignments.
- **One shared hover for line and area charts with several series:** a vertical guide at the pointer, one marker per series where it crosses the guide, and one tooltip listing every series in legend order. Interpolate between the observations on either side of the pointer; don't snap to the nearest one.
- **Dismissal.** The tooltip hides on pointer leave and on Escape. On touch, a tap shows it and a tap elsewhere hides it.
- **Placement and look:** see Chart tooltip above.
- **Keyboard.** Marks can be reached with Tab or arrow keys, the focused mark has a visible focus ring, and Enter or Space does what a click does (select, filter, drill).
- **Data tables** sort from their headers (Data tables above); the header is a button, reachable by keyboard, and announces its sort direction.
- **Selection and actions** follow the spec's Controls and state, and [layout-and-interaction.md](layout-and-interaction.md), Actions.

## Accessible views

- Give the chart element `role="img"` (or a group role when marks are focusable) and an accessible name that states the takeaway, for example "Profit by product line. One Machines order accounts for 93% of the loss."
- Each focusable mark has an accessible name: its category, value, and unit.
- Respect `prefers-reduced-motion`: transitions between states are instant under `reduce`.

## Record it in the spec

For each view, next to what chart-selection.md records, the Views section records how it is drawn:

- **Text:** the title (and subtitle or status line), each annotation (its kind, the rule that places it, its text), and the note and source if any.
- **Label plan:** which labels show, the role for each, and what happens when they don't fit (truncate, top N, split).
- **Grouping**, for grouped charts: the panels, their order, and whether the scales are shared.
- **Table settings**, for a data table: its columns, default sort, row cap, and border style.
- **Interaction:** tooltip fields, hover, selection, and keyboard.
