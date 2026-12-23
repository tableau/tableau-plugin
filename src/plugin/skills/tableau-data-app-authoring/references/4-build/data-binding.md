# Data binding: how an app gets its data and holds state

The design spec says *what* the app shows and *which state it owns*. This file says *how* that is wired to Tableau data. The split is deliberate. The Data Apps SDK (`@tableau/data-app`, still a draft) will own named queries, inputs, undo, and observability but leaves rendering and layout to the app. Keeping the design neutral about the data layer means it doesn't need rewriting when the SDK ships.

## What the spec declares

From the template's layout and "What stays and what responds" sections and the question-to-field map ([frame-and-ground.md](../1-frame/frame-and-ground.md)), name these three before writing code:

| Declared | Meaning | Future SDK equivalent |
|---|---|---|
| **Regions** | Stable ids for each visual or block (`primary-view`, `slide-visual`, …), one per layout part | `views[]` entries |
| **Queries** | One id per query, with its fields, aggregations, and which state it depends on | `queries[]` |
| **State variables** | Name, type, cardinality, and whether it is *semantic* (changes what the data means: filters, the selected mark, a lever, the current slide) or *UI-only* (scroll, panel open) | `inputs` / `uiState` |

Keep these three explicit in the code, using the same ids as the spec. They are what a later move to the SDK lifts out.

## Binding A: use this today

The scaffold gives a raw live-query starter (`ds.queryAsync`, no manifest). Keep its lifecycle and its helpers (`extractData`, `getDataSources`, `renderError`, the `boot()` order) and the sandbox rules in [author-app.md](author-app.md). Add three things inside the `AUTHOR YOUR APP HERE` block's flow, written in the starter's ES5 style (`var`, `function`) so it runs in the older web engine Tableau Desktop uses.

```js
var ds = null;          // set in boot() after pickDataSource
var data = {};          // query id -> rows
var state = {           // the spec's state variables, with defaults
  /* e.g. slideIndex: 0, filters: {} */
};

// One function per query id from the spec. Match columns by field name.
var queries = {
  // salesByCategory: function (ds, st) {
  //   return ds.queryAsync({ fields: [ { fieldCaption: 'Category' },
  //                                    { fieldCaption: 'Sales', function: 'SUM' } ] })
  //            .then(extractData);
  // }
};

function runQueries(ids) {
  return Promise.all(ids.map(function (id) {
    return queries[id](ds, state).then(function (rows) { data[id] = rows; });
  })).then(function () { render(); }).catch(function (err) {
    renderError((err && (err.message || err.errorCode)) || String(err));
  });
}

// The only way state changes. `requery` lists the query ids whose inputs changed;
// UI-only changes pass none and just re-render.
function setState(patch, requery) {
  Object.keys(patch).forEach(function (k) { state[k] = patch[k]; });
  if (requery && requery.length) { return runQueries(requery); }
  render();
  return Promise.resolve();
}

// A pure function of (state, data): rebuilds the regions with createElement /
// textContent (never innerHTML with live values). Safe to call at any time.
function render() { /* build each region from state + data[...] */ }
```

In `boot()`, after `ds = pickDataSource(list)`, replace the `renderStarter(ds, fields)` call with `return runQueries(Object.keys(queries));`. With several datasources, pick by caption (see SKILL.md, multiple datasources), not position. The starter's `pickDataSource` takes the first one.

Rules that keep this forward-compatible:

- **Everything through `setState`.** No ad hoc DOM state or module variables that change what the viewer sees. If a change isn't in `state`, a later SDK restore or undo can't see it.
- **Render from state, never one-shot.** `render()` must be able to rebuild the whole app from `state` and `data` alone, so a restored or externally changed state re-renders correctly.
- **Query ids and region ids are the spec's ids,** not names you made up. They are what the SDK manifest will use.
- **Tag regions.** Put `data-tableau-view="<region id>"` on each region's element. The SDK draft uses this attribute for its inspect mode. It is harmless today.
- **Distinguish unset from empty.** An unset filter means "no constraint" (drop it from the query). An empty selection means "match nothing" (show the empty state). Don't treat them the same.
- **No string-built queries.** Build the query object structurally (fields, filters as objects). Never concatenate user input into calculation text.
- **Field pickers need a finite list.** If the viewer can choose a field or measure, offer a fixed list of fields you've verified in the datasource metadata.

### What-if: keep two stores

For `what-if`, the spec keeps queried numbers and what-if numbers apart, and the code does too.

- `data` is the **observed store**. Only `runQueries` writes it. A lever, a saved case, or a reset never does. A refresh replaces `data` and leaves what-if state alone.
- `state` holds the **what-if store**: baseline inputs, each case's levers, overrides, scope, and as-of time. Saving a case saves this. Reset clears it.
- The **derived view** is computed inside `render()` from both and is never assigned back to `data`, the query, or the datasource.
- Every figure drawn carries its source tag from the spec (`observed`, `override`, or `calculated`). Build figures as `{ value, tag }` so a number with no tag can't reach the screen.

## Binding B: when the SDK ships

Not available yet. **Use it only when the scaffold result actually contains an `app-manifest.json` and the `@tableau/data-app` library.** If it doesn't, use Binding A, whatever the date. The mapping, from the SDK draft:

| Binding A (today) | Binding B (SDK) |
|---|---|
| `queries[id]` function | `queries[]` entry in `app-manifest.json`, run with `app.query(id)` |
| `state` variable (semantic) | `inputs` entry, set with `app.inputs.set(...)` |
| `state` variable (UI-only) | `app.uiState.set(...)` (saved and restored, not undoable) |
| `setState` + `render` | `app.subscribe(id, render)` re-runs when a referenced input changes |
| `data-tableau-view` attribute | `views[]` entry with an `encoding`, bound with the same attribute |

Still open in the draft: whether navigation state (a deck's current slide, a scrollytelling step) is a semantic input or UI-only, how the library is delivered into the package, and how the manifest is generated from the declared regions, queries, and state.
