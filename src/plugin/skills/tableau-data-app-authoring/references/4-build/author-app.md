# Build a data app — the HOW (workflow + mechanics)

> The **HOW** layer of authoring, adapted for this skill's local MCP tools. The design flow
> ([design-flow.md](../design-flow.md)) has already settled the frame, template, and spec; read
> [design-data-app.md](../3-design/design-data-app.md) for the principles behind them and
> [data-binding.md](../data-binding.md) for how the spec's regions become queries and state in
> `app.js`. This file owns the workflow;
> the in-code mechanics (sandbox rules, VDS query shape, safe DOM, Vega-Lite-local) are owned by the
> `AUTHOR YOUR APP HERE` comment block in the scaffolded `content/src/app.js` — follow it there, this
> file only points at it.

## Live-query model (read this first)

**The data app queries its datasource live via the Tableau Extensions API: no data is baked into
the app code.** The shipped app calls `readMetadataAsync()` / `queryAsync()` at view time against the
wired datasource. A published datasource always reflects current data; an embedded file is
packed into the `.twbx` and is current only as of packaging. Two consequences:

1. **The app reaches datasources through the workbook, and queries them directly.** It is a viz
   extension hosted on a worksheet, so it uses
   `tableau.extensions.workbook.getAllDataSourcesAsync()` to reach every datasource wired into the
   workbook, then calls `ds.readMetadataAsync()` / `ds.queryAsync(query)`. It does **not** read
   marks-card summary data and the host worksheet declares **no encodings** — the app builds its own
   VDS query. Results come back in the standard VizQL Data Service shape `{ data: [...] }`; the
   starter's `extractData()` helper reads `result.data` — use it, and match columns by field name
   (not position).
   - **Prerequisite:** the workbook must actually have that datasource wired in. Our name-only
     `scaffold-data-app` ships an **empty `<datasources/>`**, so a freshly scaffolded workbook
     reaches *nothing* at runtime and renders "no data source found." **The SKILL's 'Wire a
     datasource in' stage wires the datasource into the `.twb`** — do that before authoring, or the
     live query has no target.
2. **You cannot run the live query yourself.** A live query only executes inside the Tableau host, so
   you cannot see real rows until the app is published and opened in Tableau. While authoring,
   introspect the datasource with `get-datasource-metadata` / `query-datasource` to design and
   sanity-check the query. Save those results as fixtures, and the app can be rendered locally
   with them before packaging ([verify-app.md](verify-app.md)); the review in Tableau after
   publishing is the last look, not the first.

## Workflow

1. **Start from the design spec.** Author a real app (beyond the starter) when the user
   asks to "chart", "visualize", "build a dashboard", or otherwise wants a live visual over a
   specific published datasource; that is the case the design flow ran for. Skip it when the answer
   is a single-value lookup or text and the user hasn't signaled interest in a reusable visual —
   then the starter handoff (the SKILL's 'Author `app.js`' default) is enough.
2. **Identify the datasource(s).** The design flow already found the target datasource and its LUID
   during Frame and ground; reuse them rather than asking again. If the design was skipped (see
   "When to skip" in [design-flow.md](../design-flow.md)) or the spec names a datasource you haven't
   resolved, find it with `list-datasources` (ask the user which one if ambiguous). You can wire any
   number if the app genuinely needs them — all in one 'Wire a datasource in' run, primary first.
   Each LUID drives both the `.twb` wiring and your introspection queries. If the user supplies a
   data file instead, copy it into `Data/` and wire it as an embedded file; the SKILL's
   'Embedded file datasource' covers it. In `app.js`, find each datasource by
   `name` (its caption) in `getAllDataSourcesAsync()`, not by position. Query each separately and
   combine results in `app.js` — Tableau data blending doesn't apply, so don't add blend XML.
3. **Introspect the datasource before writing `app.js`.** The design flow profiled it for the
   spec; here you check the exact query each region will run.
   - `get-datasource-metadata({ datasourceLuid })` → fields, data model, parameters. This is the
     field list the app will match by name; it should agree with the spec's field list.
   - `query-datasource({ datasourceLuid, query, limit })` → preview real VDS `{ data: [...] }` rows
     so you can sanity-check the exact query the app will run before you commit to a chart. Match
     columns by field caption/name, not by position. Prefer aggregates to raw rows (see the
     sensitive-field rule in design-flow.md).
   - **Save each result the app will use as a fixture** in `$WORK/fixtures/`, one JSON file per
     query: `{"datasource": "<caption>", "query": {...}, "data": [rows]}`, where `query` is the
     exact query `app.js` will pass to `queryAsync()`. Step 5 renders the app with them. They stay
     outside the workspace and are never packaged.
4. **Author `content/src/app.js`** — see Author `app.js` below.
5. **Verify the app** with [verify-app.md](verify-app.md): render it with `scripts/preview_app.py`
   at the narrow and wide pane sizes, read the report and the screenshots, and go through the
   checklist (layout, charts, typography, accessibility, interaction, states, sandbox, data truth,
   template). Fix every failure and run it again until it is clean. Don't package before then.
6. **Package** the workspace into a flat `.twbx` with `scripts/package_twbx.py` per the SKILL's
   'Package into a .twbx' stage. A `.twbx` itself can't be pre-validated; Tableau checks the
   workbook and extension at publish time.
7. **Ask explicitly before publishing.** Never auto-publish. Ask, in plain language, whether the
   user wants this app published — publishing creates content on their Tableau site, and that is
   their decision. "Looks good" is not consent to publish; get a clear yes to publishing
   specifically. If there is no clear yes, stop; step 5 was the check.
8. **Publish** on an explicit yes, with `publish-workbook` (omit `projectId` for Personal Space
   unless the user names a project). Surface the returned canonical `url` verbatim and report any
   warnings. `publish-workbook` surfaces any structural/extension errors at this point (it is where
   validation effectively happens).
9. **Review the live app in Tableau** — see Review the live app in Tableau below.

## Author `app.js`

There is no upsert tool — **edit the file on disk.** Inside the `AUTHOR YOUR APP HERE` block, replace
the `renderStarter(...)` call with the real flow:

- Build a VDS query (fields + optional filters/aggregations) and call `ds.queryAsync(query)`.
- Read rows with the provided `extractData()` helper (returns `result.data`); match columns by field
  name.
- Render the rows with the charting library named in the `AUTHOR YOUR APP HERE` block.

Prefer to derive new fields / change data shapes **at query time** rather than in JS. Follow the
design spec for regions, charts, and interactions, and structure the code as
[data-binding.md](../data-binding.md) describes. Apply the tokens from
[design-system.md](../3-design/design-system.md) rather than raw colors, and take text sizes from
the container's type role variables (design-system.md, Type hierarchy). Draw each view as
[chart-design.md](../3-design/chart-design.md) says: fit the labels to the box before drawing,
reserve room for value labels, re-fit on resize and after fonts load, and give every chart its
default tooltip, hover, keyboard access, and accessible name unless the spec says it is static.
Beyond the spec there is no required file layout or chart count — a good app clearly addresses
the user's objective. See [design-data-app.md](../3-design/design-data-app.md) for encoding,
narrative, and integrity.

Write the chart tooltip in `styles.css` from [chart-design.md](../3-design/chart-design.md), Chart tooltip: the tokens' tooltip colors and the chart's type roles, at screen size. It is part of the chart, not a generic tooltip.

For a Slide Deck (`briefing-deck`), start from the template's shell, the deck stage, used as shipped: copy
`deck-stage.css`, `slide-layouts.css`, `deck-stage.js`, and `deck-tableau.js` into `content/src/`,
merge `deck-stage.html` into `index.html`, and render each slide from `deck:change`. After
`initializeAsync()`, call `DeckTableau.connect(deck)` so speaker notes load from and save to the
workbook settings
([briefing-deck/template.md](../2-discover/templates/briefing-deck/template.md), Shell: the deck stage).
Write a speaker note in each slide's `<aside class="slide-notes">`: a short talk track, then an
`Additional info:` paragraph (same file, Practices for this template).

Reconciling the headline numbers against the `query-datasource` aggregates is part of
[verify-app.md](verify-app.md) (Data truth).

## Sandbox and lifecycle rules

The published app runs inside the Tableau viz-extension sandbox, not a browser. The authoritative
rules live in the `AUTHOR YOUR APP HERE` comment in the scaffolded `app.js` and are **not restated
here** to avoid drift. In brief, that comment requires: surface every error on-screen (no visible
console — use the starter's `renderError`); render first / initialize second; **vendor libraries
locally, no CDN** (mirroring how `tableau.extensions.1.latest.min.js` is already vendored and loaded
before `app.js`); prefer 2D (SVG/Canvas/DOM) over WebGL; use safe DOM APIs
(`textContent` / `createElement`), never `innerHTML` with live values.

**Package hosting.** Only web assets under the package's `content/` folder are served. Files at
the package root still go into the `.twbx` but 404 at runtime; hidden files are never packaged.
`fetch()` of package files also fails (see [external-apis.md](external-apis.md), Origin `null`
and CORS), and `package_twbx.py` warns about it. Don't ship data in the package:
publish it as a Tableau datasource and query it, so it refreshes and row-level security and user
filters apply. Small static config can be a `.js` file that sets a global, loaded with
`<script src>` before `app.js`.

**External origins.** Rules: [external-apis.md](external-apis.md). Declare origins with
`scripts/declare_origins.py` (SKILL.md, Add external origins).

## Review the live app in Tableau

This happens only after the user said yes to publishing and `publish-workbook` succeeded. The
preview in step 5 ran on saved results and fallback fonts; this is the real data, fonts, and host.

**Take a last look yourself.** Find the extension's view with `list-views` on the new workbook,
then call `get-view-image` on it and look at the image against the step 5 screenshots. It shows
only the opening state (a deck's first slide, the default filters), and a viz extension can come
back blank or half-loaded. If it does, say so and don't read anything into it. Fix what it shows
with the step 5 loop.

Then ask the user to open the published workbook (the user's personal space is the natural
iteration target) and tell you whether the viz-extension worksheet renders the real chart, not "no
data source found" ('Wire a datasource in' wiring missing) or "Live query unavailable"
(query/render error). A one-time extension trust prompt on first load is expected, not a failure.
With what they see and the image, apply the design checks in [design-data-app.md](../3-design/design-data-app.md) (5-second +
takeaway test), view it in a narrow and a wide pane, and check what only the live app shows: that
it renders real data, and the template's "What stays and what responds" behaves as the spec says.
To iterate: edit `app.js` (Author `app.js`), update `Resources/.agents/design.md` to match, verify
again (Workflow step 5), re-package (step 6), and republish (steps 7–8).
