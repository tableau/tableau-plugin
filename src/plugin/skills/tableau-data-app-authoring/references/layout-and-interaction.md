# Layout and interaction

> Adapted from the Tableau visualization advisor for coded data apps. Templates add to this; they don't replace it.

## Page architecture

Use a consistent grid. Put orientation and current context first, then decision-critical KPIs/views, then monitoring and diagnostic content. Give the primary view the most space. Use spacing and alignment rather than boxes around every object.

A typical desktop page may contain:

1. title, scope, data-through timestamp, and essential controls;
2. compact KPI row;
3. primary view plus one or two supporting views;
4. definitions, source note, and update context.

This is a pattern, not a mandatory template. The app’s reading direction, locale, pane size, and task may require another flow.

## Pane sizes (starting points)

A data app fills the pane Tableau gives it, and viewers can resize that pane. Design for a narrow and a wide pane, and check both after publishing. Starting points: default desktop 1400 × 900, widescreen or TV 1920 × 1080, tablet landscape 1024 × 768, portrait 768 × 1024. When the app sits in a dashboard zone, match that zone’s dimensions and confirm them with whoever owns the page.

## KPI tiers

Define the metric hierarchy before placing anything.

- **Primary (2–4):** what the audience checks first. Test: which number do they quote in meetings, which number triggers action if it moves, what do they ask first on Monday. Show with a comparison and favorable direction, top of the page.
- **Secondary (2–4, optional):** explain why a primary moved or give context to read it. Smaller, below or beside.
- **Detail:** values inside charts, axes, and tooltips.

## Locked defaults

Use these numbers unless the user's constraints or the data say otherwise. State any departure.

- Primary view takes about 40–50% of the viz area. Nothing lower priority sits above it on page 1.
- Put filters above or beside the views they control, never below.
- Filter control by distinct values: up to 7, buttons or a single-select list; 8–30, dropdown; over 30, type-ahead search only. If the count is unknown, say so and default to a dropdown.
- Provide a visible reset once more than two controls or actions change the view.
- Every chart gets a specified tooltip (field order, formats, comparison).
- Title is descriptive, and the data-through date is visible on page 1.
- Dark backgrounds only when the user's brand requires them.

## Pages and responsive behavior

Use distinct pages when the audience or analytical mode changes: overview, diagnosis, operational detail, or methodology. Name pages by purpose.

For each target viewport specify what reflows, simplifies, moves, or is removed. Preserve critical context and touch targets. A data app is plain HTML and CSS, so responsive behavior is yours to write (flex or grid with minimum and maximum widths, and a stated order for what stacks first); nothing reflows automatically.

## Filters and actions

Every visible filter must support a likely decision. Define control type, default, scope, placement, and empty state. Use searchable controls only if the actual value set warrants them. When more than two controls/actions alter the view, provide a discoverable reset and visible active-filter context.

For each action state:

- source and trigger;
- action type (filter, highlight, navigate, or an external call, which needs a declared origin; see [external-apis.md](external-apis.md));
- target(s);
- behavior on clearing/no selection;
- visual affordance and keyboard/touch alternative where applicable.

Adjustable controls such as sliders and steppers are reachable and operable by keyboard (arrow keys step the value, Home and End jump to the limits, Escape cancels an edit in progress), show a live readout of the value while it changes, and have a visible way back to the default.

Do not hide critical facts behind hover. Tooltips should add context rather than repeat labels; specify their field order, formatting, comparison, and action cue. Viz-in-tooltip is optional and must earn its rendering and comprehension cost.
