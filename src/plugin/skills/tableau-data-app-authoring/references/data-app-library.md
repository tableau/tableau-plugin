# The data app library (prototype)

The scaffold ships a small library as two ES modules: `content/libs/data-app.js` (the core, which
knows no host) and `content/libs/data-app-tableau.js` (the Tableau adapter, which imports the core).
It takes the query plumbing out of `app.js`:

- **Manifest.** You declare the app's **state keys** (the user's selections and other view state)
  and **named queries** (literal VDS/HBI queries with placeholders) in `content/app-manifest.json`.
- **Library.** It stores the state. For each named query it fills in the placeholders, drops the
  parts whose keys are unset, and runs the query. When a key changes it re-runs only the queries
  that use it. It also gives you undo/redo and custom-view saving for free.
- **`app.js`.** All that's left is the controls (which write state) and the renderers (which
  receive rows).

It's a prototype. Use it for new apps unless the user asks for raw `queryAsync`. If it gets in the
way of something the app needs, fall back to `ds.queryAsync(query)` for that part, and note why in
`Resources/.agents/memories.md`.

## Files and load order

`index.html` loads the Extensions API as a classic script, then `src/app.js` as a module
(`<script type="module">`). Keep both tags, and keep `app.js` a module: it imports the library.

```
libs/tableau.extensions.1.latest.min.js  Extensions API (global tableau), loaded by index.html
libs/data-app-tableau.js                 imported by app.js -- don't edit
libs/data-app.js                         imported by data-app-tableau.js -- don't edit
src/app.js                               you author this; ES module, loaded by index.html
app-manifest.json                        you author this; fetched by the library
```

`libs/` holds code you don't edit, including any third-party library you add; `src/` holds only
the app's own code.

`app-manifest.json` sits next to `index.html` and must be plain JSON (no comments, no trailing
commas). `createDataApp()` with no `manifest` argument fetches it, and other tools read the
same file.

## The manifest

`datasourceId` is the datasource's `connectionName` (`sqlproxy.<hash>` or `federated.<hash>`) that
`wire_datasource.py` reports, the `name` of its `<datasource>` in the `.twb`. Not its caption: named queries
send `datasourceId` to the server as is, and the server does not match captions.
`filters` holds reusable filter fragments, referenced from queries with
`{ "$ref": "#/filters/<name>" }`.
`sdkVersion` is the version in the header of the vendored `libs/data-app.js`; keep the scaffold's value.

```json
{
  "manifestVersion": "0.6",
  "sdkVersion": "0.2.0",
  "datasources": [{ "id": "sales", "datasourceId": "sqlproxy.0a1b2c3d4e5f6g" }],
  "state": {
    "region": { "dataType": "STRING", "cardinality": "list", "label": "Region" },
    "orderDate": { "dataType": "DATE", "cardinality": "range", "label": "Order date" },
    "metric": { "dataType": "STRING", "domain": { "members": ["Sales", "Profit"] }, "default": "Sales" },
    "topN": { "dataType": "INTEGER", "domain": { "min": 1, "max": 50, "step": 1 }, "default": 10 },
    "activeTab": { "dataType": "STRING", "domain": { "members": ["chart", "table"] }, "default": "chart", "undo": "context" },
    "mapViewport": { "dataType": "JSON", "agents": false }
  },
  "filters": {
    "region": { "field": { "fieldCaption": "Region" }, "filterType": "SET", "values": { "$state": "region" } },
    "orderDate": {
      "field": { "fieldCaption": "Order Date" }, "filterType": "QUANTITATIVE_DATE", "quantitativeFilterType": "RANGE",
      "minDate": { "$state": "orderDate.min" }, "maxDate": { "$state": "orderDate.max" }
    }
  },
  "queries": [
    {
      "id": "byCategory",
      "datasource": "sales",
      "query": {
        "fields": [
          { "fieldCaption": "Category" },
          { "fieldCaption": { "$state": "metric" }, "function": "SUM", "fieldAlias": "Value" }
        ],
        "filters": [{ "$ref": "#/filters/region" }, { "$ref": "#/filters/orderDate" }]
      }
    }
  ],
  "views": [{ "id": "categoryBars", "title": "Value by category", "queries": ["byCategory"] }]
}
```

### Views

Declare one view per visual. `app.view(viewId).render(...)` draws it from its `queries`, and inspect
mode outlines it.

- **`queries`:** what the visual is drawn from. List several when the visual needs two levels of
  detail, such as bars plus an average reference line, or a table plus its grand total. They're
  delivered to the render callback together.
- **`onDemand` (optional):** queries behind the visual that the app runs itself with `app.query(id).run()`,
  such as a tooltip on hover or a drill-in. They never re-run on their own.
- A query can't be in both lists of one view. Several views may list the same query; they share
  one request, so reuse a query instead of copying it.
- **`encoding` (optional but recommended):** which result column each visual channel shows, e.g.
  `{"x": {"field": "Segment", "type": "nominal", "sort": "-y"}, "y": {"field": "Sales", "type": "quantitative"}}`.
  Nothing renders from it; inspect mode and agents read it to say what the view shows. Channels:
  `x`, `y`, `color`, `size`, `shape`, `opacity`, `text`, `tooltip` (one channel or a list),
  `detail`, `theta`, `latitude`, `longitude`, `order`, and `facet`, `row`, `column` for a chart
  repeated per value. Each `field` must be a column one of the view's queries returns.

#### Small multiples and several panels on one query

- **One chart repeated per value of a dimension** (a bar chart per Region): declare **one view**
  with an `encoding.facet` channel (or `row`/`column` for a grid), backed by one query that groups
  by that dimension too. Inspect mode shows it as "One panel per Region."
- **Distinct panels that read different columns of one result** (a Sales KPI tile and a Profit KPI
  tile): declare **separate views that list the same query**, told apart by their `encoding`, as
  in `{"id": "salesKpi", "queries": ["kpis"], "encoding": {"text": {"field": "Total Sales"}}}` and
  `{"id": "profitKpi", "queries": ["kpis"], "encoding": {"text": {"field": "Profit Ratio"}}}`.
  They share one request. Aggregate several measures in one query rather than writing a query per
  measure.
- Don't add metadata such as `"where"` to say which rows of a result a view shows; it isn't part
  of the manifest. If panels need different rows, use a facet, or a separate query.

### State keys

Declare every piece of state the app keeps: filter selections, but also the open tab, sort column
or map viewport. Declared keys are saved with custom views and drive Tableau's Undo and Redo.

- **`dataType`:** one of `STRING`, `INTEGER`, `REAL`, `BOOLEAN`, `DATE`, `DATETIME`, or `JSON`
  (any JSON value, up to 64 KB, for view state such as a viewport or column widths; it can't be
  used in queries and is always `single`).
- **`cardinality`:**

  | `cardinality` | Value shape |
  |---|---|
  | `single` (default) | one value |
  | `list` | `[v, ...]` |
  | `range` | `{ min, max }`; used as `name.min` and `name.max` |
  | `tuples` | `[[a, b], ...]` with `fields: [..]` naming the columns |

- **`domain` (optional):** restricts values to `members` (plain values or `{ value, alias }`),
  to `min`/`max`/`step`, to `minDate`/`maxDate`, or to a column of a named query with
  `fromQuery: { query, field, alias? }` (see "Domains from data"). A write outside the domain is
  rejected with `INVALID_APP_STATE`.
- **`default` (optional):** applies whenever the key is unset.
- A key with no value and no default is **unset**.
- **`undo` (optional):** `step` (the default; each change is an undo step), `context` (not a step
  of its own, but restored by undo and redo, e.g. the open tab) or `none` (the default for `JSON`).
- **`persist` (optional, default `true`):** `false` keeps the key out of custom views. Such a key
  can't use `undo: "step"`.
- **`agents` (optional, default `true`):** `false` hides the key from agents and rejects their
  writes. Use it for noisy view state like a viewport.
- **Only declared keys.** Reading or writing a key the manifest doesn't declare throws
  `UNKNOWN_STATE_KEY`. State is what the app saves, undoes and shares with agents; keep anything
  else (a hover, a scratch value) in an ordinary variable.

### Placeholders and directives

- **`{ "$state": "name" }`:** replaced by the key's value. For range keys, use
  `{ "$state": "name.min" }` or `{ "$state": "name.max" }`.
- **Omission rule (the key idea).** An element of `fields`, `filters`, `parameters` or `sets`
  that uses an unset key is dropped, so **unset means "no filter"**. You don't need
  `if (selected.length)` logic anywhere. Unset `options` keys are dropped too.
- **`$when: 'flag'`** on an element keeps it only when the key is set; a `BOOLEAN` key must
  also be `true`. Use it for optional columns such as "show profit".
- **`{ $ref: '#/filters/x' }`** or **`'#/sets/x'`:** only valid as an element of `filters` or
  `sets`, and only one level deep.
- **Empty list.** A `list`/`tuples` key set to `[]` makes the query return
  `{ data: [], emptyResult: true }` **without** calling Tableau. "Nothing selected" means "nothing
  matches"; to mean "everything", **unset** the key instead.
- **No fields left.** If every field ends up omitted, the expansion fails with
  `INVALID_QUERY_TEMPLATE`.

### Field names

Field names are the `fieldCaption`s you saw in `get-datasource-metadata`, as in any VDS query.
Columns in the result rows are keyed by `fieldAlias` when you give one, otherwise by the caption.
Use `fieldAlias` whenever a placeholder chooses the field, so the renderer always reads one stable
column name.

## Check the manifest locally (do this before packaging)

You can't run the live query, but you can check the manifest and see the exact HBI each query turns
into. If `node` is available, run the bundled checker:

```bash
node "$SKILL_DIR/scripts/explain_queries.mjs" "<App Name>" --state '{"region":["West"]}'
```

- **Output:** for each query, the expanded `query`, the keys it `used`, the keys left `unset`,
  what was `omitted` and why, or the error.
- **Exit code:** 1 if the manifest or any query is invalid.
- **Preview the data.** Paste an expanded `query` into
  `query-datasource({ datasourceLuid, query })` to preview real rows. That checks field names and
  filter shapes before you publish.
- **Coverage.** Run it once with no `--state` (only defaults set), and once with typical
  selections.

## `app.js` with the library

Keep the starter's `renderError`. Replace the datasource and `queryAsync` plumbing with this.
Modules are strict and scoped already, so the starter's IIFE wrapper is optional:

```js
import { createDataApp } from '../libs/data-app-tableau.js';

var root = document.getElementById('app');

function renderError(msg) { /* keep the starter's on-screen error */ }

function describe(err) {
  // DataAppError carries code, message and, when relevant, key / queryId / path / reason.
  return (err && (err.code ? err.code + ': ' : '') + (err.message || err.errorCode)) || String(err);
}

createDataApp().then(function (app) {   // initializes the extension, fetches app-manifest.json
  buildControls(app);                   // controls write state, see below

  // Return the promise if rendering is async: the library waits for it and times it.
  app.view('categoryBars').render(function (results) {
    return renderChart(results.byCategory.data, results.byCategory.emptyResult);
  }, { onError: function (err) { renderError(describe(err)); } });

  app.reportReadyWhenSettled();         // ready() after the first render and after each change
}).catch(function (err) { renderError(describe(err)); });
```

### `app.view(id).render`

`app.view(viewId)`, `app.query(queryId)` and `app.datasource(datasourceId)` return handles to
what the manifest declares; they throw `UNKNOWN_VIEW`, `UNKNOWN_QUERY` or `UNKNOWN_DATASOURCE` for
an id it doesn't, so a typo fails at once. `app.view(viewId).render(callback, { onError })` runs the view's `queries` now, then again whenever
a state key they use changes. The source of the change doesn't matter: a control, undo, or an
agent. The callback gets an object keyed by query id with the latest result of each, once all of
them are in. It returns an unsubscribe function.

- **Only changed queries re-run.** If a change affects one of the view's queries, only that one is
  sent again; the others are delivered from their last result.

- **Batching.** Changes in the same tick are batched into one run.
- **No duplicate runs.** If the expanded query didn't change, nothing re-runs.
- **Stale results are dropped.** If a newer run started first, the older run's callback is
  never called.
- **Async callbacks.** If the callback returns a promise, the library waits for it and times it.
- **Errors.** A failed query or a rejected callback goes to `onError`. A failed query arrives as
  `QUERY_FAILED`, with `queryId` naming the query and the provider's error as `cause`. Always
  pass `onError` and show the error on screen; there is no visible console.
- **Loading state.** Pass `onStatus` to show a spinner: it gets `"loading"` while a request is
  out, `"ready"` once the callback has finished and `"error"` after a failure. Cached results
  never report `loading`, so going back to an earlier filter doesn't flicker.
- **`app.query(queryId).subscribe(callback, { onError })`** does the same for a single query no view
  draws, and calls back with that query's result.
- **`app.settled()`** resolves when every run and render triggered so far has finished, failed
  ones included.
- **Superseded requests are cancelled.** When a newer run replaces one in flight, its request is
  aborted unless another view still needs it.

### `app.ready()`

`app.ready()` declares that **what's on screen matches the current state**. It's the only "done"
signal; the library never guesses.

- **When to call it.** After the first full render, and again after each re-render finishes.
  `app.reportReadyWhenSettled()` does both, and is right whenever the screen is current once the
  render callbacks have finished. Call `app.ready()` yourself only when drawing continues after
  the callback returns (an animation, a map loading tiles).
- **Repeat calls are free.** A second call for the same state is a no-op that returns `undefined`.
- **What it reports.** The library sends timing telemetry for every query run (query ms, render
  ms) and for `ready` itself. It also records which runs were still in flight, so calling it too
  early shows up.
- **Don't** call it before the data has actually rendered, or call it on a timer.

### Writing state (controls)

```js
app.state.set({ region: ['West', 'East'] });              // commits now; no await needed
app.state.set({ orderDate: { min: '2024-01-01', max: '2024-06-30' } });
app.state.set({ mapViewport: { center: [-98, 39], zoom: 4 } });
app.state.key('region').unset();                          // back to "no filter"
app.state.transaction(function (tx) {                     // one undo step for several writes
  tx.unset(['region', 'orderDate']);
}, { label: 'Reset filters' });
app.state.key('metric').value;                            // effective value, including default
app.state.key('metric').declaration;                      // dataType, cardinality, domain, ... as written
app.state.values();                                       // explicitly set values only
app.state.onChange(function (e) { syncControls(app); });  // keep controls in step after undo/agent writes
```

- **Key handles.** `app.state.key(name)` gives one key's `value`, `isSet`, `declaration`, `set(v)`
  and `unset()`. Use `app.state.set({ ... })` to write several keys as one undo step.
- **Rejected writes.** A write that fails validation throws `INVALID_APP_STATE` (or
  `STATE_TOO_LARGE` for a `JSON` key over 64 KB) from `set`, and the store is unchanged. Wrap
  the call in `try`/`catch` and show the error.
- **Sliders, drags and brushes.** Every `set` is its own revision and undo step, so don't call it
  from `input`, `pointermove` or `brush` handlers (`check_app` warns). Open a gesture when the
  drag starts, write previews to it, and commit when it ends:
  `const g = app.state.gesture({ label: 'Top N' })`, then `g.set({ topN: v })` on each move, then
  `g.commit()` on `change`/`pointerup`, or `g.cancel()` on Escape. Previews update `key.value` and
  re-run queries (at most one request in flight per query) but save, undo and tell agents nothing
  until the commit. An agent write or undo cancels the gesture and calls its `onCancel`.
- **Reads after writes.** `set` commits before it returns (unless a `transaction` is still
  running), so `app.state.key(name).value` right after it sees the new value.
- **Drive controls from the store.** Render controls from `app.state.key(name).value`, not from local
  variables, so undo, redo and restores show correctly.
- **Domains from data.** To fill a control's options from the data (e.g. every Region), add a
  small named query for it, declare it as the key's domain, and draw the control from
  `subscribeDomain`:

  ```json
  "region": { "dataType": "STRING", "cardinality": "list",
              "domain": { "fromQuery": { "query": "regionList", "field": "Region" } } }
  ```

  ```js
  app.state.key('region').subscribeDomain(function ({ members, value, missing }) {
    // members: [{ value, alias? }] in result order; value: current value; missing: selected values with no data now
    drawPicker(members, value, missing);
  }, { onError: showError });
  ```

  - Give the domain query every filter the views have except the key's own, so it offers only
    values that have data. It must not read its own key; the manifest check rejects that.
  - `alias: 'Customer Name'` fills `members[].alias` from a second column. The value stored is
    still `field`.
  - The callback runs again when another filter changes the domain, or when the key's value
    changes (from the control, undo, an agent or a restore). Static `members` domains work the
    same way.
  - A selected value that drops out of the data stays selected and appears in `missing`. Show it
    greyed out, and build the write from the boxes the picker shows.
  - Writes that add a value outside a domain result that is already loaded throw `INVALID_APP_STATE`.

### Other calls

- **`app.query(queryId).run({ overrides, view, signal })`:** a one-off run. `overrides` are temporary state
  values for this call only; the store isn't changed. Good for drill-downs and tooltips: list those
  queries in the view's `onDemand` and pass that view as `view`. For a tooltip, pass an
  `AbortController`'s `signal` and abort it when the pointer moves on; the stale request is
  cancelled.
- **Results are shared; rows are shared.** Views that need the same query at the same state share
  one request. Only results on screen are kept, so undo queries again and never shows stale data;
  for data that doesn't change, `createDataApp({ cacheSize: 20 })` keeps that many past results
  too. Each callback gets its own `result.data` array, so
  sorting or filtering it in place is fine, but the row objects are shared with other views:
  copy a row (`{ ...row }`) before adding or changing fields, for example for a D3 layout.
- **`await app.refresh()`:** drops cached results and re-runs every view, for a Refresh button
  when the data may have changed. Nothing else needs it.
- **`await app.datasource(datasourceId).metadata()`:** `{ fields }` for the datasource, by its manifest
  id; each field has `caption`, `dataType` and `description`. It costs one metadata request the first time and nothing
  after, so call it only when the app needs field types at runtime, such as a generic table that
  formats by type. An app that already knows its fields shouldn't call it.
- **`app.query(queryId).explain()`:** returns the expanded query and the omissions without running it. For
  an on-screen debug panel, render it as text.

### Views and inspect mode

The Data Guide button in Tableau's toolbar toggles inspect mode. Inspect mode outlines each view
and lists the queries behind it (`queries` and `onDemand`), including the expanded query, its state
and the last run. It draws in a separate fixed layer, so the app's layout doesn't move. To make a
chart show up:

- Declare it in the manifest's `views` (see Views above).
- Put `data-app-view="<view id>"` on the chart's container element.

Tableau's Undo and Redo buttons drive `app.state.undo()`/`redo()`, so the app doesn't need its
own buttons.

## Limits of the prototype

- **Persistence needs host support.** Saving to custom views, Tableau's Undo/Redo and the Data
  Guide need a Tableau build with the data app host channel. Without it the library logs one
  console warning and runs locally.
- **Some manifest sections do nothing yet.** Labels and localized `resources` are accepted. The
  library doesn't act on them; read them in `app.js` if you need them. `views[].encoding` draws
  nothing, but inspect mode shows it and the local check validates its fields.
- **Query `options` are untested.** Template `options` (e.g. `rowLimit`) are passed to
  `queryAsync` as its options argument, but this hasn't been checked on a live server. If a query
  with `options` fails at runtime, remove the options and record it in `memories.md`.
- **Errors only show up at runtime.** `createDataApp` rejects with `INVALID_MANIFEST` for a
  structural error: an unknown id or `$ref` target, an undeclared key in a query, a domain that
  doesn't fit its `dataType`, or an invalid default. It rejects with `MANIFEST_LOAD_FAILED` if
  `app-manifest.json` is missing or isn't valid JSON. The local check above runs these checks plus
  the slower ones: every query must expand at the defaults, and every `encoding` field must be a
  column the view's queries return. Pass `debug: true` to `createDataApp` to run those in the
  browser too.
