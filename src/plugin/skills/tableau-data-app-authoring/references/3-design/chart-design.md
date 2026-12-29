# Chart design: drawing each view

How each view is drawn so that it fits, reads, and responds. [chart-selection.md](chart-selection.md) chooses the form and its encodings in Phase 3, Step 4. This file covers the rest of that step (the label plan and interaction recorded in the spec), and Phase 4 follows it in code.

These rules describe the result, not the code. They hold for hand-written SVG, Canvas, or DOM, and for any library the user names (Vega-Lite, D3, ECharts, and so on). When a library has its own option for a rule (label overlap, tooltips, padding), use that option and check the result against the rule.

## Fit before you draw

A chart is drawn into a box that is already sized: a dashboard panel, a slide piece, a scrolling step. Work out what fits in it before choosing label sizes and counts.

1. **Measure the box** at render time, in the coordinates you draw in. In a scaled canvas (a deck), read the unscaled size (`clientWidth`, `clientHeight`), not `getBoundingClientRect()`.
2. **Take the text sizes from the container's role variables** (`--type-label`, `--type-meta`; see Chart text below).
3. **Work out the band.** For bars and rows, band = plot length ÷ item count. A label fits when band ≥ lines × label size × leading, plus the gap between labels.
4. **If it doesn't fit, change the content, not the type.** In order: one line per label (move secondary details into the tooltip or a second column), then fewer items (top N plus "Other", or a filter), then another layout (horizontal bars for long names, small multiples, a second slide or panel). Never go below the floor (`--type-floor`).

## Labels stay inside and apart

- **Every piece of text stays inside its view**, including value labels, annotations, and the last tick label. Nothing crosses into the next piece, the title, or the source line.
- **Reserve room in the scale for labels.** Leave space in the range at each end where a value label sits outside its mark. Diverging bars (profit, change) need the room on the negative side too: a label past the end of a bar that goes below zero needs as much space as one past a positive bar.
- **Value labels: outside the end of the bar, or inside it.** Put the label just past the end of the bar. When there isn't room there, put it inside the bar, near its end, with a contrasting color (design-system.md, Contrast). A label never sits on the category labels or the axis labels.
- **Category labels are one line by default.** Measure the text and truncate it with "…" at the label width. The full text goes in the tooltip and the mark's accessible name.
- **No overlaps.** Keep at least 4px (or a quarter of the label size, whichever is larger) between any two text boxes. Fix collisions by anchoring the label inward, moving it along the free axis, thinning the ticks, or labeling only the focal and end marks. Don't solve a collision by removing a label the spec requires.
- **Domains include everything drawn.** Derive each numeric domain from every observation, interval, and reference line, then pad it so the largest mark and its label fit. Bars still start at zero ([chart-selection.md](chart-selection.md), Don't lie).
- **Fit again when anything changes.** Live data brings new values and longer names, the pane can be resized, and Tableau's fonts load after first paint and have different widths from the fallback. Re-measure and redraw on resize and after `document.fonts.ready`. Fitting happens at render time, not only when you write the code.

## Chart text

Chart text uses the roles in [design-system.md](design-system.md) (Type hierarchy), read from the container's role variables. Never type a size into chart code: read the variable (`getComputedStyle(node).getPropertyValue('--type-label')`) and pass it to the library's config if there is one.

| Chart element | Role | Notes |
|---|---|---|
| Chart title | Heading | Outside the plot, above it |
| Category labels | Label | One line, truncated with "…" |
| Value labels | Label | Same family as the category labels; numbers use tabular figures |
| The focal label (the mark that carries the insight) | Label, in `font-label` and `color-accent` | One per view |
| Annotation or callout | Body or Label | States the insight, not only the value |
| Axis ticks, units, axis titles | Meta | `color-text-muted` |
| Legend | Label | Beside the chart it serves |
| Chart tooltip | Label (title row, `font-label`) and Meta (rows, `font-text`) | At screen size; see Chart tooltip below |

Inside a template, the chart keeps these rules and takes the template's sizes, so its text matches the surface. Restyle the furniture (gridlines, axis lines, padding) to the template's look if the spec asks, but keep the roles. Which layer decides what: [design-system.md](design-system.md), Style layers.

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
- **Selection and actions** follow the spec's Controls and state, and [layout-and-interaction.md](layout-and-interaction.md), Actions.

## Accessible views

- Give the chart element `role="img"` (or a group role when marks are focusable) and an accessible name that states the takeaway, for example "Profit by product line. One Machines order accounts for 93% of the loss."
- Each focusable mark has an accessible name: its category, value, and unit.
- Respect `prefers-reduced-motion`: transitions between states are instant under `reduce`.

## Record it in the spec

For each view, the Views section records a **label plan** (which labels show, the role for each, and what happens when they don't fit: truncate, top N, split) and the **interaction** (tooltip fields, hover, selection, keyboard), next to the fields chart-selection.md lists.
