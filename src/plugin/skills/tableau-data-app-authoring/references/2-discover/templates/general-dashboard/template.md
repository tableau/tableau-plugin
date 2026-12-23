---
name: general-dashboard
label: General dashboard
description: >-
  Key numbers, one primary view, and filters and drill-down that people come
  back to as the numbers change. The viewer drives, and the headline updates
  as they explore. Comes in three variants: monitoring (react now), performance
  (review goals on a cadence), and item (look up and group entities).
category: exploratory
drives: viewer
seen_as: [checked-regularly]
signals:
  strong: [many-fields-no-headline]
variants:
  monitoring: [react-now, how-are-we-doing]
  performance: [review-goals]
  item: [look-up-items]
aliases: [dashboard, explorer, scorecard, KPI tracker, monitor, status board, self-serve, "track our …", "show me the key numbers", "let people slice it"]
data_gate: At least two dimensions or two measures worth slicing.
fallback: Ask for another datasource, or offer a thinner page with what exists.
inputs: [variant, ranked-questions, flag-thresholds]
combines_with: [what-if, briefing-deck, report, scrollytelling]
build_cost: 1
---

# General dashboard

How are we doing, and why? Key numbers, one primary view, and filters and drill-down. The viewer drives, and the headline updates as they explore.

Name one **variant** in the spec: monitoring, performance, or item. A practice that fits one variant is often wrong for another.

This file adds only what is particular to this template. Generic layout, chart, and look rules are in [3-design/](../../../3-design/design-data-app.md).

## Inputs to confirm

Ask these in Phase 2b, in one message with a suggested answer for each:

1. **Variant:** monitoring, performance, or item, suggested from the frame (see [routing](../routing.md), section 2).
2. **Ranked questions:** two to five questions the viewer will bring, ranked by the action each answer enables. Suggest them from the Phase 1 question-to-field map. A question the data can't support is reframed, proxied, or dropped, never invented.
3. **Flag thresholds (monitoring only):** the four action points, if the user can name them (see Monitoring variant). If they can't, the app shows values and marks flags unverified. Don't invent the numbers.

## Layout or structure

Parts, top to bottom. Order and emphasis follow the variant.

| Part | Job |
|---|---|
| Header | Scope, how to interact, and (when the variant supports it) a short status sentence filled from the data |
| Filters | Global controls the variant needs, active-filter context, and a reset when more than two controls change the view |
| Key numbers | Compact figures with a comparison and favorable direction, when the variant uses them |
| Primary view | The view that answers the lead question. It gets most of the viz area, and nothing lower priority sits above it |
| Supporting views | Drivers, breakdowns, or peers, only when they earn a place |
| Detail | On demand: one metric's diagnosis, or one item's record |
| Provenance | Datasource name and as-of time |

### Key number tiers

Define the metric hierarchy before placing anything.

- **Primary (2–4):** what the audience checks first. Which number do they quote in meetings, which triggers action if it moves, what do they ask first on Monday? Show each with a comparison and favorable direction, at the top.
- **Secondary (2–4, optional):** explains why a primary moved, or gives the context to read it. Smaller, below or beside.
- **Detail:** values inside charts, axes, and tooltips.

## Primary interaction

Filter, select, and drill. Highlight by default, so other views keep their context. Filter when the task is to narrow everything. Clearing is defined: the same mark again, Escape, or a clear chip. Keyboard reaches every control.

## Spec sections

No extra section. The `Variant:` line holds the variant, the Priorities table holds the ranked questions, and for monitoring the flag thresholds go under Views (each flagged view's Benchmark and annotations), or "flags unverified".

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] A `Variant:` line, and 2–5 ranked questions in Priorities.
- [ ] For monitoring: the four action points on each flagged view, or "flags unverified".

## Practices for this template

### Shared

- Everything on the first view earns its place by answering a ranked question or giving context for one.
- Detail is there but not in the way. Filtering and drilling happen on demand.
- If the questions outgrow one page, propose a second view or a linked app rather than overloading this one.

### Monitoring variant

Question: is there anything I need to react to now?

- **Status view.** The metrics this role might need to act on. One role, one status view people reopen on a cadence.
- **Definitions off the daily view.** How a metric is calculated, where it comes from, and how often it updates sit behind help or a training view. Static meta-information doesn't take space on the view people open every time.
- **Diagnostic view.** When a metric needs attention, open a separate view with its history, breakdowns, and peers. Close it and return to status. Don't pack every diagnosis onto the status page.
- **Alert view when the set won't fit.** When many metrics can't fit one screen, show only the ones that look like they need attention.
- **Trustworthy flags.** A flag must rarely miss a real problem and rarely cry wolf. Change versus the previous period, and a single cutoff, are weak flags.
- **Four action points when the user can name them:** crisis (drop everything), bad enough to act, good enough to act, and extraordinary. Anything between the two action points stays unflagged. Pair color with a non-color cue. Flip the scale when lower is better (cost, incidents).

### Performance variant

Question: are we reaching the goals, and how do we do better?

- A short set of chosen indicators (on the order of 10–30, not every metric the org can name), reviewed on a meeting cadence.
- A detail view per indicator: history, breakdown, and a written note on what to try next.
- This isn't the monitoring scan. Don't merge the two jobs on one page.

### Item variant

Question: which items, how many, which group?

- **Few items:** show the items. Prefer a graphical encoding when it reads faster than a long table.
- **Many items:** groups, totals, filter, and sort, not every row.
- **One item:** its full record is its own view.
- A selection can open the next view (group to item, flagged metric to its diagnosis) when variants are combined.

## Tricky builds

Keep one query per view, at the grain the view draws. Don't pull a full table to the client to group it. Row-level detail loads only when the detail view opens.

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Which questions, which regions, which variant | Filters, selection, open or closed detail |
| Favorable direction and comparison definitions | Active filter values and highlighted marks |
| Flag rules, when thresholds are known | Which metric or item is under inspection |

## Combining

Often ends a storytelling app, so the audience can ask their own questions after the argument. Carry forward the filters and selection the story left them with. Monitoring plus item is common: a flagged row opens the item or the diagnostic view. Name each join in the spec.
