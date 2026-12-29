# Layout and interaction

Generic rules for composing regions and controls (Phase 3, Step 2). They apply to every template and to an app with no template. A template's Layout table and practices say *which* parts the page has. This file says how any part is placed, sized, controlled, and kept usable.

## Placement

- **Reading order follows priority.** The first thing read (top-left in left-to-right locales) is the highest-priority item, or the orientation the viewer needs to read it (scope, as-of date, how to interact).
- **Space follows priority.** The region that carries the main question or claim gets the most room. Supporting regions are smaller, and detail lives on demand.
- **A consistent grid.** Align regions to shared edges, and align comparable views on shared scales. Use spacing and alignment to group, not a box around every object.
- **Orientation stays visible.** The scope, the datasource name, and the data-through or as-of time are visible on the first view, in the header or the provenance line.
- **Pages or steps by purpose.** Use separate pages, slides, steps, or views when the audience, the task, or the analytical mode changes (for example overview, diagnosis, detail, method). Name each by its purpose.

## Pane sizes

A data app fills the pane Tableau gives it, and viewers can resize that pane. Design for a narrow and a wide pane, and check both after publishing. Starting points: desktop 1400 × 900, widescreen or TV 1920 × 1080, tablet landscape 1024 × 768, portrait 768 × 1024. When the app sits in a dashboard zone, match that zone's size and confirm it with whoever owns the page.

## Responsive behavior

A data app is plain HTML and CSS, so nothing reflows on its own. For each target size, state what reflows, simplifies, moves, or is removed, and in what order regions stack (highest priority first). Use flex or grid with minimum and maximum widths. Preserve critical context and touch targets at every size.

## Navigation

Pick the navigation the structure needs, and make it work without a mouse:

- **Single page:** in-page links when there are more than three sections. Headings form a real outline for assistive tech.
- **Stepped** (slides, steps, pages): previous and next buttons, arrow keys, and direct selection. Navigation never depends on scrolling alone. The current position is visible.
- **Linked views:** a selection in one view opens or filters another. Say what opens, and how to get back.

## Controls

Every visible control supports a likely decision. For each one, specify its type, default, scope (which regions it affects), placement, and what happens when it produces no rows.

- **Place controls above or beside the views they affect**, never below them.
- **Choose the control by the number of distinct values:** up to 7, buttons or a single-select list; 8–30, a dropdown; over 30, type-ahead search. If the count is unknown, say so and default to a dropdown.
- **Reset and context.** Once more than two controls or actions change the view, provide a visible reset and show which filters are active.
- **Adjustable controls** (sliders, steppers) are operable by keyboard: arrow keys step the value, Home and End jump to the limits, and Escape cancels an edit in progress. They show a live readout while the value changes, and a visible way back to the default.
- **Field pickers use a finite list** of fields verified in the datasource metadata.

## Actions

For each action, specify:

- its source and trigger;
- its type: filter, highlight, navigate, or an external call (which needs a declared origin; see [external-apis.md](../4-build/external-apis.md));
- its targets;
- what happens on clearing or with no selection;
- its visual affordance, and its keyboard or touch alternative.

Highlight keeps context and filter narrows it. Pick the one the task needs. Clearing is always defined: the same mark again, Escape, or a clear chip.

## Tooltips

Never hide a critical fact behind hover. Tooltips add context rather than repeating labels. Specify each tooltip's field order, formats, comparison, and any action cue. A chart inside a tooltip is optional, and must earn its rendering and comprehension cost.

## States

Every region that loads data has all three states, built from tokens ([design-system.md](design-system.md)):

- **Loading:** a skeleton that matches the final layout, so the user sees what's coming and nothing jumps when the data arrives. Draw a block in `color-grid` for each piece of content, at its final size and position: a bar for the title, a box for each KPI figure, the chart's area. Don't use a spinner alone or leave the region blank.
- **Empty:** a short sentence in `color-text-muted` that says why there is nothing ("no orders for these filters", not "no data"), with the way back (reset filters).
- **Error:** the starter's `renderError`, styled with `color-bad`. Show the message and what the user can do. An error replaces the whole app, since `renderError` clears `#app`.

## Motion

Use motion only when it explains a change, such as a step transition or a view updating to a new state. Wrap it in `@media (prefers-reduced-motion: no-preference)`, and use the motion tokens.
