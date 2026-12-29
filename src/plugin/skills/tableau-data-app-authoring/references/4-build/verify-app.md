# Verify the app

The gate between writing `app.js` and packaging ([author-app.md](author-app.md), Workflow step 5). Render the app, look at it, and check it against every item below. Fix each failure in the code and run the check again. Don't package with a failure open.

Run it again after every change to the app, before re-packaging.

You catch these, not the user: don't add warnings or badges to the app for problems you could fix. Report in one short block: what you changed that departs from what the user asked for or the spec says (a label cut to the top 8, a slide split in two, a bullet dropped). Don't list the passes.

## 1. Render it

The live query only runs inside Tableau, but the app can be rendered outside it with the data you already queried. `scripts/preview_app.py` copies `content/` to a temp folder, replaces the Extensions API with a stub that answers each `queryAsync()` from a saved result, renders the page in a headless browser at each pane size, and runs a layout check on it. It also focuses the first mark of each chart and checks the chart tooltip that appears. It never changes the workspace.

It checks the content only. A template's shell, such as the deck stage, is used as shipped and is left out ([design-system.md](../3-design/design-system.md), Style layers).

1. **Save the fixtures.** For each query the app runs, save the `query-datasource` result you checked in Workflow step 3 as one file in `$WORK/fixtures/` (never in the workspace):

   ```json
   {"datasource": "<datasource caption>", "query": {"fields": [...], "filters": [...]}, "data": [ rows ]}
   ```

   `query` is the query `app.js` passes to `queryAsync()`. The stub matches on the whole query, then on the field captions alone. Aggregates only, as in the queries themselves (design-flow.md, sensitive fields).

2. **Run it** at the spec's narrow and wide pane sizes:

   ```bash
   python3 "$SKILL_DIR/scripts/preview_app.py" "<App Name>" --fixtures "$WORK/fixtures" \
     --size 1400x900 --size 1024x768 --out "$WORK/preview"
   ```

   Exit 0 means nothing was found, and 1 means it printed problems. Exit 2 means it couldn't run: with no Playwright and no local Chrome, Chromium, or Edge, say so in one line and do section 3 by reading the code, with extra care on the Layout items.

3. **Run the states.** Run it again with `--scenario empty` (every query returns no rows) and `--scenario error` (every query fails), with `--no-screenshots` and one size. Each data region must show its empty or error state, not a blank or a stack trace.

## 2. Read the report

The summary and `$WORK/preview/report.json` list each problem by view (a slide, or a `data-tableau-view` region), element, and text.

| Type | What it means | Usual fix |
|---|---|---|
| `clipped` | Text cut off by a box that hides overflow, or by its `<svg>` | Make room in the scale or the box, or cut the content |
| `overflow` | A box whose content is bigger than the box | Cut the content, split the slide or panel; never shrink the type below its role |
| `outside` | Text past the edge of its view | Reserve a gutter for the label ([chart-design.md](../3-design/chart-design.md), Labels stay inside and apart) |
| `overlap` | Two pieces of text cover each other | One-line labels, fewer items, labels inside the bar, thinner ticks |
| `too-small` | Text under the floor (`--type-floor`) at its rendered size | Use the role's size; cut content to make room |
| `budget` | A title or dek over its line budget (the template's Typography section) | Shorten it |
| `empty-view` | A chart mount with nothing drawn | Fix the render or the query; check the errors |
| `tooltip-missing` | Focusing a chart's first mark (then hovering it) showed no tooltip, or the chart has no focusable marks | Give data marks `tabindex="0"`, and show the tooltip on focus and hover ([chart-design.md](../3-design/chart-design.md), Default interactivity). Mark a static chart `data-interaction="static"` only when the spec says so |
| `tooltip-style` | The chart tooltip isn't styled from the tokens: a family that isn't a `--da-font-*` family (the shell's or a browser default), text under 12 screen px, a border over 1px, or colors other than `tooltip-*` | Style it as chart-design.md, Chart tooltip says; in a scaled stage set its family and sizes explicitly |
| `tooltip-covers` | The tooltip covers the mark it describes | Offset it from the mark; flip it near an edge |
| `tooltip-outside` | The tooltip extends past the pane | Clamp or flip it inside the pane |
| script error, missing fixture | `app.js` threw, or ran a query with no saved result | Fix the code, or save the fixture and run again |

Then **open the screenshots** (one per slide for a deck, one per size otherwise, and a `-tooltip` copy with the first chart's tooltip showing) and look at each one. The tooltip should read as part of the chart: the same families and look as the content, never the shell's. The check finds collisions; only looking finds a chart that answers the wrong question, an empty quarter of a slide, or a label that fits but says nothing.

The preview uses fallback fonts, which can be narrower or wider than Tableau's. Treat anything within a few pixels of the edge as a failure and leave a margin.

## 3. The checklist

Each item says how to check it: **report** (preview_app.py), **look** (the screenshots), **grep** (the code), or **read** (the code against the spec).

### Layout

- [ ] **No clipped, overflowing, overlapping, or outside text**, on every slide or panel, at both sizes. *Report.*
- [ ] **Nothing is empty that should show data**, and nothing important sits below the fold of a fixed pane. *Report, look.*
- [ ] **The narrow pane** behaves as the spec says (layout-and-interaction.md, Responsive behavior). *Look.*

### Charts

- [ ] **Labels fit their band**, one line by default, truncated with "…" and complete in the tooltip. *Report, look.*
- [ ] **Room is reserved for value labels** at both ends of the scale, including the negative side. *Look.*
- [ ] **Each view matches its spec row**: form, encodings, sort (ranks sorted by value), benchmark, label plan. *Read, look.*
- [ ] **Integrity**: bars start at zero, domains include every mark and reference line, no blocked forms ([chart-selection.md](../3-design/chart-selection.md), Don't lie). *Read.*
- [ ] **Charts re-fit** on resize and after `document.fonts.ready`. *Read.*

### Typography

- [ ] **Sizes come from the role variables** (`--type-*`), not from numbers typed into CSS or chart code. *Grep for `font-size` and size literals in chart code.*
- [ ] **The hierarchy reads**: at most 4–5 tiers on a surface, adjacent tiers differ in two of size, family, and color, and the source line sits at the meta tier ([design-system.md](../3-design/design-system.md), Type hierarchy). *Look.*
- [ ] **Nothing under the floor.** *Report.*

### Color and accessibility

- [ ] **Tokens only.** No raw colors outside `design-tokens.css`. *Grep for `#[0-9a-fA-F]{3,8}\b`, `rgb(`, `hsl(` in `app.js` and the app's own CSS.*
- [ ] **The contrast pairs** from verify-spec still hold for the colors the code actually uses (a label inside a bar on the bar's color, text on a tinted panel). *Read.*
- [ ] **Status is never color alone**: each good, warn, or bad mark has a label, icon, or shape. *Look.*
- [ ] **Each chart has `role="img"`** (or a group role) **and an accessible name that states the takeaway.** Focusable marks have their own names. *Grep, read.*
- [ ] **Keyboard**: every control and focusable mark can be reached with Tab or the arrow keys and shows a visible focus ring; Enter or Space acts. *Read.*
- [ ] **Reduced motion**: transitions are instant under `prefers-reduced-motion: reduce`. *Grep.*
- [ ] **A described look reads as authored** (`Tokens source: described`, or a restyled `none` app). The screenshots show the thesis in DESIGN.md `## Look` and pass the swap test. Plot areas stay calm, and text and marks over any gradient, texture, or translucent panel meet the contrast targets at the busiest point behind them. Effects (gradients, shadows, glows, blur) come from the thesis and use palette colors and `shadow-*` tokens. No looping motion pulls the eye from the data, and no process labels ("Custom theme", "Option B", preset or template names) appear in the app ([custom-design-system.md](../3-design/custom-design-system.md), step 6). *Look; grep for `gradient(`, `backdrop-filter`, `infinite` and check each against the thesis.*

### Interaction

- [ ] **Every data mark has a tooltip on hover and on focus**, hides on pointer leave and Escape, and stays inside the pane ([chart-design.md](../3-design/chart-design.md), Default interactivity). *Report (the first mark of each chart), read.*
- [ ] **The chart tooltip follows chart-design.md, Chart tooltip**: the panel color, text color, and border from the tokens, and the floating shadow if the look defines one; the chart's families at the Label and Meta roles, at screen size. It is styled apart from any other tooltip in the app. *Report, look at the `-tooltip` screenshots.*
- [ ] **Hit targets are at least 32px**, and multi-series lines share one hover. *Read.*
- [ ] **Nothing required is only in a tooltip.** *Read.*
- [ ] **Controls and actions** do what the spec's Controls and state table says, including clear and reset. *Read.*
- [ ] **Each data table follows [chart-design.md](../3-design/chart-design.md), Data tables**: headers sort the whole result; text left, numbers right; the row cap with a row count; it scrolls inside its view with a sticky header (never on a slide). *Read, look.*

### States

- [ ] **Loading, empty, and error** render for each data region (the `empty` and `error` runs). *Report, look.*

### Sandbox

- [ ] **No `innerHTML` with live values**: data goes in with `textContent` and `createElement`. *Grep for `innerHTML`, `insertAdjacentHTML`, `outerHTML`.*
- [ ] **No remote code or assets**: no CDN, `http(s)://` script, stylesheet, or font. External APIs are declared ([external-apis.md](external-apis.md)). *Grep for `http`.*
- [ ] **Every failure shows on screen** through `renderError`; no promise is left without a `catch`. *Read; the report lists unhandled rejections.*

### Data truth

- [ ] **Reconcile at least three headline numbers** in the rendered app against the same `query-datasource` aggregates, and tell the user both values. A chart that renders is not proof that its numbers are right. *Look, against the fixtures.*
- [ ] **No number is typed into a title, annotation, or story text**; each comes from the data. *Grep, read.*

### Template

Apply the template's own practices (its template.md, "Practices for this template"), and every check in its `## Verify` section, if it has one.

- [ ] **The shell is as shipped** (templates with a `## Shell` section): its files are copied, not restyled, unless the user asked for a change to it, and no content takes its font. Its root keeps `data-shell` and `data-shell-content`. *Read (diff the shell files against the template's `resources/`).*
