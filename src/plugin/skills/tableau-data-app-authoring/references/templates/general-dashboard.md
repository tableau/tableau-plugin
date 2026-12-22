# General dashboard template

Exploratory. Question: how are we doing, and why? Key numbers, one primary view, filters and drill-down. The viewer drives. The headline updates as they explore.

Name one **variant** in the spec: monitoring, performance, or item. A practice that fits one variant is often wrong for another. One page that tries to monitor, review performance, and look up items at once does all three poorly.

Chart choice, KPI counts, audience density, tokens, accessibility, and general filter rules stay in the skill. This file only adds what is particular to this template and its variants.

## Purpose

- **Goal.** Let people find their own answer to how things stand and why.
- **Task.** Scan status, compare performance, or look up items and groups.
- **Audience.** People who return as the numbers change: executives, managers, analysts, operations, or an external reader with a guided view.
- **Seen as.** Checked regularly. Not presented as a fixed story.
- **Aliases.** Dashboard, explorer, scorecard, KPI tracker, monitor, status board, self-serve, "track our …", "show me the key numbers", "let people slice it".

## Layout or structure

Parts, top to bottom. Order and emphasis follow the variant.

| Part | Job |
|---|---|
| Header | Scope, how to interact, and (when the variant supports it) a short status sentence filled from the data |
| Filters | Global controls the variant needs, active-filter context, reset when more than two controls change the view |
| Key numbers | Compact figures with comparison and favorable direction, when the variant uses them |
| Primary view | The view that answers the lead question; most of the viz area |
| Supporting views | Drivers, breakdowns, or peers, only when they earn a place |
| Detail | On demand: one metric's diagnosis, or one item's record |
| Provenance | Datasource name and as-of time |

## Primary interaction

Filter, select, and drill. Highlight by default so other views keep context; filter when the task is to narrow everything. Clearing is defined: same mark again, Escape, or a clear chip. Keyboard reaches every control.

## Practices for this template

### Shared

- Everything on the first view earns its place by answering a ranked question or giving context for one.
- Detail is there but not in the way. Filtering and drilling are on demand.
- Settle audience, decisions, and two to five questions before specifying regions. A question the data cannot support is reframed, proxied, or dropped—not invented.
- If questions outgrow one page, propose a second view or a linked app rather than overloading this one.

### Monitoring variant

Question: is there anything I need to react to now?

- **Status view.** The metrics this role might need to act on. One role, one status view people reopen on a cadence.
- **Definitions off the daily view.** How a metric is calculated, where it comes from, and how often it updates sit behind help or a training view. Static meta-information does not take space on the view people open every time.
- **Diagnostic view.** When a metric needs attention, open a separate view with its history, breakdowns, and peers. Close it and return to status. Do not pack every diagnosis onto the status page.
- **Alert view when the set will not fit.** When many metrics cannot fit one screen, show only the ones that look like they need attention. The rest stay out of the way while they behave normally.
- **Trustworthy flags.** A flag must rarely miss a real problem and rarely cry wolf. Change versus the previous period, and a single cutoff, are weak flags.
- **Four action points when the user can name them.** Crisis (drop everything), bad enough to act, good enough to act, and extraordinary. Anything between the two action points stays unflagged. Pair color with a non-color cue. Flip the scale when lower is better (cost, incidents). Do not invent the four numbers. If they are unknown, show the values and mark flags unverified.

### Performance variant

Question: are we reaching the goals, and how do we do better?

- A short set of chosen indicators (on the order of 10–30, not every metric the org can name), reviewed on a meeting cadence.
- A detail view per indicator: history, breakdown, and a written note on what to try next.
- This is not the monitoring scan. Do not merge the two jobs on one page.

### Item variant

Question: which items, how many, which group?

- **Few items.** Show the items. Prefer a graphical encoding when it reads faster than a long table.
- **Many items.** Groups, totals, filter, and sort—not every row.
- **One item.** Its full record is its own view.
- A selection can open the next view (group to item, flagged metric to its diagnosis) when variants are combined.

## Tricky builds

Native Tableau can cover filters, highlight, and drill with sheets, parameters, and actions. When the app is a coded data app, keep one query per view at the grain the view draws. Do not pull a full table to the client to group it. Row-level detail loads only when the detail view opens.

## When to choose it

| Choose | When |
|---|---|
| This template | People return regularly, or will bring questions you cannot predict |
| Monitoring | The job is to react now and keep situational awareness |
| Performance | The job is a cadence review of goals and how to improve |
| Item | The job is lookup, count, or group over a set of entities |
| `what-if` instead | The viewer needs to change an input and see the outcome move |
| A storytelling template instead | The author already has a fixed message to walk through |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Which questions, which regions, which variant | Filters, selection, open or closed detail |
| Favorable direction and comparison definitions | Active filter values and highlighted marks |
| Flag rules, when thresholds are known | Which metric or item is under inspection |

## Combining

Often ends a storytelling app so the audience can ask their own questions after the argument (`Ends in explorer: yes`). Carry forward the filters and selection the story left them with. Monitoring plus item is common: a flagged row opens the item or the diagnostic view. Name each join in the spec.
